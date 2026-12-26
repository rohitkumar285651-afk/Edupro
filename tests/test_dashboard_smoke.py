"""
Streamlit dashboard smoke tests using streamlit.testing.v1.AppTest.
Verifies initial render, element hierarchy, and graceful empty filter handling.
"""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py")


def test_streamlit_app_renders():
    """Verify that the dashboard runs without exceptions and displays title."""
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=30)
    assert not at.exception
    # Check title
    assert len(at.title) >= 1
    assert "EduPro" in at.title[0].value
    # Check metrics are displayed
    assert len(at.metric) >= 5


def test_streamlit_app_empty_filter_graceful_handling():
    """Verify empty filter state shows warning and does not crash."""
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=30)
    assert not at.exception

    # Empty out the first multiselect (Expertise)
    if at.multiselect:
        at.multiselect[0].set_value([])
        at.run(timeout=30)
        assert not at.exception
        # Warning should be rendered
        assert len(at.warning) >= 1
        assert "No data matches" in at.warning[0].value
