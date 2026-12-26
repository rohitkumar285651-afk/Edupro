# EduPro Platform Data Dictionary & Schema Documentation

This document defines the schema, data types, physical constraints, empirical distributions, and attribution rules for all tables in the EduPro evaluation system.

---

## 1. Raw Data Tables

The raw workbook `data/raw/EduPro Online Platform.xlsx` contains 4 sheets:

### A. Teachers (`Teachers`)
Represents instructor demographic profiles, domain specialization, experience, and platform evaluation ratings.
- **Record Count**: 60 instructors
- **Primary Key**: `TeacherID` (100% unique, format `TC#####`, range `TC00001` - `TC00060`)

| Column Name | Data Type | Null Count | Valid Range / Categories | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TeacherID` | `VARCHAR(10)` | 0 | `TC00001` to `TC00060` | Unique alphanumeric instructor identifier (Primary Key). |
| `TeacherName` | `VARCHAR(100)` | 0 | Text | Full name of the instructor. |
| `Age` | `INTEGER` | 0 | 27 to 50 (Mean: 38.45, Std: 7.70) | Instructor biological age in years. Plausible professional age. |
| `Gender` | `VARCHAR(10)` | 0 | `Male` (33, 55%), `Female` (27, 45%) | Instructor gender. |
| `Expertise` | `VARCHAR(50)` | 0 | 12 distinct domains | Instructor primary discipline specialization (e.g. Digital Marketing, Cybersecurity, Finance, AI). |
| `YearsOfExperience` | `INTEGER` | 0 | 1 to 24 (Mean: 6.28, Std: 4.72) | Self-reported or verified professional teaching/industry experience. No negative values. |
| `TeacherRating` | `FLOAT` | 0 | 1.05 to 4.97 (Mean: 3.13, Std: 0.95) | Overall instructor performance score on a continuous 1.0 to 5.0 scale. |

### B. Courses (`Courses`)
Represents the educational offerings published on the EduPro platform.
- **Record Count**: 60 courses
- **Primary Key**: `CourseID` (100% unique, format `CR#####`, range `CR00001` - `CR00060`)

| Column Name | Data Type | Null Count | Valid Range / Categories | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CourseID` | `VARCHAR(10)` | 0 | `CR00001` to `CR00060` | Unique alphanumeric course identifier (Primary Key). |
| `CourseName` | `VARCHAR(100)` | 0 | Text | Official course title. |
| `CourseCategory` | `VARCHAR(50)` | 0 | 12 categories (5 courses each) | Academic or vocational domain (balanced 5 courses per category). |
| `CourseType` | `VARCHAR(20)` | 0 | `Free` (38, 63.3%), `Paid` (22, 36.7%) | Pricing model of the course. |
| `CourseLevel` | `VARCHAR(20)` | 0 | `Beginner` (21), `Advanced` (21), `Intermediate` (18) | Intended learner skill tier. |
| `CoursePrice` | `FLOAT` | 0 | $0.00 to $490.90 (Mean: $92.99, Std: $153.60) | Listed retail price in USD. $0.00 for free courses. |
| `CourseDuration`| `FLOAT` | 0 | 1.20 to 49.73 hrs (Mean: 27.63, Std: 16.09) | Total instructional curriculum length in hours. |
| `CourseRating` | `FLOAT` | 0 | 1.13 to 4.94 (Mean: 3.10, Std: 1.17) | Aggregated learner course evaluation score on a 1.0 to 5.0 scale. |

### C. Transactions (`Transactions`)
Represents learner enrollment events and financial transactions.
- **Record Count**: 10,000 transactions
- **Primary Key**: `TransactionID` (100% unique, format `TT#####`, range `TT00001` - `TT10000`)
- **Foreign Keys**: `UserID` (maps to `Users`), `CourseID` (maps to `Courses`), `TeacherID` (maps to `Teachers`).

| Column Name | Data Type | Null Count | Valid Range / Categories | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TransactionID` | `VARCHAR(10)` | 0 | `TT00001` to `TT10000` | Unique enrollment event ID (Primary Key). |
| `UserID` | `VARCHAR(10)` | 0 | `U00001` to `U03000` | Enrolling student ID (100% match with `Users`). |
| `CourseID` | `VARCHAR(10)` | 0 | `CR00001` to `CR00060` | Enrolled course ID (100% match with `Courses`, 0 orphans). |
| `TransactionDate`| `DATETIME` | 0 | 2025-01-01 to 2025-12-30 | Timestamp of enrollment. |
| `Amount` | `FLOAT` | 0 | $0.00 to $490.90 (Mean: $91.13, Sum: $911,323.47) | Paid amount. 6,403 transactions are $0.0 (free enrollments), 3,597 are paid. |
| `PaymentMethod` | `VARCHAR(50)` | 0 | `PayPal` (3,389), `Credit Card` (3,333), `Bank Transfer` (3,278) | Method of payment. |
| `TeacherID` | `VARCHAR(10)` | 0 | `TC00001` to `TC00060` | Assigned instructor delivering the course section (0 orphans). |

### D. Users (`Users`)
Represents the registered student population on EduPro.
- **Record Count**: 3,000 learners
- **Fields**: `UserID`, `UserName`, `Age` (15-35), `Gender`, `Email`. (Note: Not required for core instructor/course evaluation).

---

## 2. Structural Findings & Attribution Rules

### Multi-Teacher Course Delivery Model
A vital finding from the referential audit is that **courses do not map to a single teacher in `Transactions`**.
- In `Courses`, there is no static `TeacherID` column.
- In `Transactions`, both `CourseID` and `TeacherID` are recorded on every transaction.
- Every single course ($N=60$) is taught by multiple instructors across transactions (ranging from 7 to 30 instructors per course).
- Similarly, each instructor teaches across multiple courses (mean 14.8 courses, min 7, max 55 courses).

### Deterministic Attribution Rule:
1. **Enrollment Definition**: Enrollment is strictly defined as the count of transactions:
   $$\text{Enrollments} = N_{\text{transactions}}$$
2. **Teacher-Level Table (`teacher_level`)**:
   - Aggregated at the instructor grain (`TeacherID`).
   - `#courses`: count of distinct `CourseID`s taught by this teacher in `Transactions`.
   - `#enrollments`: total transactions associated with this `TeacherID`.
   - `mean_course_rating`: unweighted average of the `CourseRating`s of courses taught by this teacher.
   - `std_course_rating`: sample standard deviation of `CourseRating`s across the courses taught by this teacher (set to `NaN` if `#courses` == 1).
3. **Course-Level Table (`course_level`)**:
   - Aggregated at the course grain (`CourseID`).
   - `#enrollments`: total transactions associated with this `CourseID`.
   - `PrimaryTeacherID` & `PrimaryTeacherName`: the instructor with the plurality (highest count) of enrollments for this course. In case of ties, the instructor with the lowest `TeacherID` lexicographically is selected.
   - `num_instructors`: count of distinct instructors who delivered sections of this course.
   - `all_teachers`: comma-separated string of all instructor names delivering this course.
