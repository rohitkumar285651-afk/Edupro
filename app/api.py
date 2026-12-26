"""
EduPro FastAPI Application.
Exposes RESTful endpoints for real-time Excel ingestion, schema validation,
and backend ML statistical analysis. Serves the Google Stitch frontend.
"""

from __future__ import annotations

import logging
import math
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from edupro.config import (
    RAW_EXCEL_FILE,
)
from edupro.pipeline import ProcessResult, process_workbook_in_memory

logger = logging.getLogger(__name__)

app = FastAPI(
    title="EduPro Analytics API",
    description="Backend API for instructor performance and course quality evaluation",
    version="1.0.0",
)

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


def sanitize_for_json(obj: Any) -> Any:
    """Recursively convert NumPy scalars and NaN values to JSON-compliant primitives."""
    if isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize_for_json(v) for v in obj]
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, (np.floating, float)):
        return None if math.isnan(obj) or np.isnan(obj) else float(obj)
    if isinstance(obj, (np.integer, int)):
        return int(obj)
    if isinstance(obj, pd.Timestamp):
        return str(obj)
    return obj


def format_process_result(res: ProcessResult) -> dict[str, Any]:
    """Format ProcessResult into clean JSON-serializable dictionary."""
    out: dict[str, Any] = {
        "isValid": res.is_valid,
        "errors": res.errors,
        "rowCounts": res.row_counts,
        "metrics": res.metrics,
        "mlInsights": res.ml_insights,
        "topTeachers": [],
        "topCourses": [],
        "expertiseStats": [],
    }

    if res.teacher_level_df is not None:
        tdf = res.teacher_level_df.copy()
        # Top teachers by rating
        top_t = tdf.sort_values(by="TeacherRating", ascending=False).head(15)
        cols_t = [
            "TeacherID",
            "TeacherName",
            "Expertise",
            "YearsOfExperience",
            "TeacherRating",
            "num_courses",
            "mean_course_rating",
            "rci",
            "calibrated_alignment",
            "num_enrollments",
        ]
        available_cols = [c for c in cols_t if c in top_t.columns]
        out["topTeachers"] = top_t[available_cols].to_dict(orient="records")

        # Expertise aggregation
        exp_grp = (
            tdf.groupby("Expertise", observed=True)
            .agg(
                teacherCount=("TeacherID", "count"),
                avgRating=("TeacherRating", "mean"),
                avgExperience=("YearsOfExperience", "mean"),
                totalEnrollments=("num_enrollments", "sum"),
            )
            .reset_index()
            .sort_values(by="avgRating", ascending=False)
        )
        out["expertiseStats"] = exp_grp.to_dict(orient="records")

    if res.course_level_df is not None:
        cdf = res.course_level_df.copy()
        top_c = cdf.sort_values(by="CourseRating", ascending=False).head(15)
        cols_c = [
            "CourseID",
            "CourseName",
            "CourseCategory",
            "CourseLevel",
            "CourseRating",
            "total_enrollments",
            "total_revenue",
        ]
        available_cols_c = [c for c in cols_c if c in top_c.columns]
        out["topCourses"] = top_c[available_cols_c].to_dict(orient="records")

    return cast(dict[str, Any], sanitize_for_json(out))


@app.get("/api/health")
def health() -> dict[str, str]:
    """Healthcheck endpoint."""
    return {"status": "ok", "service": "EduPro ML Engine"}


@app.get("/api/baseline")
def get_baseline_analysis() -> dict[str, Any]:
    """Return precomputed metrics and ML insights on current production baseline."""
    if not Path(RAW_EXCEL_FILE).is_file():
        raise HTTPException(status_code=404, detail="Raw baseline Excel file not found.")

    res = process_workbook_in_memory(RAW_EXCEL_FILE, run_ml_models=True)
    return format_process_result(res)


@app.post("/api/upload")
async def upload_and_analyze(file: UploadFile = File(...)) -> dict[str, Any]:  # noqa: B008
    """
    Ingest uploaded Excel workbook, validate schemas, and run real-time ML analysis.
    """
    filename = file.filename or ""
    if not filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="Invalid file format. Please upload a valid Excel workbook (.xlsx).",
        )

    try:
        content = await file.read()
    except Exception as exc:
        logger.error("Failed to read uploaded file: %s", exc)
        raise HTTPException(status_code=400, detail="Failed to read uploaded file bytes.") from exc

    res = process_workbook_in_memory(content, run_ml_models=True)
    formatted = format_process_result(res)

    if not res.is_valid:
        logger.warning("Uploaded file validation failed: %s", res.errors)
        return formatted

    return formatted


@app.get("/api/download/template")
def download_template() -> FileResponse:
    """Download baseline Excel workbook as starter template."""
    raw_path = Path(RAW_EXCEL_FILE)
    if not raw_path.is_file():
        raise HTTPException(status_code=404, detail="Template file not found.")

    return FileResponse(
        path=raw_path,
        filename="EduPro_Online_Platform_Template.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.get("/api/download/pdf")
def download_pdf_report() -> FileResponse:
    """Download executive summary PDF report."""
    pdf_path = Path(__file__).resolve().parent.parent / "reports" / "executive_summary.pdf"
    if not pdf_path.is_file():
        raise HTTPException(
            status_code=404, detail="PDF report not found. Run reports generator first."
        )

    return FileResponse(
        path=pdf_path,
        filename="EduPro_Executive_Summary.pdf",
        media_type="application/pdf",
    )


# Mount static files if frontend folder exists

if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
