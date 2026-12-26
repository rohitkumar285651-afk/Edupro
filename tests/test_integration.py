"""
Unit tests for edupro.integration
Pipeline execution, referential integrity, hash verification.
"""

from pathlib import Path

import pandas as pd
import pytest

from edupro.config import (
    COURSE_LEVEL_CSV_FILE,
    COURSE_LEVEL_PARQUET_FILE,
    INTEGRATED_CSV_FILE,
    INTEGRATED_PARQUET_FILE,
    RAW_EXCEL_FILE,
    TEACHER_LEVEL_CSV_FILE,
    TEACHER_LEVEL_PARQUET_FILE,
)
from edupro.integration import (
    compute_file_sha256,
    run_pipeline,
    verify_or_record_raw_hash,
)


def test_compute_file_sha256():
    hash_val = compute_file_sha256(RAW_EXCEL_FILE)
    assert len(hash_val) == 64
    assert all(c in "0123456789abcdef" for c in hash_val)


def test_verify_or_record_raw_hash_tamper(tmp_path: Path):
    dummy_file = tmp_path / "test.txt"
    dummy_file.write_text("initial content", encoding="utf-8")
    hash_file = tmp_path / "test.sha256"

    # Record
    h1 = verify_or_record_raw_hash(dummy_file, hash_file)
    assert h1 == compute_file_sha256(dummy_file)

    # Tamper
    dummy_file.write_text("tampered content", encoding="utf-8")
    with pytest.raises(ValueError, match="unexpectedly modified"):
        verify_or_record_raw_hash(dummy_file, hash_file)


def test_pipeline_artifacts_exist_and_non_empty():
    results = run_pipeline()
    assert results["integrated_rows"] == 10000
    assert results["teachers_rows"] == 60
    assert results["courses_rows"] == 60

    for f in [
        INTEGRATED_PARQUET_FILE,
        INTEGRATED_CSV_FILE,
        TEACHER_LEVEL_PARQUET_FILE,
        TEACHER_LEVEL_CSV_FILE,
        COURSE_LEVEL_PARQUET_FILE,
        COURSE_LEVEL_CSV_FILE,
    ]:
        assert f.is_file()
        assert f.stat().st_size > 0

    # Load and check primary keys
    t_df = pd.read_parquet(TEACHER_LEVEL_PARQUET_FILE)
    assert t_df["TeacherID"].is_unique
    assert "rci" in t_df.columns
    assert "tier" in t_df.columns

    c_df = pd.read_parquet(COURSE_LEVEL_PARQUET_FILE)
    assert c_df["CourseID"].is_unique
    assert "primary_teacher_id" in c_df.columns
