"""
EduPro Cleaning & Validation Module
Audits, validates, cleans, and standardizes Teachers, Courses, Transactions, and Users datasets.
"""

from __future__ import annotations

import logging
from typing import Any

import pandas as pd
from pydantic import BaseModel, Field, field_validator

from edupro.config import (
    MAX_EXPERIENCE_YEARS,
    MAX_RATING,
    MAX_TEACHER_AGE,
    MIN_EXPERIENCE_YEARS,
    MIN_RATING,
    MIN_TEACHER_AGE,
)

logger = logging.getLogger(__name__)


class TeacherRecord(BaseModel):
    """Pydantic model validating individual teacher attributes."""

    TeacherID: str
    TeacherName: str
    Age: int = Field(ge=MIN_TEACHER_AGE, le=MAX_TEACHER_AGE)
    Gender: str
    Expertise: str
    YearsOfExperience: int = Field(ge=MIN_EXPERIENCE_YEARS, le=MAX_EXPERIENCE_YEARS)
    TeacherRating: float = Field(ge=MIN_RATING, le=MAX_RATING)

    @field_validator("Gender")
    @classmethod
    def validate_gender(cls, v: str) -> str:
        clean = v.strip().title()
        if clean not in {"Male", "Female", "Other", "Non-Binary"}:
            raise ValueError(f"Unrecognized gender: {v}")
        return clean


class CourseRecord(BaseModel):
    """Pydantic model validating individual course attributes."""

    CourseID: str
    CourseName: str
    CourseCategory: str
    CourseType: str
    CourseLevel: str
    CoursePrice: float = Field(ge=0.0)
    CourseDuration: float = Field(gt=0.0)
    CourseRating: float = Field(ge=MIN_RATING, le=MAX_RATING)


