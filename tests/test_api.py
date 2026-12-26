"""Unit and integration tests for EduPro FastAPI backend and endpoints."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.api import app
from edupro.config import RAW_EXCEL_FILE

client = TestClient(app)


def test_api_health() -> None:
    """Verify health endpoint."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_api_baseline() -> None:
    """Verify baseline analysis endpoint returns valid KPIs."""
    response = client.get("/api/baseline")
    assert response.status_code == 200
    data = response.json()
    assert data["isValid"] is True
    assert data["metrics"]["total_teachers"] == 60
    assert data["metrics"]["total_courses"] == 60
    assert len(data["topTeachers"]) > 0
    assert len(data["expertiseStats"]) > 0


def test_api_upload_valid_file() -> None:
    """Verify file upload endpoint with valid Excel workbook."""
    file_bytes = Path(RAW_EXCEL_FILE).read_bytes()
    response = client.post(
        "/api/upload",
        files={
            "file": (
                "EduPro_Platform.xlsx",
                file_bytes,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["isValid"] is True
    assert data["metrics"]["total_teachers"] == 60


def test_api_upload_invalid_extension() -> None:
    """Verify rejection of non-xlsx file extensions."""
    response = client.post(
        "/api/upload",
        files={"file": ("malicious.txt", b"plain text", "text/plain")},
    )
    assert response.status_code == 400
    assert "Invalid file format" in response.json()["detail"]


def test_api_download_template() -> None:
    """Verify template download endpoint."""
    response = client.get("/api/download/template")
    assert response.status_code == 200
    assert len(response.content) > 1000


def test_api_download_pdf() -> None:
    """Verify PDF report download endpoint."""
    response = client.get("/api/download/pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert len(response.content) > 1000


def test_api_serves_frontend() -> None:
    """Verify that root endpoint serves Google Stitch frontend HTML."""
    response = client.get("/")
    assert response.status_code == 200
    assert "EduPro Analytics" in response.text
    assert "Instructor Performance" in response.text
