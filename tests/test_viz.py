"""
Unit tests for edupro.viz figure builders.
Verifies all charts generate valid Plotly figures without exceptions.
"""

import pandas as pd
import pytest

from edupro.config import COURSE_LEVEL_PARQUET_FILE, TEACHER_LEVEL_PARQUET_FILE
from edupro.viz import (
    plot_category_level_heatmap,
    plot_enrollment_influence_ratio,
    plot_experience_bands,
    plot_experience_vs_rating,
    plot_expertise_insights,
    plot_rating_distributions,
    plot_tier_comparison,
)


@pytest.fixture
def sample_data():
    t_df = pd.read_parquet(TEACHER_LEVEL_PARQUET_FILE)
    c_df = pd.read_parquet(COURSE_LEVEL_PARQUET_FILE)
    return t_df, c_df


def test_plot_rating_distributions(sample_data):
    t_df, c_df = sample_data
    fig = plot_rating_distributions(t_df, c_df)
    assert fig is not None
    assert len(fig.data) == 2


def test_plot_experience_vs_rating(sample_data):
    t_df, _ = sample_data
    fig = plot_experience_vs_rating(t_df, show_trendline=False)
    assert fig is not None


def test_plot_experience_bands(sample_data):
    t_df, _ = sample_data
    fig = plot_experience_bands(t_df)
    assert fig is not None
    assert len(fig.data) >= 1


def test_plot_category_level_heatmap(sample_data):
    _, c_df = sample_data
    fig = plot_category_level_heatmap(c_df)
    assert fig is not None


def test_plot_tier_comparison(sample_data):
    t_df, _ = sample_data
    fig = plot_tier_comparison(t_df)
    assert fig is not None


def test_plot_enrollment_influence_ratio():
    fig = plot_enrollment_influence_ratio({"Low": 0.98, "Mid": 1.01, "High": 1.01})
    assert fig is not None


def test_plot_expertise_insights(sample_data):
    t_df, _ = sample_data
    fig = plot_expertise_insights(t_df)
    assert fig is not None
