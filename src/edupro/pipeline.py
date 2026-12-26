"""
EduPro In-Memory Pipeline & Live ML Analysis Engine.
Processes uploaded workbooks, runs Pydantic validations and referential checks,
computes plurality-attributed tables, and fits ML models in real time.
"""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, BinaryIO

import numpy as np
import pandas as pd

from edupro.analysis import (
    analyze_enrollment_relationship,
    bootstrap_correlation_ci,
    evaluate_diminishing_returns,
)
from edupro.cleaning import (
    audit_and_clean_courses,
    audit_and_clean_teachers,
    audit_and_clean_transactions,
)
from edupro.config import (
    SHEET_COURSES,
    SHEET_TEACHERS,
    SHEET_TRANSACTIONS,
    SHEET_USERS,
)
from edupro.integration import (
    build_course_level_table,
    build_integrated_transactions,
    build_teacher_level_table,
)
from edupro.loader import load_raw_sheets
from edupro.metrics import (
    compute_average_course_rating,
    compute_average_teacher_rating,
    compute_calibrated_alignment_index,
)

logger = logging.getLogger(__name__)


@dataclass
class ProcessResult:
    """Encapsulates status, datasets, and ML model outputs from an in-memory run."""

    is_valid: bool
    errors: list[str] = field(default_factory=list)
    row_counts: dict[str, int] = field(default_factory=dict)
    audit_reports: dict[str, Any] = field(default_factory=dict)
    teachers_df: pd.DataFrame | None = None
    courses_df: pd.DataFrame | None = None
    transactions_df: pd.DataFrame | None = None
    teacher_level_df: pd.DataFrame | None = None
    course_level_df: pd.DataFrame | None = None
    integrated_df: pd.DataFrame | None = None
    metrics: dict[str, Any] = field(default_factory=dict)
    ml_insights: dict[str, Any] = field(default_factory=dict)


