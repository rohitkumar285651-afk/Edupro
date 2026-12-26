# EduPro Key Performance Indicators (KPI) Specification

This document provides formal mathematical definitions, rationale, limitations, and edge-case behaviors for all five primary KPIs implemented in `src/edupro/metrics.py`.

---

## 1. Average Teacher Rating ($\bar{R}_{\text{teacher}}$)

### Formula
$$\bar{R}_{\text{teacher}} = \frac{1}{N} \sum_{i=1}^{N} R_{\text{teacher}, i}$$

### Rationale
Provides the baseline platform-wide indicator of aggregate educator performance as perceived by students and platform evaluations.

### Boundaries & Invariants
- Defined on continuous domain $[1.0, 5.0]$.
- Returns `NaN` if dataset is empty or all ratings are missing.

---

## 2. Average Course Rating ($\bar{R}_{\text{course}}$)

### Formula
$$\bar{R}_{\text{course}} = \frac{1}{M} \sum_{j=1}^{M} R_{\text{course}, j}$$

### Rationale
Quantifies curricular satisfaction and course quality independent of instructor delivery.

### Boundaries & Invariants
- Defined on continuous domain $[1.0, 5.0]$.
- Returns `NaN` if dataset is empty.

---

## 3. Rating Consistency Index (RCI)

### Mathematical Definition
For an instructor $i$ who teaches $K_i$ course offerings:
$$\text{RCI}_i = \max\left(0.0, \min\left(1.0, 1.0 - \frac{\sigma_{i}}{\mu_{i}}\right)\right)$$
where $\mu_i$ is the sample mean of their course ratings and $\sigma_i$ is the sample standard deviation ($ddof=1$).

### Single-Course & Edge-Case Policy (Statistical Integrity)
1. **$K_i \le 1$ Course Offerings**:
   - Sample standard deviation $\sigma_i$ is mathematically undefined for $K_i < 2$.
   - **Strict Policy**: RCI returns `np.nan`. It is **never silently imputed with 0.0 or 1.0**.
   - In platform aggregations, single-course instructors are explicitly flagged and excluded from the RCI macro-average.
2. **Identical Course Ratings ($\sigma_i = 0.0$)**:
   - When an instructor achieves identical ratings across all their courses, variation is zero, yielding $\text{RCI}_i = 1.0$ (perfect consistency).
3. **Alternative Alignment Metric: Calibrated Alignment Index (CAI)**:
   - For single-course comparisons or direct educator-course concordance, EduPro also provides:
     $$\text{CAI} = 1.0 - \frac{|R_{\text{teacher}} - R_{\text{course}}|}{\text{Scale Range}}$$
     where $\text{Scale Range} = 5.0 - 1.0 = 4.0$.

---

## 4. Experience Impact Score (EIS)

### Mathematical Definition
$$\text{EIS} = \rho_{\text{Spearman}}(\text{YearsOfExperience}, \text{TeacherRating})$$
Accompanied by:
- $p$-value from non-parametric rank test.
- 95% bootstrap confidence interval $[CI_{\text{lower}}, CI_{\text{upper}}]$ ($B=2,000$ resamples).
- Non-parametric permutation $p$-value ($P=10,000$ permutations).

### Rationale
Pearson's linear correlation assumes bivariate normality and linearity. Experience often exhibits non-linear diminishing returns or monotonic plateaus; hence Spearman's rank correlation $\rho$ is the primary statistic.

---

## 5. Enrollment Influence Ratio (EIR)

### Mathematical Definition
For an instructor cohort or performance tier $T$:
$$\text{EIR}_T = \frac{\text{Enrollment Share}}{\text{Instructor Share}} = \frac{\sum_{i \in T} E_i / E_{\text{total}}}{N_T / N_{\text{total}}}$$
where $E_i$ represents transactions (enrollments) attributed to instructor $i$.

### Interpretation
- $\text{EIR} = 1.0$: Baseline parity (tier captures exactly its demographic share of student enrollments).
- $\text{EIR} > 1.0$: Disproportionate attraction (e.g. $\text{EIR} = 1.30$ indicates that the tier commands 30% higher enrollment volume relative to faculty size).
- $\text{EIR} < 1.0$: Under-indexing enrollment.

### Limitations & Skew Controls
Enrollment distributions are heavily right-skewed (observed empirical skew $= 5.16$). Therefore, raw enrollment sums can be dominated by high-volume outlier courses. In inferential models, log-transformed enrollments $\log(1 + E_i)$ are utilized alongside EIR to ensure robust policy decisions.