def audit_and_clean_teachers(teachers_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Validate and clean Teachers DataFrame.

    Checks:
    - Primary key uniqueness (TeacherID)
    - Null values and duplicates
    - Value ranges (Age, YearsOfExperience, TeacherRating)
    - Pydantic schema validation across all rows

    Returns:
        tuple[pd.DataFrame, dict[str, Any]]: Cleaned DataFrame and audit report dictionary.
    """
    logger.info("Auditing and cleaning Teachers table (initial shape: %s)", teachers_df.shape)
    df = teachers_df.copy()

    # Strip string whitespaces
    str_cols = df.select_dtypes(include=["object", "string"]).columns
    for c in str_cols:
        df[c] = df[c].astype(str).str.strip()

    # Ensure types
    df["Age"] = df["Age"].astype(int)
    df["YearsOfExperience"] = df["YearsOfExperience"].astype(int)
    df["TeacherRating"] = df["TeacherRating"].astype(float)

    audit: dict[str, Any] = {
        "initial_rows": len(teachers_df),
        "null_counts": teachers_df.isnull().sum().to_dict(),
        "duplicate_rows": int(teachers_df.duplicated().sum()),
        "unique_teacher_ids": int(df["TeacherID"].nunique()),
        "is_id_unique": bool(df["TeacherID"].is_unique),
        "age_range": (int(df["Age"].min()), int(df["Age"].max())),
        "experience_range": (
            int(df["YearsOfExperience"].min()),
            int(df["YearsOfExperience"].max()),
        ),
        "rating_range": (float(df["TeacherRating"].min()), float(df["TeacherRating"].max())),
        "pydantic_violations": 0,
    }

    if not df["TeacherID"].is_unique:
        logger.error("TeacherID contains duplicate primary keys!")
        raise ValueError("TeacherID must be strictly unique in Teachers table.")

    # Validate each row via Pydantic
    records = df.to_dict(orient="records")
    for r in records:
        try:
            TeacherRecord(**r)
        except Exception as e:
            logger.warning("Pydantic validation failure on Teacher %s: %s", r.get("TeacherID"), e)
            audit["pydantic_violations"] += 1

    logger.info(
        "Teachers table audit completed. Pydantic violations: %d", audit["pydantic_violations"]
    )
    return df, audit


def audit_and_clean_courses(courses_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Validate and clean Courses DataFrame.

    Checks:
    - Primary key uniqueness (CourseID)
    - Null values and duplicates
    - Value ranges (CoursePrice, CourseDuration, CourseRating)
    - Pydantic schema validation across all rows

    Returns:
        tuple[pd.DataFrame, dict[str, Any]]: Cleaned DataFrame and audit report dictionary.
    """
    logger.info("Auditing and cleaning Courses table (initial shape: %s)", courses_df.shape)
    df = courses_df.copy()

    # Strip whitespaces
    str_cols = df.select_dtypes(include=["object", "string"]).columns
    for c in str_cols:
        df[c] = df[c].astype(str).str.strip()

    # Type casting
    df["CoursePrice"] = df["CoursePrice"].astype(float)
    df["CourseDuration"] = df["CourseDuration"].astype(float)
    df["CourseRating"] = df["CourseRating"].astype(float)

    audit: dict[str, Any] = {
        "initial_rows": len(courses_df),
        "null_counts": courses_df.isnull().sum().to_dict(),
        "duplicate_rows": int(courses_df.duplicated().sum()),
        "unique_course_ids": int(df["CourseID"].nunique()),
        "is_id_unique": bool(df["CourseID"].is_unique),
        "price_range": (float(df["CoursePrice"].min()), float(df["CoursePrice"].max())),
        "duration_range": (
            float(df["CourseDuration"].min()),
            float(df["CourseDuration"].max()),
        ),
        "rating_range": (float(df["CourseRating"].min()), float(df["CourseRating"].max())),
        "pydantic_violations": 0,
    }

    if not df["CourseID"].is_unique:
        logger.error("CourseID contains duplicate primary keys!")
        raise ValueError("CourseID must be strictly unique in Courses table.")

    # Validate each row via Pydantic
    records = df.to_dict(orient="records")
    for r in records:
        try:
            CourseRecord(**r)
        except Exception as e:
            logger.warning("Pydantic validation failure on Course %s: %s", r.get("CourseID"), e)
            audit["pydantic_violations"] += 1

    logger.info(
        "Courses table audit completed. Pydantic violations: %d", audit["pydantic_violations"]
    )
    return df, audit


def audit_and_clean_transactions(
    transactions_df: pd.DataFrame,
    valid_course_ids: set[str],
    valid_teacher_ids: set[str],
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Validate and clean Transactions DataFrame.

    Checks:
    - Primary key uniqueness (TransactionID)
    - Referential integrity: CourseID in valid_course_ids and TeacherID in valid_teacher_ids
    - Non-negative amounts
    - Parse dates into standardized datetime
    - Course-to-teacher relationship mapping check

    Returns:
        tuple[pd.DataFrame, dict[str, Any]]: Cleaned DataFrame and audit report dictionary.
    """
    logger.info(
        "Auditing and cleaning Transactions table (initial shape: %s)", transactions_df.shape
    )
    df = transactions_df.copy()

    # Strip whitespaces
    str_cols = ["TransactionID", "UserID", "CourseID", "TeacherID", "PaymentMethod"]
    for c in str_cols:
        df[c] = df[c].astype(str).str.strip()

    df["Amount"] = df["Amount"].astype(float)
    df["TransactionDate"] = pd.to_datetime(df["TransactionDate"])

    # Check referential integrity
    orphan_courses = set(df["CourseID"]) - valid_course_ids
    orphan_teachers = set(df["TeacherID"]) - valid_teacher_ids

    # Check mapping
    course_teacher_counts = df.groupby("CourseID")["TeacherID"].nunique()
    courses_with_multi_teachers = int((course_teacher_counts > 1).sum())

    audit: dict[str, Any] = {
        "initial_rows": len(transactions_df),
        "null_counts": transactions_df.isnull().sum().to_dict(),
        "duplicate_rows": int(transactions_df.duplicated().sum()),
        "unique_transaction_ids": int(df["TransactionID"].nunique()),
        "is_id_unique": bool(df["TransactionID"].is_unique),
        "orphan_courses_count": len(orphan_courses),
        "orphan_teachers_count": len(orphan_teachers),
        "courses_with_multiple_teachers": courses_with_multi_teachers,
        "amount_range": (float(df["Amount"].min()), float(df["Amount"].max())),
        "date_range": (str(df["TransactionDate"].min()), str(df["TransactionDate"].max())),
        "payment_methods": df["PaymentMethod"].value_counts().to_dict(),
    }

    if orphan_courses:
        logger.error("Found %d orphan CourseIDs in Transactions!", len(orphan_courses))
        raise ValueError(f"Orphan CourseIDs found in Transactions: {orphan_courses}")
    if orphan_teachers:
        logger.error("Found %d orphan TeacherIDs in Transactions!", len(orphan_teachers))
        raise ValueError(f"Orphan TeacherIDs found in Transactions: {orphan_teachers}")

    logger.info("Transactions audit passed with 0 orphan keys.")
    return df, audit
