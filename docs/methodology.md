# EduPro Statistical Methodology & Evaluation Protocol

This document details the statistical protocols, uncertainty quantification methods, and inferential tests utilized in the EduPro evaluation platform.

---

## 1. Study Population & Unit of Analysis

The analysis investigates an active operational dataset containing:
- **Instructors ($N=60$)**: Full faculty cohort evaluated across 12 disciplines.
- **Courses ($N=60$)**: Curriculum offerings spanning Beginner, Intermediate, and Advanced skill tiers.
- **Transactions ($N=10,000$)**: Student purchase and enrollment events over a 12-month calendar year (gross volume: $911,323.47).

### Units of Analysis:
- **Faculty Grain (`teacher_level`)**: Teacher performance, experience, discipline specialization, and aggregated multi-course ratings.
- **Curriculum Grain (`course_level`)**: Course rating, category, level, enrollments, and plurality-attributed primary instructor.
- **Event Grain (`integrated_transactions`)**: Transaction-level data joining learner, course, and faculty attributes.

---

## 2. Statistical Power & Sample Size Protocol

With a moderate faculty cohort of $N=60$, asymptotic normality assumptions may be violated. To prevent false discovery and model overfitting:
1. **Bootstrap Resampling**: Every correlation coefficient reports a **95% bootstrap confidence interval** generated via $B=2,000$ resamples with replacement.
2. **Permutation Hypothesis Testing**: For key correlations, non-parametric permutation tests ($P=10,000$ permutations) are conducted to calculate exact empirical $p$-values.
3. **Parametric & Non-Parametric Pairing**: Pearson linear correlations are evaluated alongside Spearman rank correlations to assess robustness against outliers and monotonic non-linearities.

---

## 3. Multiple Testing & False Discovery Rate (FDR)

When evaluating differences across the 12 subject disciplines and 3 course levels, multiple simultaneous hypothesis tests are conducted. To protect against Family-Wise Error Rate (FWER) and False Discovery:
- **Benjamini-Hochberg (BH) Procedure**: Controls False Discovery Rate at $\alpha = 0.05$.
- **Holm-Bonferroni Correction**: Applied to pairwise post-hoc tests to control FWER conservatively.

---

## 4. Diminishing Returns Evaluation

To test whether teaching experience yields diminishing returns:
- We contrast a **Linear Model**: $\text{Rating} = \beta_0 + \beta_1 \cdot \text{Experience}$
- Against a **Quadratic Model**: $\text{Rating} = \beta_0 + \beta_1 \cdot \text{Experience} + \beta_2 \cdot \text{Experience}^2$
- Models are formally compared via **Akaike Information Criterion (AIC)**, **Bayesian Information Criterion (BIC)**, and the statistical significance of $\beta_2$.
- Diminishing returns is formally confirmed only if $\beta_2 < 0$, $p(\beta_2) < 0.05$, and $\Delta \text{AIC} > 2.0$.

---

## 5. Enrollment Demand & Confounder Adjustment

Raw enrollments exhibit severe right-skewness (skewness $= 5.16$). To prevent heavy-tailed courses from biasing conclusions:
- Enrollments are transformed using natural logarithm: $\log(1 + E)$.
- We specify an Ordinary Least Squares (OLS) multiple regression model:
  $$\log(1 + \text{Enrollments}_i) = \alpha + \beta_1 \cdot \text{TeacherRating}_i + \beta_2 \cdot \text{Experience}_i + \epsilon_i$$
- This tests whether instructor ratings remain predictive of student demand after controlling for catalog maturity and tenure.

---

## 6. Governance & Causal Inference Caveats

> **Correlation vs. Causation Warning**:
> Evaluative ratings represent learner satisfaction and perceived teaching effectiveness. They do **not** establish direct causal effects on learner competency or mastery.
> Platform stakeholders must avoid treating these statistical associations as deterministic benchmarks without corroborating qualitative and longitudinal evaluations.
