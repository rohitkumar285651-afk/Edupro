"""
EduPro Statistical Analysis Module
Provides rigorous inferential methods, uncertainty quantification (bootstrap CIs),
multiple-testing corrections, effect size estimation, and non-linear regression tests.
"""

from __future__ import annotations

import logging
from typing import Any, Sequence

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.multitest import multipletests

logger = logging.getLogger(__name__)


def bootstrap_correlation_ci(
    x: Sequence[float],
    y: Sequence[float],
    method: str = "spearman",
    n_bootstraps: int = 2000,
    ci: float = 0.95,
    random_state: int = 42,
) -> tuple[float, float, float]:
    """
    Compute bootstrap confidence intervals for correlation coefficients.

    Args:
        x: First variable array.
        y: Second variable array.
        method: 'spearman' or 'pearson'.
        n_bootstraps: Number of bootstrap resamples (default 2,000).
        ci: Confidence level (default 0.95).
        random_state: Seed for reproducibility.

    Returns:
        tuple[float, float, float]: (observed_estimate, ci_lower, ci_upper).
    """
    arr_x = np.asarray(x, dtype=float)
    arr_y = np.asarray(y, dtype=float)
    valid_mask = ~np.isnan(arr_x) & ~np.isnan(arr_y)
    arr_x, arr_y = arr_x[valid_mask], arr_y[valid_mask]

    n = len(arr_x)
    if n < 4:
        return float(np.nan), float(np.nan), float(np.nan)

    corr_fn = (
        (lambda a, b: stats.spearmanr(a, b).statistic)
        if method.lower() == "spearman"
        else (lambda a, b: stats.pearsonr(a, b).statistic)
    )

    observed = float(corr_fn(arr_x, arr_y))

    rng = np.random.default_rng(random_state)
    boot_estimates = np.empty(n_bootstraps, dtype=float)

    for i in range(n_bootstraps):
        idx = rng.choice(n, size=n, replace=True)
        boot_estimates[i] = corr_fn(arr_x[idx], arr_y[idx])

    alpha = (1.0 - ci) / 2.0
    ci_lower = float(np.percentile(boot_estimates, alpha * 100))
    ci_upper = float(np.percentile(boot_estimates, (1.0 - alpha) * 100))

    return observed, ci_lower, ci_upper


def permutation_test_correlation(
    x: Sequence[float],
    y: Sequence[float],
    method: str = "spearman",
    n_permutations: int = 10000,
    random_state: int = 42,
) -> tuple[float, float]:
    """
    Compute non-parametric permutation p-value for correlation.

    Args:
        x: First variable array.
        y: Second variable array.
        method: 'spearman' or 'pearson'.
        n_permutations: Number of random permutations (default 10,000).
        random_state: Random seed.

    Returns:
        tuple[float, float]: (observed_stat, permutation_p_value).
    """
    arr_x = np.asarray(x, dtype=float)
    arr_y = np.asarray(y, dtype=float)
    valid_mask = ~np.isnan(arr_x) & ~np.isnan(arr_y)
    arr_x, arr_y = arr_x[valid_mask], arr_y[valid_mask]

    n = len(arr_x)
    if n < 4:
        return float(np.nan), float(np.nan)

    corr_fn = (
        (lambda a, b: stats.spearmanr(a, b).statistic)
        if method.lower() == "spearman"
        else (lambda a, b: stats.pearsonr(a, b).statistic)
    )

    observed = float(corr_fn(arr_x, arr_y))
    abs_observed = abs(observed)

    rng = np.random.default_rng(random_state)
    perm_y = arr_y.copy()
    count_extreme = 0

    for _ in range(n_permutations):
        rng.shuffle(perm_y)
        perm_stat = corr_fn(arr_x, perm_y)
        if abs(perm_stat) >= abs_observed:
            count_extreme += 1

    p_value = float((count_extreme + 1) / (n_permutations + 1))
    return observed, p_value


