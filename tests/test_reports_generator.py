"""Smoke and integration tests for report generation."""

from pathlib import Path

from edupro.reports_generator import generate_all_reports


def test_generate_all_reports_success() -> None:
    """Verify end-to-end report and figure generation."""
    generate_all_reports()

    # Verify figures
    fig_dir = Path("reports/figures")
    assert fig_dir.exists()
    assert (fig_dir / "figure1_rating_distributions.png").exists()
    assert (fig_dir / "figure2_experience_vs_rating.png").exists()
    assert (fig_dir / "figure3_category_level_heatmap.png").exists()
    assert (fig_dir / "figure4_tier_comparison_eir.png").exists()

    # Verify documents
    assert Path("reports/research_paper.md").exists()
    assert Path("reports/executive_summary.md").exists()
    assert Path("reports/research_paper.pdf").exists()
    assert Path("reports/executive_summary.pdf").exists()
