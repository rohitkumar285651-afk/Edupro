"""
Unit tests for edupro.metrics
Hand-computed fixtures, edge cases (single course, constant values, NaN, ties).
"""

import numpy as np
import pytest

from edupro.metrics import (
    compute_average_course_rating,
    compute_average_teacher_rating,
    compute_calibrated_alignment_index,
    compute_enrollment_influence_ratio,
    compute_experience_impact_score,
    compute_rating_consistency_index,
)


def test_average_teacher_rating():
    # Hand-computed: (3.0 + 4.0 + 5.0) / 3 = 4.0
    assert compute_average_teacher_rating([3.0, 4.0, 5.0]) == 4.0
    # Empty or NaN
    assert np.isnan(compute_average_teacher_rating([]))
    assert np.isnan(compute_average_teacher_rating([np.nan, np.nan]))


def test_average_course_rating():
    # Hand-computed: (2.5 + 3.5) / 2 = 3.0
    assert compute_average_course_rating([2.5, 3.5]) == 3.0
    assert np.isnan(compute_average_course_rating([]))


def test_rating_consistency_index_edge_cases():
    # 1 course: must return NaN explicitly (never 0)
    assert np.isnan(compute_rating_consistency_index([4.5]))
    assert np.isnan(compute_rating_consistency_index([]))

    # Identical ratings: std = 0 -> RCI = 1.0 (perfect consistency)
    assert compute_rating_consistency_index([4.0, 4.0, 4.0]) == 1.0

    # Hand-computed: ratings = [2.0, 4.0]
    # mean = 3.0, diffs = [-1, 1], sum sq = 2, std = sqrt(2 / 1) = 1.41421356
    # raw_rci = 1 - (1.41421356 / 3.0) = 1 - 0.47140452 = 0.52859548
    expected = 1.0 - (np.std([2.0, 4.0], ddof=1) / np.mean([2.0, 4.0]))
    assert pytest.approx(compute_rating_consistency_index([2.0, 4.0]), 1e-6) == expected


def test_calibrated_alignment_index():
    # Identical rating -> CAI = 1.0
    assert compute_calibrated_alignment_index(4.0, 4.0) == 1.0
    # Difference of 1.0 on 4.0 scale -> 1 - 0.25 = 0.75
    assert compute_calibrated_alignment_index(4.0, 3.0, rating_scale_range=4.0) == 0.75
    # Max difference 4.0 -> 0.0
    assert compute_calibrated_alignment_index(5.0, 1.0, rating_scale_range=4.0) == 0.0
    # NaN handling
    assert np.isnan(compute_calibrated_alignment_index(np.nan, 4.0))


def test_experience_impact_score():
    exp = [1, 2, 3, 4, 5]
    rat = [2.0, 2.5, 3.0, 3.5, 4.0]
    rho, p = compute_experience_impact_score(exp, rat, method="spearman")
    assert pytest.approx(rho, 1e-5) == 1.0
    assert p < 0.01

    # Constant ratings (zero variance)
    rho_const, p_const = compute_experience_impact_score(exp, [3.0] * 5)
    assert np.isnan(rho_const)
    assert np.isnan(p_const)


def test_enrollment_influence_ratio():
    # 50 enrollments out of 100 (50%), 20 teachers out of 100 (20%) -> 0.5 / 0.2 = 2.5
    assert compute_enrollment_influence_ratio(50, 100, 20, 100) == 2.5
    # Parity: 10 / 100 vs 10 / 100 -> 1.0
    assert compute_enrollment_influence_ratio(10, 100, 10, 100) == 1.0
    # Invalid inputs
    assert np.isnan(compute_enrollment_influence_ratio(0, 0, 10, 100))
    assert np.isnan(compute_enrollment_influence_ratio(10, 100, 0, 100))
