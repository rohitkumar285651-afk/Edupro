"""
EduPro Integration Pipeline Module
Joins transactional data, generates teacher-level and course-level analytical views,
computes KPIs, and validates input integrity using cryptographic SHA-256 hashing.
"""

from __future__ import annotations

import hashlib
import logging
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from edupro.cleaning import (
    audit_and_clean_courses,
    audit_and_clean_teachers,
    audit_and_clean_transactions,
)
from edupro.config import (
    COURSE_LEVEL_CSV_FILE,
    COURSE_LEVEL_PARQUET_FILE,
    EXPERIENCE_BINS,
    EXPERIENCE_LABELS,
    INTEGRATED_CSV_FILE,
    INTEGRATED_PARQUET_FILE,
    LOG_FORMAT,
    LOG_LEVEL,
    PROCESSED_DATA_DIR,
    RAW_EXCEL_FILE,
    RAW_HASH_FILE,
    TEACHER_LEVEL_CSV_FILE,
    TEACHER_LEVEL_PARQUET_FILE,
    TIER_HIGH,
    TIER_LOW,
    TIER_MID,
)
from edupro.loader import load_raw_sheets
from edupro.metrics import (
    compute_calibrated_alignment_index,
    compute_rating_consistency_index,
)

logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO), format=LOG_FORMAT)
logger = logging.getLogger(__name__)


def compute_file_sha256(filepath: Path | str) -> str:
    """Compute SHA-256 cryptographic digest of a file."""
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            sha256.update(chunk)
    return sha256.hexdigest()


def verify_or_record_raw_hash(
    raw_path: Path = RAW_EXCEL_FILE,
    hash_path: Path = RAW_HASH_FILE,
) -> str:
    """
    Verify raw input file against recorded SHA-256 hash, or record hash if not present.

    Raises:
        ValueError: If file hash does not match previously recorded digest.
    """
    current_hash = compute_file_sha256(raw_path)
    hash_path.parent.mkdir(parents=True, exist_ok=True)

    if hash_path.is_file():
        expected_hash = hash_path.read_text(encoding="utf-8").strip()
        if current_hash != expected_hash:
            logger.error(
                "Raw file hash mismatch! Expected: %s, Found: %s",
                expected_hash,
                current_hash,
            )
            raise ValueError(
                f"Raw data file has been unexpectedly modified! "
                f"Expected {expected_hash}, got {current_hash}."
            )
        logger.info("Raw data SHA-256 hash verified: %s", current_hash)
    else:
        hash_path.write_text(current_hash, encoding="utf-8")
        logger.info("Recorded raw data SHA-256 hash: %s", current_hash)

    return current_hash


