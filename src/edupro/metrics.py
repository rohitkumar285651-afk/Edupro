"""
EduPro Metrics Module
Implements all five core platform KPIs with strict mathematical boundaries,
graceful edge-case handling, and explicit NaN policies.
"""

from __future__ import annotations

import logging
from typing import Sequence

import numpy as np
import pandas as pd
from scipy import stats

logger = logging.getLogger(__name__)


def compute_average_teacher_rating(ratings: Sequence[float] | pd.Series) -> float:
    """
    Compute arithmetic mean of TeacherRating.

    Args:
        ratings: Sequence of teacher ratings.

    Returns:
        float: Mean teacher rating. Returns np.nan if sequence is empty or all NaN.
    """
    s = pd.Series(ratings, dtype=float).dropna()
    if s.empty:
        return float(np.nan)
    return float(s.mean())


def compute_average_course_rating(ratings: Sequence[float] | pd.Series) -> float:
    """
    Compute arithmetic mean of CourseRating.

    Args:
        ratings: Sequence of course ratings.

    Returns:
        float: Mean course rating. Returns np.nan if sequence is empty or all NaN.
    """
    s = pd.Series(ratings, dtype=float).dropna()
    if s.empty:
        return float(np.nan)
    return float(s.mean())


def compute_rating_consistency_index(
    course_ratings: Sequence[float] | pd.Series,
    min_courses: int = 2,
) -> float:
    """
    Compute Rating Consistency Index (RCI) for an instructor across multiple course offerings.

    Formula:
        RCI = max(0.0, min(1.0, 1.0 - (std / mean)))

    Policy on Single-Course Instructors:
        If an instructor has fewer than `min_courses` course ratings (e.g. 0 or 1),
        sample standard deviation is undefined or zero without meaningful variation.
        In accordance with statistical governance rules, this returns np.nan.
        It is NEVER silently imputed with 0.0 or 1.0.

    Args:
        course_ratings: Sequence of course ratings taught by the instructor.
        min_courses: Minimum courses required for sample standard deviation (default: 2).

    Returns:
        float: Consistency index in [0.0, 1.0], or np.nan if undefined.
    """
    s = pd.Series(course_ratings, dtype=float).dropna()
    if len(s) < min_courses:
        return float(np.nan)

    mean_val = float(s.mean())
    if mean_val <= 0:
        return float(np.nan)

    std_val = float(s.std(ddof=1))
    # If std is 0 (identical ratings across all courses), consistency is perfect 1.0
    if std_val == 0.0:
        return 1.0

    raw_rci = 1.0 - (std_val / mean_val)
    return float(np.clip(raw_rci, 0.0, 1.0))


def compute_calibrated_alignment_index(
    teacher_rating: float,
    course_rating: float,
    rating_scale_range: float = 4.0,
) -> float:
    """
    Alternative Alignment Index measuring proximity between instructor rating
    and course evaluation score.

    Formula:
        CAI = max(0.0, min(1.0, 1.0 - (|TeacherRating - CourseRating| / rating_scale_range)))
        On a 1 to 5 scale, rating_scale_range is 4.0.

    Args:
        teacher_rating: Instructor evaluation score.
        course_rating: Course evaluation score.
        rating_scale_range: Denominator range (e.g. 5.0 - 1.0 = 4.0).

    Returns:
        float: Calibrated alignment in [0.0, 1.0], or np.nan if either input is NaN.
    """
    if np.isnan(teacher_rating) or np.isnan(course_rating) or rating_scale_range <= 0:
        return float(np.nan)

    abs_diff = abs(teacher_rating - course_rating)
    raw_val = 1.0 - (abs_diff / rating_scale_range)
    return float(np.clip(raw_val, 0.0, 1.0))


def compute_experience_impact_score(
    experience: Sequence[float] | pd.Series,
    ratings: Sequence[float] | pd.Series,
    method: str = "spearman",
) -> tuple[float, float]:
    """
    Compute Experience Impact Score quantifying the monotonic relationship
    between YearsOfExperience and ratings.

    Args:
        experience: Sequence of years of experience.
        ratings: Sequence of ratings (TeacherRating or CourseRating).
        method: 'spearman' (default, rank-based robust) or 'pearson' (linear).

    Returns:
        tuple[float, float]: (correlation_coefficient, p_value).
                             Returns (np.nan, np.nan) if sample size < 3 or constant.
    """
    df = pd.DataFrame({"exp": experience, "rat": ratings}).dropna()
    if len(df) < 3:
        return float(np.nan), float(np.nan)

    # Check for zero variance
    if df["exp"].std() == 0 or df["rat"].std() == 0:
        return float(np.nan), float(np.nan)

    if method.lower() == "spearman":
        res = stats.spearmanr(df["exp"], df["rat"])
        return float(res.statistic), float(res.pvalue)
    elif method.lower() == "pearson":
        res = stats.pearsonr(df["exp"], df["rat"])
        return float(res.statistic), float(res.pvalue)
    else:
        raise ValueError(f"Unknown correlation method: {method}. Use 'spearman' or 'pearson'.")


def compute_enrollment_influence_ratio(
    tier_enrollments: float | int,
    total_enrollments: float | int,
    tier_instructors: float | int,
    total_instructors: float | int,
) -> float:
    """
    Compute Enrollment Influence Ratio (EIR).

    Formula:
        EIR = (Tier Enrollment Share) / (Tier Instructor Share)
            = (tier_enrollments / total_enrollments) / (tier_instructors / total_instructors)

    Interpretation:
        EIR = 1.0 : Perfect proportional parity (tier captures exactly its demographic share).
        EIR > 1.0 : Disproportionate attraction (e.g. 1.25 means 25% higher enrollment density).
        EIR < 1.0 : Under-indexed enrollment relative to faculty headcount.

    Returns:
        float: EIR score. Returns np.nan if total_enrollments or tier_instructors == 0.
    """
    if (
        total_enrollments <= 0
        or total_instructors <= 0
        or tier_instructors <= 0
        or tier_enrollments < 0
    ):
        return float(np.nan)

    enrollment_share = tier_enrollments / total_enrollments
    instructor_share = tier_instructors / total_instructors

    if instructor_share <= 0:
        return float(np.nan)

    return float(enrollment_share / instructor_share)