def evaluate_diminishing_returns(
    experience: Sequence[float],
    ratings: Sequence[float],
) -> dict[str, Any]:
    """
    Formally evaluate non-linear diminishing returns of experience on ratings
    by contrasting Linear vs. Quadratic OLS models.

    Args:
        experience: Years of experience array.
        ratings: Teacher or course ratings.

    Returns:
        dict[str, Any]: Model metrics (AIC, BIC, Adj R2, quadratic p-value, verdict).
    """
    df = pd.DataFrame({"exp": experience, "rat": ratings}).dropna()
    if len(df) < 5:
        return {"error": "Sample size too small"}

    # Linear Model: Rating = b0 + b1*Exp
    x_lin = sm.add_constant(df["exp"])
    lin_fit = sm.OLS(df["rat"], x_lin).fit()

    # Quadratic Model: Rating = b0 + b1*Exp + b2*Exp^2
    df["exp_sq"] = df["exp"] ** 2
    x_quad = sm.add_constant(df[["exp", "exp_sq"]])
    quad_fit = sm.OLS(df["rat"], x_quad).fit()

    p_quad = float(quad_fit.pvalues.get("exp_sq", np.nan))
    coef_quad = float(quad_fit.params.get("exp_sq", np.nan))

    # Evidence evaluation
    # Quadratic improvement if AIC lower and quadratic term p < 0.05
    aic_diff = float(lin_fit.aic - quad_fit.aic)  # positive means quad has lower AIC
    bic_diff = float(lin_fit.bic - quad_fit.bic)

    has_diminishing_returns = (coef_quad < 0) and (p_quad < 0.05) and (aic_diff > 2.0)

    # Inflection point: x = -b1 / (2*b2)
    b1 = float(quad_fit.params.get("exp", 0.0))
    b2 = coef_quad
    inflection_point = float(-b1 / (2.0 * b2)) if (b2 != 0 and b1 != 0) else None

    return {
        "linear": {
            "r2_adj": float(lin_fit.rsquared_adj),
            "aic": float(lin_fit.aic),
            "bic": float(lin_fit.bic),
            "p_value": float(lin_fit.pvalues.get("exp", np.nan)),
        },
        "quadratic": {
            "r2_adj": float(quad_fit.rsquared_adj),
            "aic": float(quad_fit.aic),
            "bic": float(quad_fit.bic),
            "quad_coef": coef_quad,
            "quad_p_value": p_quad,
            "inflection_point_years": inflection_point,
        },
        "aic_difference": aic_diff,
        "bic_difference": bic_diff,
        "diminishing_returns_confirmed": has_diminishing_returns,
        "summary": (
            "Statistically significant diminishing returns detected"
            if has_diminishing_returns
            else "Linear specification preferred or diminishing return term not statistically significant"
        ),
    }


def compute_cohens_d(group1: Sequence[float], group2: Sequence[float]) -> float:
    """Compute Cohen's d effect size between two independent groups."""
    g1 = np.asarray(group1, dtype=float)
    g2 = np.asarray(group2, dtype=float)
    g1, g2 = g1[~np.isnan(g1)], g2[~np.isnan(g2)]

    n1, n2 = len(g1), len(g2)
    if n1 < 2 or n2 < 2:
        return float(np.nan)

    var1 = np.var(g1, ddof=1)
    var2 = np.var(g2, ddof=1)
    pooled_sd = np.sqrt(((n1 - 1) * var1 + (n2 - 1) * var2) / (n1 + n2 - 2))

    if pooled_sd == 0:
        return 0.0

    return float((np.mean(g1) - np.mean(g2)) / pooled_sd)