def build_integrated_transactions(
    tx_df: pd.DataFrame,
    teachers_df: pd.DataFrame,
    courses_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Join Transactions with Teachers and Courses to create unified transactional dataset.
    Excludes sensitive learner PII (email, user name) for data minimization.
    """
    logger.info("Building integrated transactions dataset...")
    # Select teacher attributes to merge
    teacher_cols = [
        "TeacherID",
        "TeacherName",
        "Age",
        "Gender",
        "Expertise",
        "YearsOfExperience",
        "TeacherRating",
    ]
    t_subset = teachers_df[teacher_cols].rename(
        columns={"Age": "TeacherAge", "Gender": "TeacherGender"}
    )

    # Select course attributes to merge
    course_cols = [
        "CourseID",
        "CourseName",
        "CourseCategory",
        "CourseType",
        "CourseLevel",
        "CoursePrice",
        "CourseDuration",
        "CourseRating",
    ]
    c_subset = courses_df[course_cols]

    # Join
    merged = tx_df.merge(t_subset, on="TeacherID", how="inner")
    merged = merged.merge(c_subset, on="CourseID", how="inner")

    if len(merged) != len(tx_df):
        raise ValueError(
            f"Row count mismatch in transaction merge! Original: {len(tx_df)}, Merged: {len(merged)}"
        )

    logger.info(
        "Integrated transactions built: %d rows, %d columns", len(merged), len(merged.columns)
    )
    return merged


def build_teacher_level_table(
    teachers_df: pd.DataFrame,
    courses_df: pd.DataFrame,
    tx_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Build aggregated teacher_level table (1 row per instructor).
    Calculates number of courses, enrollments, course ratings mean/std, RCI, and tercile tiers.
    """
    logger.info("Building teacher_level analytical table...")
    df = teachers_df.copy()

    # Map courses taught per teacher
    tx_tc = (
        tx_df[["TeacherID", "CourseID"]]
        .drop_duplicates()
        .merge(courses_df[["CourseID", "CourseRating"]], on="CourseID", how="inner")
    )

    # Compute course rating metrics per teacher
    tc_stats = (
        tx_tc.groupby("TeacherID")
        .agg(
            num_courses=("CourseID", "nunique"),
            mean_course_rating=("CourseRating", "mean"),
            std_course_rating=("CourseRating", lambda s: s.std(ddof=1) if len(s) > 1 else np.nan),
        )
        .reset_index()
    )

    # Compute enrollments and revenue per teacher
    enroll_stats = (
        tx_df.groupby("TeacherID")
        .agg(
            num_enrollments=("TransactionID", "count"),
            total_revenue=("Amount", "sum"),
        )
        .reset_index()
    )

    df = df.merge(tc_stats, on="TeacherID", how="left")
    df = df.merge(enroll_stats, on="TeacherID", how="left")

    # Compute RCI and Calibrated Alignment for each teacher
    rcis = []
    cais = []
    for _, row in df.iterrows():
        tid = row["TeacherID"]
        ratings_for_t = tx_tc[tx_tc["TeacherID"] == tid]["CourseRating"].tolist()
        rcis.append(compute_rating_consistency_index(ratings_for_t))
        cais.append(
            compute_calibrated_alignment_index(row["TeacherRating"], row["mean_course_rating"])
        )

    df["rci"] = rcis
    df["calibrated_alignment"] = cais

    # Experience bands
    df["experience_band"] = pd.cut(
        df["YearsOfExperience"],
        bins=EXPERIENCE_BINS,
        labels=EXPERIENCE_LABELS,
        right=True,
    )

    # Configurable Performance Tiers (Terciles)
    tercile_33 = df["TeacherRating"].quantile(0.3333)
    tercile_67 = df["TeacherRating"].quantile(0.6667)

    def assign_tier(r: float) -> str:
        if r <= tercile_33:
            return TIER_LOW
        elif r <= tercile_67:
            return TIER_MID
        else:
            return TIER_HIGH

    df["tier"] = df["TeacherRating"].apply(assign_tier)

    logger.info("Teacher-level table built: %d instructors", len(df))
    return df


def build_course_level_table(
    courses_df: pd.DataFrame,
    teachers_df: pd.DataFrame,
    tx_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Build aggregated course_level table (1 row per course).
    Applies Plurality Attribution Rule for primary instructor.
    """
    logger.info("Building course_level analytical table...")
    df = courses_df.copy()

    # Total enrollments and revenue per course
    c_enroll = (
        tx_df.groupby("CourseID")
        .agg(
            num_enrollments=("TransactionID", "count"),
            total_revenue=("Amount", "sum"),
            num_instructors=("TeacherID", "nunique"),
        )
        .reset_index()
    )

    # Primary instructor by plurality of transactions
    t_dict = dict(zip(teachers_df["TeacherID"], teachers_df["TeacherName"], strict=False))
    course_t_counts = (
        tx_df.groupby(["CourseID", "TeacherID"])
        .size()
        .reset_index(name="tx_count")
        .sort_values(["CourseID", "tx_count", "TeacherID"], ascending=[True, False, True])
    )

    primary_t = course_t_counts.groupby("CourseID").first().reset_index()
    primary_t["primary_teacher_name"] = primary_t["TeacherID"].map(t_dict)
    primary_t = primary_t.rename(columns={"TeacherID": "primary_teacher_id"})

    # All instructors string
    all_teachers_series = (
        tx_df.groupby("CourseID")["TeacherID"]
        .apply(lambda ids: ", ".join(sorted(set(t_dict.get(i, i) for i in ids))))
        .reset_index(name="all_teachers")
    )

    df = df.merge(c_enroll, on="CourseID", how="left")
    df = df.merge(
        primary_t[["CourseID", "primary_teacher_id", "primary_teacher_name"]],
        on="CourseID",
        how="left",
    )
    df = df.merge(all_teachers_series, on="CourseID", how="left")

    logger.info("Course-level table built: %d courses", len(df))
    return df


def run_pipeline() -> dict[str, Any]:
    """Execute end-to-end data pipeline and persist outputs to Parquet and CSV."""
    logger.info("=== Starting EduPro Data Integration Pipeline ===")
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Cryptographic Hash Validation
    raw_hash = verify_or_record_raw_hash()

    # 2. Loading
    sheets = load_raw_sheets(RAW_EXCEL_FILE)

    # 3. Cleaning & Quality Audit
    clean_teachers, t_audit = audit_and_clean_teachers(sheets["Teachers"])
    clean_courses, c_audit = audit_and_clean_courses(sheets["Courses"])
    clean_tx, tx_audit = audit_and_clean_transactions(
        sheets["Transactions"],
        valid_course_ids=set(clean_courses["CourseID"]),
        valid_teacher_ids=set(clean_teachers["TeacherID"]),
    )

    # 4. Integration
    integrated_tx = build_integrated_transactions(clean_tx, clean_teachers, clean_courses)
    teacher_level = build_teacher_level_table(clean_teachers, clean_courses, clean_tx)
    course_level = build_course_level_table(clean_courses, clean_teachers, clean_tx)

    # 5. Save Artifacts (Parquet + CSV)
    integrated_tx.to_parquet(INTEGRATED_PARQUET_FILE, index=False)
    integrated_tx.to_csv(INTEGRATED_CSV_FILE, index=False)

    teacher_level.to_parquet(TEACHER_LEVEL_PARQUET_FILE, index=False)
    teacher_level.to_csv(TEACHER_LEVEL_CSV_FILE, index=False)

    course_level.to_parquet(COURSE_LEVEL_PARQUET_FILE, index=False)
    course_level.to_csv(COURSE_LEVEL_CSV_FILE, index=False)

    logger.info("Saved integrated transactions to %s", INTEGRATED_PARQUET_FILE)
    logger.info("Saved teacher_level to %s", TEACHER_LEVEL_PARQUET_FILE)
    logger.info("Saved course_level to %s", COURSE_LEVEL_PARQUET_FILE)
    logger.info("=== Pipeline Completed Successfully ===")

    return {
        "raw_hash": raw_hash,
        "integrated_rows": len(integrated_tx),
        "teachers_rows": len(teacher_level),
        "courses_rows": len(course_level),
    }


if __name__ == "__main__":
    try:
        results = run_pipeline()
        print(f"Data Pipeline Success: {results}")
    except Exception as e:
        logger.exception("Data pipeline failed: %s", e)
        sys.exit(1)
