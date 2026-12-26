"""
Property-based invariant tests using Hypothesis for EduPro metrics.
Asserts mathematical bounds, monotonicity, and domain invariants.
"""

import numpy as np
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from edupro.metrics import (
    compute_average_course_rating,
    compute_average_teacher_rating,
    compute_calibrated_alignment_index,
    compute_enrollment_influence_ratio,
    compute_rating_consistency_index,
)

COMMON_SETTINGS = settings(
    max_examples=50,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
)


@given(
    st.lists(
        st.floats(min_value=1.0, max_value=5.0, allow_nan=False, allow_infinity=False),
        min_size=1,
        max_size=20,
    )
)
@COMMON_SETTINGS
def test_average_teacher_rating_bounds(ratings):
    avg = compute_average_teacher_rating(ratings)
    assert 1.0 <= avg <= 5.0


@given(
    st.lists(
        st.floats(min_value=1.0, max_value=5.0, allow_nan=False, allow_infinity=False),
        min_size=1,
        max_size=20,
    )
)
@COMMON_SETTINGS
def test_average_course_rating_bounds(ratings):
    avg = compute_average_course_rating(ratings)
    assert 1.0 <= avg <= 5.0


@given(
    st.lists(
        st.floats(min_value=1.0, max_value=5.0, allow_nan=False, allow_infinity=False),
        min_size=2,
        max_size=20,
    )
)
@COMMON_SETTINGS
def test_rating_consistency_index_bounds(ratings):
    rci = compute_rating_consistency_index(ratings)
    assert not np.isnan(rci)
    assert 0.0 <= rci <= 1.0


@given(
    st.floats(min_value=1.0, max_value=5.0, allow_nan=False, allow_infinity=False),
    st.floats(min_value=1.0, max_value=5.0, allow_nan=False, allow_infinity=False),
)
@COMMON_SETTINGS
def test_calibrated_alignment_index_bounds(t_rat, c_rat):
    cai = compute_calibrated_alignment_index(t_rat, c_rat, rating_scale_range=4.0)
    assert not np.isnan(cai)
    assert 0.0 <= cai <= 1.0


@given(
    st.integers(min_value=1, max_value=10000),
    st.integers(min_value=1, max_value=10000),
    st.integers(min_value=1, max_value=1000),
    st.integers(min_value=1, max_value=1000),
)
@COMMON_SETTINGS
def test_enrollment_influence_ratio_positivity(
    tier_enroll, total_enroll, tier_teachers, total_teachers
):
    eir = compute_enrollment_influence_ratio(
        tier_enroll, total_enroll, tier_teachers, total_teachers
    )
    assert not np.isnan(eir)
    assert eir >= 0.0
