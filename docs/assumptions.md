# EduPro Operational & Analytical Assumptions

This document records all explicit architectural, operational, and data assumptions governing the EduPro project.

---

## 1. Relational & Schema Assumptions

1. **Course-to-Teacher Delivery Attribution**:
   - In `Transactions`, each transaction pairs a course with an instructor delivering that section.
   - Every course has multiple instructors across transactions (7 to 30 instructors).
   - **Attribution Rule**: For `course_level`, the "Primary Instructor" is defined as the teacher with the plurality (highest count) of enrollments for that course. Ties are broken deterministically by lowest `TeacherID`.
2. **Definition of Enrollment**:
   - $\text{Enrollment}$ is strictly defined as the transaction event count:
     $$\text{Enrollment} = \text{Count of Transactions}$$
   - Includes both paid transactions ($\text{Amount} > 0$) and free course enrollments ($\text{Amount} = 0$).
3. **Rating Scale Boundaries**:
   - Continuous 5-point scale detected in raw data: $[1.0, 5.0]$.
   - Observed range: TeacherRating $[1.05, 4.97]$, CourseRating $[1.13, 4.94]$.
4. **Single-Course Instructors**:
   - If an instructor teaches $\le 1$ course offering, sample standard deviation is undefined.
   - RCI returns `np.nan` and is excluded from macro averages; it is never silently replaced with 0.

---

## 2. Statistical & Modeling Assumptions

1. **Monotonicity over Linearity**:
   - Because years of experience and ratings may level off at high tenures, Spearman rank correlation $\rho$ is preferred over Pearson's linear $r$ as the primary effect estimate.
2. **Log-Normality of Enrollments**:
   - Given severe skewness (5.16), log-transformation $\log(1 + E)$ is assumed to satisfy OLS regression normality of residuals.
3. **Faculty Tercile Cutoffs**:
   - Performance tiers (Low, Mid, High) are constructed using data-driven terciles (33.3% and 66.7% empirical quantiles of `TeacherRating`), ensuring balanced sub-cohort sizes for comparative ANOVA and Kruskal-Wallis testing.
