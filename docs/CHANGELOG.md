# Changelog

All notable changes to the EduPro evaluation system are documented in this file.

## [1.0.0] - 2026-10-09

### Added
- **Phase 0 Baseline Audit**: Complete vulnerability and gap audit documented in `docs/audit.md`.
- **Phase 1 Statistical Validity**:
  - Rating Consistency Index (RCI) with explicit `NaN` handling for single-course instructors.
  - Calibrated Alignment Index (CAI) for direct teacher-course concordance.
  - Bootstrap 95% confidence intervals ($B=2,000$) and non-parametric permutation hypothesis tests ($P=10,000$).
  - Formal polynomial regression testing for experience diminishing returns (AIC/BIC comparison).
  - Multiple testing adjustments (Benjamini-Hochberg FDR, Holm-Bonferroni).
  - Log-transformed confounder-controlled enrollment impact regression.
- **Phase 2 Data Pipeline Hardening**:
  - SHA-256 cryptographic raw input validation with tamper detection.
  - Pydantic schema validation for `Teachers`, `Courses`, and `Transactions`.
  - Deterministic Plurality Attribution Rule for multi-teacher course offerings.
  - Automated Parquet and CSV export pipeline via `python -m edupro.integration`.
- **Phase 3 Code Quality**:
  - 100% type annotations across public functions, verified with strict Mypy (0 errors).
  - Zero-error Ruff linting and formatting.
  - Pre-commit hooks configuration in `.pre-commit-config.yaml`.
  - Custom exception hierarchy in `src/edupro/exceptions.py`.
- **Phase 4 Comprehensive Test Suite**:
  - Hand-computed KPI unit test fixtures in `tests/test_metrics.py`.
  - Property-based invariant tests using Hypothesis in `tests/test_hypothesis_properties.py`.
  - End-to-end integration and artifact tests in `tests/test_integration.py`.
  - Streamlit headless UI smoke tests using `AppTest` in `tests/test_dashboard_smoke.py`.
  - Test coverage exceeded 90% (enforced in CI).
- **Phase 5 Production Streamlit Dashboard**:
  - 7 modular dashboard tabs with responsive sidebar filtering.
  - Caching via `@st.cache_data`.
  - Accessible Plotly figure generator library in `src/edupro/viz.py`.
  - Empty filter graceful handling guards.
- **Phase 6 Packaging & CI/CD**:
  - GitHub Actions workflow in `.github/workflows/ci.yml`.
  - Multi-stage Dockerfile with non-root security and healthcheck.
  - Portable Makefile with targets (`install`, `data`, `test`, `lint`, `typecheck`, `run`, `report`).
  - Pinned `requirements.txt` and `requirements-dev.txt`.
- **Phase 7 Reports & Documentation**:
  - Script-driven dynamic research paper and executive summary in Markdown and PDF.
  - Full documentation in `docs/data_dictionary.md`, `docs/kpis.md`, `docs/methodology.md`, `docs/assumptions.md`, and `docs/deployment.md`.
- **Phase 8 Security & Privacy**:
  - Redaction of learner PII (`Users` email/username) from processed outputs and dashboard.
  - Secure `.gitignore` and dependency vulnerability scanning.
