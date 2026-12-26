"""
Unit tests for edupro.analysis
Bootstrap CIs, permutation test, effect sizes, diminishing returns, multiple comparison.
"""

import numpy as np
import pytest

from edupro.analysis import (
    bootstrap_correlation_ci,
    compute_cliffs_delta,
    compute_cohens_d,
    compute_eta_squared,
    evaluate_diminishing_returns,
    multiple_comparison_correction,
    permutation_test_correlation,
)


def test_bootstrap_correlation_ci():
    np.random.seed(42)
    x = np.linspace(1, 10, 20)
    y = x * 2 + np.random.normal(0, 1, 20)
    observed, lower, upper = bootstrap_correlation_ci(
        x, y, method="spearman", n_bootstraps=200, random_state=42
    )
    assert lower <= observed <= upper
    assert observed > 0.8


def test_permutation_test_correlation():
    x = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    y = [2, 4, 6, 8, 10, 12, 14, 16, 18, 20]
    obs, p = permutation_test_correlation(x, y, n_permutations=200, random_state=42)
    assert pytest.approx(obs, 1e-6) == 1.0
    assert p < 0.05


def test_evaluate_diminishing_returns():
    # Synthetic quadratic curve: y = 1 + 2*x - 0.1*x^2
    x = np.linspace(1, 20, 30)
    y = 1 + 2 * x - 0.1 * (x**2)
    res = evaluate_diminishing_returns(x, y)
    assert "linear" in res
    assert "quadratic" in res
    assert res["quadratic"]["quad_coef"] < 0
    assert res["diminishing_returns_confirmed"] is True


def test_effect_sizes():
    g1 = [10, 12, 14, 16]
    g2 = [2, 4, 6, 8]
    d = compute_cohens_d(g1, g2)
    assert d > 2.0  # Large effect size
    delta = compute_cliffs_delta(g1, g2)
    assert delta == 1.0  # All values in g1 > all in g2

    eta = compute_eta_squared(f_stat=10.0, df_between=2, df_within=50)
    assert pytest.approx(eta, 1e-4) == 20.0 / 70.0


def test_multiple_comparison_correction():
    p_vals = [0.001, 0.01, 0.04, 0.20, 0.50]
    reject, p_adj = multiple_comparison_correction(p_vals, method="fdr_bh", alpha=0.05)
    assert len(reject) == 5
    assert all(p_adj >= np.array(p_vals))  # Adjusted p-values are never smaller than raw