def compute_cliffs_delta(group1: Sequence[float], group2: Sequence[float]) -> float:
    """Compute non-parametric Cliff's delta effect size."""
    g1 = np.asarray(group1, dtype=float)
    g2 = np.asarray(group2, dtype=float)
    g1, g2 = g1[~np.isnan(g1)], g2[~np.isnan(g2)]

    n1, n2 = len(g1), len(g2)
    if n1 == 0 or n2 == 0:
        return float(np.nan)

    diff = g1[:, None] - g2[None, :]
    delta = (np.sum(diff > 0) - np.sum(diff < 0)) / (n1 * n2)
    return float(delta)


def compute_eta_squared(f_stat: float, df_between: int, df_within: int) -> float:
    """Compute ANOVA Eta-squared effect size."""
    if df_between <= 0 or df_within <= 0 or np.isnan(f_stat):
        return float(np.nan)
    return float((f_stat * df_between) / (f_stat * df_between + df_within))


def multiple_comparison_correction(
    p_values: Sequence[float],
    method: str = "fdr_bh",
    alpha: float = 0.05,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Apply multiple hypothesis testing correction.

    Args:
        p_values: Sequence of unadjusted p-values.
        method: 'fdr_bh' (Benjamini-Hochberg) or 'holm' (Holm-Bonferroni).
        alpha: Target error rate.

    Returns:
        tuple[np.ndarray, np.ndarray]: (rejected_boolean_array, adjusted_p_values).
    """
    p_arr = np.asarray(p_values, dtype=float)
    reject, p_adjusted, _, _ = multipletests(p_arr, alpha=alpha, method=method)
    return reject, p_adjusted


def analyze_enrollment_relationship(
    teachers_df: pd.DataFrame,
) -> dict[str, Any]:
    """
    Conduct rigorous enrollment analysis checking skew, Spearman rank correlation,
    and OLS regression with log transform and confounder control.

    Args:
        teachers_df: DataFrame with TeacherRating, num_enrollments, YearsOfExperience, Expertise.

    Returns:
        dict[str, Any]: Model outputs, skewness metrics, and adjusted effect estimates.
    """
    df = teachers_df.dropna(subset=["TeacherRating", "num_enrollments"]).copy()
    if len(df) < 10:
        return {"error": "Insufficient sample size"}

    raw_skew = float(stats.skew(df["num_enrollments"]))
    df["log_enrollments"] = np.log1p(df["num_enrollments"])
    log_skew = float(stats.skew(df["log_enrollments"]))

    # Bivariate Spearman
    rho, p_rho = stats.spearmanr(df["TeacherRating"], df["num_enrollments"])
    # Bivariate Pearson
    r_raw, p_r_raw = stats.pearsonr(df["TeacherRating"], df["num_enrollments"])
    # Pearson on log enrollments
    r_log, p_r_log = stats.pearsonr(df["TeacherRating"], df["log_enrollments"])

    # Multiple regression controlling for experience
    x_multi = sm.add_constant(df[["TeacherRating", "YearsOfExperience"]])
    model_adj = sm.OLS(df["log_enrollments"], x_multi).fit()

    return {
        "raw_enrollment_skew": raw_skew,
        "log_enrollment_skew": log_skew,
        "spearman_rho": float(rho),
        "spearman_p_value": float(p_rho),
        "pearson_raw_r": float(r_raw),
        "pearson_raw_p": float(p_r_raw),
        "pearson_log_r": float(r_log),
        "pearson_log_p": float(p_r_log),
        "adjusted_model": {
            "r2_adj": float(model_adj.rsquared_adj),
            "rating_coef": float(model_adj.params.get("TeacherRating", np.nan)),
            "rating_p_value": float(model_adj.pvalues.get("TeacherRating", np.nan)),
            "exp_coef": float(model_adj.params.get("YearsOfExperience", np.nan)),
            "exp_p_value": float(model_adj.pvalues.get("YearsOfExperience", np.nan)),
        },
        "verdict": (
            "No significant association between teacher rating and enrollment volume after controlling for skew and experience"
            if model_adj.pvalues.get("TeacherRating", 1.0) > 0.05
            else "Statistically significant relationship detected after confounder adjustment"
        ),
    }
