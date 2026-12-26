"""
Unit tests for edupro.loader
"""

import pytest

from edupro.config import RAW_EXCEL_FILE
from edupro.loader import EXPECTED_COLUMNS, load_raw_sheets


def test_load_raw_sheets_success():
    """Verify that all sheets load with expected columns and non-empty data."""
    sheets = load_raw_sheets(RAW_EXCEL_FILE)
    assert set(sheets.keys()) == set(EXPECTED_COLUMNS.keys())
    for name, expected_cols in EXPECTED_COLUMNS.items():
        df = sheets[name]
        assert not df.empty
        for col in expected_cols:
            assert col in df.columns


def test_load_raw_sheets_file_not_found():
    """Verify FileNotFoundError is raised when file does not exist."""
    with pytest.raises(FileNotFoundError):
        load_raw_sheets("non_existent_file.xlsx")
