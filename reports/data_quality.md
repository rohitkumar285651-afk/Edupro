# EduPro Data Quality & Integrity Audit Report

**Date of Audit**: October 2026  
**Auditor**: Senior ML / Data Engineer  
**Dataset**: `data/raw/EduPro Online Platform.xlsx`  
**Target Audience**: Leadership & Government Evaluation Stakeholders  

---

## 1. Executive Summary

A comprehensive quality and structural audit was conducted on the raw workbook `EduPro Online Platform.xlsx`. The workbook comprises four primary sheets: `Users`, `Teachers`, `Courses`, and `Transactions`. The audit evaluated completeness, schema conformance, uniqueness, referential integrity, range validity, and relational mapping.

### Key Audit Findings:
- **Zero Missing Data**: Across all 10,000 transactions, 60 teachers, 60 courses, and 3,000 users, there are **0 missing or null values** in any column.
- **Zero Duplicate Records**: No redundant primary keys or duplicated records exist in any table.
- **Strict Referential Integrity**: 100% of foreign keys in `Transactions` resolve successfully against parent entity tables:
  - Orphan `CourseID`s: **0**
  - Orphan `TeacherID`s: **0**
  - Orphan `UserID`s: **0**
- **Valid Domain Bounds**:
  - `TeacherRating` is strictly bounded between **1.05** and **4.97** (continuous 5-point scale).
  - `CourseRating` is strictly bounded between **1.13** and **4.94** (continuous 5-point scale).
  - `YearsOfExperience` ranges from **1** to **24** years (0 negative values).
  - `Age` ranges from **27** to **50** years for instructors and **15** to **35** for users.
  - `Amount` ranges from **$0.00** to **$490.90** (6,403 free course enrollments, 3,597 paid enrollments).
- **Relational Finding on Course Delivery**: In the transactional data, courses are delivered in a multi-instructor team model. Every course is taught by multiple teachers across transaction cohorts (ranging from 7 to 30 instructors per course). A deterministic **Plurality Attribution Rule** was defined and implemented.

---

## 2. Table-by-Table Data Audit

### A. Teachers Sheet
- **Dimensions**: 60 rows $\times$ 7 columns
- **Primary Key Integrity**: `TeacherID` is 100% unique (values: `TC00001` through `TC00060`).
- **Missing Values**: 0
- **Duplicate Rows**: 0
- **Distributional Summary**:
  - `Age`: Min = 27, Mean = 38.45, Median = 36.50, Max = 50, Std = 7.70
  - `YearsOfExperience`: Min = 1, Mean = 6.28, Median = 6.00, Max = 24, Std = 4.72
  - `TeacherRating`: Min = 1.05, Mean = 3.125, Median = 3.275, Max = 4.97, Std = 0.950
- **Categorical Breakdown**:
  - `Gender`: Male = 33 (55.0%), Female = 27 (45.0%)
  - `Expertise`: 12 disciplines. Most frequent: Digital Marketing ($N=11$), Cybersecurity ($N=9$), Finance ($N=6$), Artificial Intelligence ($N=6$).

### B. Courses Sheet
- **Dimensions**: 60 rows $\times$ 8 columns
- **Primary Key Integrity**: `CourseID` is 100% unique (values: `CR00001` through `CR00060`).
- **Missing Values**: 0
- **Duplicate Rows**: 0
- **Distributional Summary**:
  - `CoursePrice`: Min = $0.00, Mean = $92.99, Median = $0.00, Max = $490.90, Std = $153.60
  - `CourseDuration`: Min = 1.20 hrs, Mean = 27.63 hrs, Median = 28.51 hrs, Max = 49.73 hrs, Std = 16.09 hrs
  - `CourseRating`: Min = 1.13, Mean = 3.098, Median = 3.065, Max = 4.94, Std = 1.171
- **Categorical Breakdown**:
  - `CourseCategory`: Exactly 12 categories with 5 courses each (balanced design).
  - `CourseLevel`: Beginner ($N=21$, 35.0%), Advanced ($N=21$, 35.0%), Intermediate ($N=18$, 30.0%).
  - `CourseType`: Free ($N=38$, 63.3%), Paid ($N=22$, 36.7%).

### C. Transactions Sheet
- **Dimensions**: 10,000 rows $\times$ 7 columns
- **Primary Key Integrity**: `TransactionID` is 100% unique (`TT00001` to `TT10000`).
- **Referential Integrity**:
  - `CourseID` parent existence: 10,000 / 10,000 valid (0 orphans).
  - `TeacherID` parent existence: 10,000 / 10,000 valid (0 orphans).
  - `UserID` parent existence: 10,000 / 10,000 valid (0 orphans).
- **Financial Validation**:
  - Total Platform Revenue: $911,323.47
  - Zero-dollar transactions correspond directly with `CourseType == 'Free'`.
- **Temporal Span**:
  - 2025-01-01 to 2025-12-30 (full 12-month operational cycle).

---

## 3. Course-to-Teacher Relationship Analysis & Attribution Rule

In tabular educational schemas, one might assume a static 1:1 foreign key between a course and an instructor. However, inspecting the real transaction data reveals:
1. `Courses` does not contain a `TeacherID` column.
2. In `Transactions`, transactions for any given course are distributed across multiple instructors.
3. Every course has between 7 and 30 active instructors delivering sections.
4. Each course possesses a dominant instructor delivering between 26.8% and 63.3% (average 37.5%) of total course enrollments.

### Architectural Decision:
- **Teacher Aggregation Grain**: In `teacher_level`, each teacher's aggregate course rating is computed as the mean of ratings across all courses they actively teach in transactions.
- **Course Aggregation Grain**: In `course_level`, each course is attributed to a **Primary Instructor** (the instructor with the plurality of enrollments in `Transactions`), while `num_instructors` and `all_teachers` preserve full transparency.
- This attribution is deterministic, reproducible, and preserves the multi-instructor dynamic of modern cohort-based online platforms.

---

## 4. Cleaning Decisions & Remediation Log

| Entity / Field | Observed State | Cleaning Action Taken | Rationale & Impact |
| :--- | :--- | :--- | :--- |
| String Fields | Minor leading/trailing spaces in text entries | Stripped whitespaces across all tables | Guarantees exact string joins and clean categorical displays |
| Numeric Types | Standard floating point / integer representations | Explicit type enforcement (`int`, `float`) | Prevents precision or type mismatch issues during aggregations |
| Missing Values | 0 missing across all tables | No imputation required | Preserves empirical purity without introducing synthetic artifacts |
| Outliers | Ratings all between 1.0 and 5.0 | No row dropped | All records represent valid ratings and bounded demographic attributes |

**Final Quality Verdict**: **PASSED**. The dataset is structurally sound, clean, and ready for production data integration.