def process_workbook_in_memory(
    excel_source: Path | str | io.BytesIO | BinaryIO | bytes,
    run_ml_models: bool = True,
) -> ProcessResult:
    """
    Parse an Excel workbook, validate with Pydantic, build analytical datasets,
    and fit backend ML statistical models.

    Args:
        excel_source: Path, buffer, or bytes containing the Excel workbook.
        run_ml_models: Whether to execute bootstrap and regression models.

    Returns:
        ProcessResult: Complete validation, datasets, and ML model results.
    """
    errors: list[str] = []

    # 1. Load sheets
    try:
        sheets = load_raw_sheets(excel_source)
    except Exception as exc:
        logger.error("Failed to parse raw sheets: %s", exc)
        return ProcessResult(is_valid=False, errors=[f"Workbook Parsing Error: {exc}"])

    users_df = sheets[SHEET_USERS]
    teachers_df_raw = sheets[SHEET_TEACHERS]
    courses_df_raw = sheets[SHEET_COURSES]
    tx_df_raw = sheets[SHEET_TRANSACTIONS]

    row_counts = {
        "Users": len(users_df),
        "Teachers": len(teachers_df_raw),
        "Courses": len(courses_df_raw),
        "Transactions": len(tx_df_raw),
    }

    # 2. Pydantic validation and cleaning
    audit_reports: dict[str, Any] = {}
    try:
        teachers_df, t_audit = audit_and_clean_teachers(teachers_df_raw)
        audit_reports["teachers"] = t_audit
    except Exception as exc:
        errors.append(f"Teachers Validation Error: {exc}")
        teachers_df = pd.DataFrame()

    try:
        courses_df, c_audit = audit_and_clean_courses(courses_df_raw)
        audit_reports["courses"] = c_audit
    except Exception as exc:
        errors.append(f"Courses Validation Error: {exc}")
        courses_df = pd.DataFrame()

    if errors:
        return ProcessResult(
            is_valid=False,
            errors=errors,
            row_counts=row_counts,
            audit_reports=audit_reports,
        )

    # 3. Clean transactions & referential integrity
    try:
        valid_courses = set(courses_df["CourseID"])
        valid_teachers = set(teachers_df["TeacherID"])
        tx_df, tx_audit = audit_and_clean_transactions(tx_df_raw, valid_courses, valid_teachers)
        audit_reports["transactions"] = tx_audit
    except Exception as exc:
        errors.append(f"Transactions / Referential Integrity Error: {exc}")
        return ProcessResult(
            is_valid=False,
            errors=errors,
            row_counts=row_counts,
            audit_reports=audit_reports,
        )

    # 4. Attribution and analytical dataset integration
    try:
        integrated_df = build_integrated_transactions(tx_df, teachers_df, courses_df)
        teacher_level_df = build_teacher_level_table(teachers_df, courses_df, tx_df)
        course_level_df = build_course_level_table(courses_df, teachers_df, tx_df)
    except Exception as exc:
        errors.append(f"Dataset Integration Error: {exc}")
        return ProcessResult(
            is_valid=False,
            errors=errors,
            row_counts=row_counts,
            audit_reports=audit_reports,
        )

    # 5. Core KPIs
    avg_t_rating = compute_average_teacher_rating(teacher_level_df["TeacherRating"])
    avg_c_rating = compute_average_course_rating(course_level_df["CourseRating"])

    # RCI and CAI
    rci_vals = teacher_level_df["rci"].dropna()
    avg_rci = float(rci_vals.mean()) if len(rci_vals) > 0 else float("nan")

    cai_series = [
        compute_calibrated_alignment_index(t, c)
        for t, c in zip(
            teacher_level_df["TeacherRating"],
            teacher_level_df["mean_course_rating"],
            strict=False,
        )
    ]
    avg_cai = float(np.mean(cai_series)) if len(cai_series) > 0 else float("nan")

    metrics: dict[str, Any] = {
        "total_teachers": len(teacher_level_df),
        "total_courses": len(course_level_df),
        "total_transactions": len(tx_df),
        "total_revenue": float(tx_df["Amount"].sum()),
        "average_teacher_rating": avg_t_rating,
        "average_course_rating": avg_c_rating,
        "average_rci": avg_rci,
        "average_cai": avg_cai,
    }

    # 6. Real-time ML Models
    ml_insights: dict[str, Any] = {}
    if run_ml_models and len(teacher_level_df) >= 10:
        try:
            # Spearman bootstrap CI
            exp_obs, exp_lower, exp_upper = bootstrap_correlation_ci(
                teacher_level_df["YearsOfExperience"].tolist(),
                teacher_level_df["TeacherRating"].tolist(),
                n_bootstraps=1000,
            )
            exp_ci = {
                "spearman_rho": exp_obs,
                "ci_lower": exp_lower,
                "ci_upper": exp_upper,
            }
            # Diminishing returns OLS
            dim_returns = evaluate_diminishing_returns(
                teacher_level_df["YearsOfExperience"].tolist(),
                teacher_level_df["TeacherRating"].tolist(),
            )
            # Log-OLS Confounder-Adjusted enrollment regression
            enroll_models = analyze_enrollment_relationship(teacher_level_df)

            ml_insights = {
                "experience_correlation": exp_ci,
                "diminishing_returns": dim_returns,
                "enrollment_models": enroll_models,
            }
        except Exception as exc:
            logger.warning("ML model computation warning: %s", exc)
            ml_insights["warning"] = str(exc)

    return ProcessResult(
        is_valid=True,
        errors=[],
        row_counts=row_counts,
        audit_reports=audit_reports,
        teachers_df=teachers_df,
        courses_df=courses_df,
        transactions_df=tx_df,
        teacher_level_df=teacher_level_df,
        course_level_df=course_level_df,
        integrated_df=integrated_df,
        metrics=metrics,
        ml_insights=ml_insights,
    )
