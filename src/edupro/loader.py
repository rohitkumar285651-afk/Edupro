"""
EduPro Loader Module
Loads raw Excel data sheets with schema checks and referential checks.
"""

from __future__ import annotations

import io
import logging
from pathlib import Path
from typing import BinaryIO

import pandas as pd

from edupro.config import (
    RAW_EXCEL_FILE,
    SHEET_COURSES,
    SHEET_TEACHERS,
    SHEET_TRANSACTIONS,
    SHEET_USERS,
)

logger = logging.getLogger(__name__)

EXPECTED_COLUMNS = {
    SHEET_USERS: ["UserID", "UserName", "Age", "Gender", "Email"],
    SHEET_TEACHERS: [
        "TeacherID",
        "TeacherName",
        "Age",
        "Gender",
        "Expertise",
        "YearsOfExperience",
        "TeacherRating",
    ],
    SHEET_COURSES: [
        "CourseID",
        "CourseName",
        "CourseCategory",
        "CourseType",
        "CourseLevel",
        "CoursePrice",
        "CourseDuration",
        "CourseRating",
    ],
    SHEET_TRANSACTIONS: [
        "TransactionID",
        "UserID",
        "CourseID",
        "TransactionDate",
        "Amount",
        "PaymentMethod",
        "TeacherID",
    ],
}


def load_raw_sheets(
    excel_source: Path | str | io.BytesIO | BinaryIO | bytes = RAW_EXCEL_FILE,
) -> dict[str, pd.DataFrame]:
    """
    Load raw Excel workbook and return dictionary of DataFrames by sheet name.

    Args:
        excel_source: Path to raw Excel file, or file-like buffer / bytes.

    Returns:
        dict[str, pd.DataFrame]: Dictionary mapping sheet names to DataFrames.

    Raises:
        FileNotFoundError: If the Excel file path does not exist.
        ValueError: If a required sheet or required column is missing.
    """
    if isinstance(excel_source, (str, Path)):
        path = Path(excel_source)
        if not path.is_file():
            logger.error("Raw data file not found at: %s", path)
            raise FileNotFoundError(f"Raw data file not found at: {path}")
        source_name = str(path)
        excel_file = pd.ExcelFile(path)
    elif isinstance(excel_source, bytes):
        excel_file = pd.ExcelFile(io.BytesIO(excel_source))
        source_name = "<bytes buffer>"
    else:
        excel_file = pd.ExcelFile(excel_source)
        source_name = getattr(excel_source, "name", "<buffer>")

    logger.info("Reading Excel file from: %s", source_name)

    sheets: dict[str, pd.DataFrame] = {}
    for sheet_name, expected_cols in EXPECTED_COLUMNS.items():
        if sheet_name not in excel_file.sheet_names:
            logger.error("Required sheet '%s' missing from %s", sheet_name, source_name)
            raise ValueError(f"Required sheet '{sheet_name}' missing from {source_name}")

        df = excel_file.parse(sheet_name)
        # Verify columns
        missing_cols = set(expected_cols) - set(df.columns)
        if missing_cols:
            logger.error("Sheet '%s' missing columns: %s", sheet_name, missing_cols)
            raise ValueError(f"Sheet '{sheet_name}' missing expected columns: {missing_cols}")

        sheets[sheet_name] = df
        logger.info("Loaded sheet '%s': shape %s", sheet_name, df.shape)

    return sheets
