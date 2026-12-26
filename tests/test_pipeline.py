"""Tests for in-memory workbook pipeline and live ML analysis."""

from pathlib import Path

from edupro.config import RAW_EXCEL_FILE
from edupro.pipeline import process_workbook_in_memory


def test_process_workbook_in_memory_valid_file() -> None:
    """Verify processing valid Excel workbook from path."""
    res = process_workbook_in_memory(RAW_EXCEL_FILE, run_ml_models=True)
    assert res.is_valid is True
    assert len(res.errors) == 0
    assert res.teachers_df is not None
    assert res.courses_df is not None
    assert res.transactions_df is not None
    assert res.teacher_level_df is not None
    assert res.course_level_df is not None
    assert res.integrated_df is not None

    # Check metrics
    assert res.metrics["total_teachers"] == 60
    assert res.metrics["total_courses"] == 60
    assert res.metrics["total_transactions"] == 10000

    # Check ML insights
    assert "experience_correlation" in res.ml_insights
    assert "diminishing_returns" in res.ml_insights
    assert "enrollment_models" in res.ml_insights


def test_process_workbook_in_memory_bytes() -> None:
    """Verify processing valid Excel workbook from in-memory bytes buffer."""
    raw_bytes = Path(RAW_EXCEL_FILE).read_bytes()
    res = process_workbook_in_memory(raw_bytes, run_ml_models=False)
    assert res.is_valid is True
    assert res.metrics["total_teachers"] == 60
    assert res.metrics["total_courses"] == 60


def test_process_workbook_in_memory_invalid_bytes() -> None:
    """Verify graceful error reporting when invalid file is uploaded."""
    invalid_bytes = b"not a valid zip or excel file content"
    res = process_workbook_in_memory(invalid_bytes)
    assert res.is_valid is False
    assert len(res.errors) > 0
    assert any("Parsing Error" in err or "Workbook" in err for err in res.errors)
