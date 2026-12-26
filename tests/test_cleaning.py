"""
Unit tests for edupro.cleaning
"""

import pandas as pd
import pytest

from edupro.cleaning import (
    TeacherRecord,
    audit_and_clean_courses,
    audit_and_clean_teachers,
    audit_and_clean_transactions,
)


@pytest.fixture
def sample_teachers_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "TeacherID": "TC00001",
                "TeacherName": "Alice Smith",
                "Age": 35,
                "Gender": "Female",
                "Expertise": "Python",
                "YearsOfExperience": 5,
                "TeacherRating": 4.5,
            },
            {
                "TeacherID": "TC00002",
                "TeacherName": "Bob Jones",
                "Age": 42,
                "Gender": "Male",
                "Expertise": "Design",
                "YearsOfExperience": 12,
                "TeacherRating": 3.8,
            },
        ]
    )


@pytest.fixture
def sample_courses_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "CourseID": "CR00001",
                "CourseName": "Intro to Python",
                "CourseCategory": "Programming",
                "CourseType": "Free",
                "CourseLevel": "Beginner",
                "CoursePrice": 0.0,
                "CourseDuration": 15.0,
                "CourseRating": 4.8,
            },
            {
                "CourseID": "CR00002",
                "CourseName": "Advanced UI/UX",
                "CourseCategory": "Design",
                "CourseType": "Paid",
                "CourseLevel": "Advanced",
                "CoursePrice": 199.99,
                "CourseDuration": 30.0,
                "CourseRating": 3.5,
            },
        ]
    )


@pytest.fixture
def sample_transactions_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "TransactionID": "TT00001",
                "UserID": "U00001",
                "CourseID": "CR00001",
                "TransactionDate": "2025-01-15",
                "Amount": 0.0,
                "PaymentMethod": "PayPal",
                "TeacherID": "TC00001",
            },
            {
                "TransactionID": "TT00002",
                "UserID": "U00002",
                "CourseID": "CR00002",
                "TransactionDate": "2025-02-10",
                "Amount": 199.99,
                "PaymentMethod": "Credit Card",
                "TeacherID": "TC00002",
            },
        ]
    )


def test_clean_teachers_valid(sample_teachers_df):
    clean_df, audit = audit_and_clean_teachers(sample_teachers_df)
    assert len(clean_df) == 2
    assert audit["is_id_unique"] is True
    assert audit["pydantic_violations"] == 0


def test_clean_teachers_duplicate_id_raises(sample_teachers_df):
    dup_df = pd.concat([sample_teachers_df, sample_teachers_df.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="TeacherID must be strictly unique"):
        audit_and_clean_teachers(dup_df)


def test_clean_courses_valid(sample_courses_df):
    clean_df, audit = audit_and_clean_courses(sample_courses_df)
    assert len(clean_df) == 2
    assert audit["is_id_unique"] is True
    assert audit["pydantic_violations"] == 0


def test_clean_transactions_valid(sample_transactions_df):
    valid_courses = {"CR00001", "CR00002"}
    valid_teachers = {"TC00001", "TC00002"}
    clean_df, audit = audit_and_clean_transactions(
        sample_transactions_df, valid_courses, valid_teachers
    )
    assert len(clean_df) == 2
    assert audit["orphan_courses_count"] == 0
    assert audit["orphan_teachers_count"] == 0


def test_clean_transactions_orphan_course_raises(sample_transactions_df):
    valid_courses = {"CR00001"}  # Missing CR00002
    valid_teachers = {"TC00001", "TC00002"}
    with pytest.raises(ValueError, match="Orphan CourseIDs found"):
        audit_and_clean_transactions(sample_transactions_df, valid_courses, valid_teachers)


def test_pydantic_bounds():
    # Valid record
    rec = TeacherRecord(
        TeacherID="TC1",
        TeacherName="Test",
        Age=30,
        Gender="Male",
        Expertise="AI",
        YearsOfExperience=5,
        TeacherRating=4.0,
    )
    assert rec.Age == 30

    from pydantic import ValidationError

    # Invalid rating > 5.0
    with pytest.raises(ValidationError):
        TeacherRecord(
            TeacherID="TC1",
            TeacherName="Test",
            Age=30,
            Gender="Male",
            Expertise="AI",
            YearsOfExperience=5,
            TeacherRating=5.5,
        )
