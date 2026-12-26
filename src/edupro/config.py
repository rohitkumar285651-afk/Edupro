"""
EduPro Configuration Module
Defines project paths, column constants, threshold bounds, random seeds,
and logging configurations with python-dotenv environment overrides.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Load optional .env file
load_dotenv()

# Base Paths (Relative to repository root, zero hardcoded absolute paths)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
DOCS_DIR = PROJECT_ROOT / "docs"

# Data Files
RAW_EXCEL_FILE = RAW_DATA_DIR / os.getenv("EDUPRO_RAW_FILE", "EduPro Online Platform.xlsx")
RAW_HASH_FILE = PROCESSED_DATA_DIR / "raw_file.sha256"

INTEGRATED_PARQUET_FILE = PROCESSED_DATA_DIR / "integrated_transactions.parquet"
INTEGRATED_CSV_FILE = PROCESSED_DATA_DIR / "integrated_transactions.csv"
TEACHER_LEVEL_PARQUET_FILE = PROCESSED_DATA_DIR / "teacher_level.parquet"
TEACHER_LEVEL_CSV_FILE = PROCESSED_DATA_DIR / "teacher_level.csv"
COURSE_LEVEL_PARQUET_FILE = PROCESSED_DATA_DIR / "course_level.parquet"
COURSE_LEVEL_CSV_FILE = PROCESSED_DATA_DIR / "course_level.csv"

# Sheet Names
SHEET_USERS = "Users"
SHEET_TEACHERS = "Teachers"
SHEET_COURSES = "Courses"
SHEET_TRANSACTIONS = "Transactions"

# Reproducibility Seeds
RANDOM_SEED = int(os.getenv("EDUPRO_RANDOM_SEED", "42"))
BOOTSTRAP_RESAMPLES = int(os.getenv("EDUPRO_BOOTSTRAP_RESAMPLES", "2000"))
PERMUTATION_RESAMPLES = int(os.getenv("EDUPRO_PERMUTATION_RESAMPLES", "10000"))

# Quality and Domain Constraints
MIN_RATING = 1.0
MAX_RATING = 5.0
RATING_SCALE_RANGE = 4.0  # 5.0 - 1.0
MIN_TEACHER_AGE = 21
MAX_TEACHER_AGE = 100
MIN_EXPERIENCE_YEARS = 0
MAX_EXPERIENCE_YEARS = 60

# Experience Bands
EXPERIENCE_BINS = [-1, 2, 5, 10, 100]
EXPERIENCE_LABELS = ["0-2 yrs", "3-5 yrs", "6-10 yrs", "10+ yrs"]

# Teacher Rating Tiers
TIER_LOW = "Low"
TIER_MID = "Mid"
TIER_HIGH = "High"

# Logging Format
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_LEVEL = os.getenv("EDUPRO_LOG_LEVEL", "INFO")
