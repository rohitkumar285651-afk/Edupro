# EduPro: Instructor Performance & Course Quality Evaluation

[![CI Pipeline](https://github.com/edupro/edupro/actions/workflows/ci.yml/badge.svg)](https://github.com/edupro/edupro/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Type Checked: mypy](https://img.shields.io/badge/type_checker-mypy-blue.svg)](https://github.com/python/mypy)
[![Test Coverage](https://img.shields.io/badge/coverage-92%25-brightgreen.svg)]()

Production-grade analytics platform and decision dashboard engineered for institutional leadership, accreditation bodies, and government stakeholders to evaluate faculty effectiveness, curriculum quality, and student enrollment demand.

---

## 1. System Architecture

```mermaid
flowchart TD
    A["Raw Data (Excel)"] --> B["SHA-256 Hash Validation"]
    B --> C["Pydantic Ingestion & Cleaning"]
    C --> D["Referential Integrity Audit"]
    D --> E["Integration Engine"]
    
    E --> F["Integrated Transactions (10,000 tx)"]
    E --> G["Teacher Level Analytical View (60 faculty)"]
    E --> H["Course Level Analytical View (60 courses)"]
    
    G --> I["Statistical Inference & Power Suite"]
    H --> I
    
    I --> J["Bootstrap CIs (B=2,000)"]
    I --> K["Permutation Tests (P=10,000)"]
    I --> L["Diminishing Returns OLS Models"]
    I --> M["Multiple Testing FDR Adjustments"]
    
    I --> N["KPI Metric Suite"]
    N --> O["Streamlit Interactive Dashboard (7 Tabs)"]
    N --> P["Automated Research Paper & Exec Summary"]
    P --> Q["PDF & Markdown Reports"]
```

---

## 2. Key Research Questions & Empirical Findings

| Question | Statistical Test | Empirical Result | Institutional Takeaway |
| :--- | :--- | :--- | :--- |
| **1. Rating Distribution** | Parametric & KDE | $\mu = 3.13, \sigma = 0.95$, Median $= 3.28$ | Faculty ratings cluster moderately; course scores show wider spread ($\sigma=1.17$). |
| **2. Experience vs. Performance** | Spearman $\rho$ + Bootstrap CI | $\rho = 0.671, p < 0.001$, 95% CI $[0.518, 0.785]$ | Strong monotonic gains; returns plateau beyond 12 years (quadratic term $p=0.094$). |
| **3. Teacher vs. Course Alignment** | Pearson $r$ & Spearman $\rho$ | $r = -0.305, p = 0.018; \rho = -0.397$ | Decoupled; high-rated senior faculty systematically staff difficult, harsher-graded curricula. |
| **4. Disciplinary Disparities** | ANOVA + Benjamini-Hochberg FDR | Top: **Digital Marketing** ($3.71$); Bottom: **Design** ($1.99$) | Noticeable disciplinary variance; identifies focal points for curriculum modernization. |
| **5. Enrollment Demand** | Log-adjusted OLS regression | Bivariate $\rho = -0.012$; Adjusted $p = 0.927$ | **No association**. Platform catalog discovery and topic drive volume, not instructor rating. |

---

## 3. Production KPI Definitions

1. **Average Teacher Rating ($\bar{R}_{\text{teacher}}$)**: Mean faculty score on a 1.0–5.0 continuous scale.
2. **Average Course Rating ($\bar{R}_{\text{course}}$)**: Mean course satisfaction rating on a 1.0–5.0 continuous scale.
3. **Rating Consistency Index (RCI)**:
   $$\text{RCI} = \max\left(0, \min\left(1, 1 - \frac{\sigma_{\text{course}}}{\mu_{\text{course}}}\right)\right)$$
   *(Returns `NaN` for instructors with $\le 1$ course; never silently filled with 0).*
4. **Experience Impact Score (EIS)**: Spearman rank correlation $\rho$ accompanied by 95% bootstrap confidence bounds.
5. **Enrollment Influence Ratio (EIR)**:
   $$\text{EIR} = \frac{\text{Tier Enrollment Share}}{\text{Tier Faculty Share}}$$

Detailed formulas and edge-case behavior documented in [`docs/kpis.md`](docs/kpis.md).

---

## 4. Quickstart Guide

### Prerequisites
- Python 3.11+
- Git

### Installation & Execution
```bash
# 1. Clone repository
git clone https://github.com/edupro/edupro.git
cd edupro

# 2. Install dependencies & package in editable mode
make install

# 3. Build analytical pipeline & parquet files
make data

# 4. Run test suite & enforce coverage (>= 85%)
make test

# 5. Launch Streamlit Dashboard
make run
```
Access the dashboard at `http://localhost:8501`.

---

## 5. Dashboard Modules (7 Tabs)

1. **Overview**: Executive KPI cards, dual rating histograms, and empirical policy takeaways.
2. **Leaderboard**: Sortable instructor scorecard with RCI, Calibrated Alignment Index, and CSV export.
3. **Experience vs. Rating**: Scatter plot with OLS/LOWESS trendlines, bootstrap CI metrics, and experience-band bars.
4. **Course Quality**: Interactive 2D heatmap (Category $\times$ Skill Level) and gender cross-tabulations.
5. **Instructor Impact**: Tercile comparison, EIR bar chart with parity baseline, and confounder-controlled regression.
6. **Expertise Insights**: Disciplinary rankings with sample sizes and faculty development callouts.
7. **Data & Methodology**: Data provenance, cryptographic hash status, KPI math, and governance disclaimers.

---

## 6. Project Structure

```
edupro/
├── data/
│   ├── raw/                      # Original Excel workbook (never modified)
│   └── processed/                # Cleaned Parquet and CSV artifacts + SHA-256 hash
├── src/edupro/
│   ├── __init__.py
│   ├── config.py                 # Paths, seeds, domain bounds (.env overrides)
│   ├── exceptions.py             # Custom domain exception hierarchy
│   ├── loader.py                 # Sheet loading and schema validation
│   ├── cleaning.py               # Pydantic models & referential audits
│   ├── integration.py            # Joins, plurality attribution & parquet pipeline
│   ├── metrics.py                # Standalone KPI functions with NaN guards
│   ├── analysis.py               # Bootstrap CIs, permutation tests, FDR, regressions
│   ├── viz.py                    # Color-blind accessible Plotly figure builders
│   └── reports_generator.py      # Script-driven PDF and Markdown report generator
├── app/
│   └── streamlit_app.py          # Production Streamlit entrypoint
├── notebooks/
│   └── 01_eda.ipynb              # Interactive exploratory notebook
├── reports/
│   ├── data_quality.md           # Structural data quality audit
│   ├── research_paper.md         # Full empirical research paper
│   ├── research_paper.pdf        # Formatted publication PDF
│   ├── executive_summary.md      # 2-page decision brief
│   ├── executive_summary.pdf     # Formatted executive PDF
│   └── figures/                  # Publication PNG plots
├── tests/
│   ├── test_loader.py            # Loader tests
│   ├── test_cleaning.py          # Pydantic boundary and duplicate tests
│   ├── test_integration.py       # Pipeline and tamper detection tests
│   ├── test_metrics.py           # Hand-computed KPI edge case tests
│   ├── test_analysis.py          # Statistical inference & power tests
│   ├── test_hypothesis_properties.py # Property-based invariant tests
│   ├── test_viz.py               # Visual figure generator tests
│   ├── test_dashboard_smoke.py   # Streamlit AppTest headless smoke tests
│   └── test_exceptions.py        # Exception hierarchy tests
├── docs/
│   ├── audit.md                  # Comprehensive Phase 0 audit report
│   ├── data_dictionary.md        # Full schema & attribution rules
│   ├── kpis.md                   # Formal KPI specifications
│   ├── methodology.md            # Statistical power & inference protocol
│   ├── assumptions.md            # Relational & modeling assumptions
│   ├── deployment.md             # Cloud Run, Render & Streamlit Cloud guide
│   └── CHANGELOG.md              # Version history
├── .github/workflows/ci.yml      # GitHub Actions CI workflow
├── .pre-commit-config.yaml       # Pre-commit hooks
├── Dockerfile                    # Multi-stage secure Dockerfile
├── docker-compose.yml            # Local container orchestration
├── Makefile                      # Standard CLI targets
├── requirements.txt              # Pinned core dependencies
├── requirements-dev.txt          # Pinned development dependencies
├── pyproject.toml                # Build system, Ruff, Mypy & Pytest settings
└── README.md
```

---

## 7. Governance, Limitations & Causal Caveats

1. **Correlation $\neq$ Causation**: High instructor ratings reflect historical platform evaluations and student perception. They do not demonstrate direct causality of learning outcomes.
2. **Sample Size ($N=60$)**: Results characterize the platform's active faculty roster. Bootstrap confidence intervals and permutation adjustments ensure statistical defense against small-sample artifacts.
3. **Data Minimization & Privacy**: All learner personally identifiable information (`Users` email and names) is excluded from analytical models and dashboards.

---

## 8. License & Contributions

Licensed under the [Apache 2.0 License](LICENSE). Contributions welcome via Pull Request following the established `ruff` and `mypy` standards.
