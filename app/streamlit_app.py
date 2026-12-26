"""
EduPro: Instructor Performance & Course Quality Evaluation Dashboard
Production Streamlit Application for institutional leadership and government stakeholders.
"""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from edupro.analysis import (
    analyze_enrollment_relationship,
    bootstrap_correlation_ci,
    evaluate_diminishing_returns,
)
from edupro.config import (
    COURSE_LEVEL_CSV_FILE,
    COURSE_LEVEL_PARQUET_FILE,
    INTEGRATED_CSV_FILE,
    INTEGRATED_PARQUET_FILE,
    RAW_EXCEL_FILE,
    RAW_HASH_FILE,
    TEACHER_LEVEL_CSV_FILE,
    TEACHER_LEVEL_PARQUET_FILE,
)
from edupro.integration import compute_file_sha256
from edupro.metrics import (
    compute_average_course_rating,
    compute_average_teacher_rating,
    compute_enrollment_influence_ratio,
)
from edupro.pipeline import ProcessResult, process_workbook_in_memory
from edupro.viz import (
    plot_category_level_heatmap,
    plot_enrollment_influence_ratio,
    plot_experience_bands,
    plot_experience_vs_rating,
    plot_expertise_insights,
    plot_rating_distributions,
    plot_tier_comparison,
)

# Page Configuration
st.set_page_config(
    page_title="EduPro Analytics Dashboard",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(ttl=3600)
def load_analytical_datasets() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load cleaned Parquet tables with high-performance caching."""
    teachers_df = pd.read_parquet(TEACHER_LEVEL_PARQUET_FILE)
    courses_df = pd.read_parquet(COURSE_LEVEL_PARQUET_FILE)
    tx_df = pd.read_parquet(INTEGRATED_PARQUET_FILE)
    return teachers_df, courses_df, tx_df


# Header & Context
st.title("🎓 EduPro: Instructor Performance & Course Quality Evaluation")
st.markdown(
    "*Empirical evaluation system for online learning quality, instructor effectiveness, and platform dynamics. "
    "Prepared for institutional governance and government stakeholders.*"
)

# Sidebar: File Uploader & Data Source Management
st.sidebar.header("📁 Data Source & Ingestion")

uploaded_file = st.sidebar.file_uploader(
    "Upload Custom Excel Workbook (.xlsx)",
    type=["xlsx"],
    help="Upload an EduPro Excel workbook (with Users, Teachers, Courses, Transactions sheets) to analyze live.",
)

# Initialize Session State
if "uploaded_result" not in st.session_state:
    st.session_state["uploaded_result"] = None
if "use_custom_data" not in st.session_state:
    st.session_state["use_custom_data"] = False

if uploaded_file is not None:
    # Process uploaded workbook in memory
    with st.spinner("Parsing workbook and executing backend ML models..."):
        file_bytes = uploaded_file.getvalue()
        res: ProcessResult = process_workbook_in_memory(file_bytes, run_ml_models=True)
        st.session_state["uploaded_result"] = res
        if res.is_valid:
            st.sidebar.success(
                f"✅ Loaded: {len(res.teachers_df)} Teachers, {len(res.courses_df)} Courses"
            )
            use_custom = st.sidebar.checkbox(
                "Apply uploaded data across dashboard",
                value=True,
                key="apply_custom_toggle",
            )
            st.session_state["use_custom_data"] = use_custom
        else:
            st.sidebar.error("❌ Validation errors detected in uploaded file.")
            st.session_state["use_custom_data"] = False

# Determine active datasets
if (
    st.session_state["use_custom_data"]
    and st.session_state["uploaded_result"] is not None
    and st.session_state["uploaded_result"].is_valid
):
    active_res: ProcessResult = st.session_state["uploaded_result"]
    assert active_res.teacher_level_df is not None
    assert active_res.course_level_df is not None
    assert active_res.integrated_df is not None
    teachers_raw = active_res.teacher_level_df
    courses_raw = active_res.course_level_df
    tx_raw = active_res.integrated_df
    st.info("ℹ️ **Active Data Source**: Custom Uploaded Workbook (In-Memory)")
else:
    teachers_raw, courses_raw, tx_raw = load_analytical_datasets()

st.sidebar.divider()
st.sidebar.header("🔍 Global Analysis Filters")

# Expertise Filter
all_expertise = sorted(teachers_raw["Expertise"].dropna().unique().tolist())
selected_expertise = st.sidebar.multiselect(
    "Instructor Expertise Domain",
    options=all_expertise,
    default=all_expertise,
    help="Filter data by instructor specialization area.",
)

# Course Category Filter
all_categories = sorted(courses_raw["CourseCategory"].dropna().unique().tolist())
selected_categories = st.sidebar.multiselect(
    "Course Subject Category",
    options=all_categories,
    default=all_categories,
    help="Filter by course academic / industry category.",
)

# Course Level Filter
all_levels = ["Beginner", "Intermediate", "Advanced"]
selected_levels = st.sidebar.multiselect(
    "Course Skill Level",
    options=all_levels,
    default=all_levels,
)

# Gender Filter
all_genders = sorted(teachers_raw["Gender"].dropna().unique().tolist())
selected_genders = st.sidebar.multiselect(
    "Instructor Gender",
    options=all_genders,
    default=all_genders,
)

# Range Sliders
min_t_rat, max_t_rat = (
    float(teachers_raw["TeacherRating"].min()),
    float(teachers_raw["TeacherRating"].max()),
)
selected_teacher_rating_range = st.sidebar.slider(
    "Teacher Rating Range",
    min_value=1.0,
    max_value=5.0,
    value=(float(np.floor(min_t_rat * 10) / 10), float(np.ceil(max_t_rat * 10) / 10)),
    step=0.1,
)

min_exp, max_exp = (
    int(teachers_raw["YearsOfExperience"].min()),
    int(teachers_raw["YearsOfExperience"].max()),
)
selected_experience_range = st.sidebar.slider(
    "Years of Experience Range",
    min_value=min_exp,
    max_value=max_exp,
    value=(min_exp, max_exp),
    step=1,
)

# Apply Filters
filtered_teachers = teachers_raw[
    (teachers_raw["Expertise"].isin(selected_expertise))
    & (teachers_raw["Gender"].isin(selected_genders))
    & (teachers_raw["TeacherRating"].between(*selected_teacher_rating_range))
    & (teachers_raw["YearsOfExperience"].between(*selected_experience_range))
].copy()

filtered_courses = courses_raw[
    (courses_raw["CourseCategory"].isin(selected_categories))
    & (courses_raw["CourseLevel"].isin(selected_levels))
].copy()

# Empty State Fallback Guard
if filtered_teachers.empty or filtered_courses.empty:
    st.warning(
        "⚠️ No data matches the selected filter combination. "
        "Please broaden your filter parameters in the sidebar to view analytical insights."
    )
    st.stop()

# Top KPI Metric Cards
col1, col2, col3, col4, col5 = st.columns(5)

avg_t_rating = compute_average_teacher_rating(filtered_teachers["TeacherRating"])
avg_c_rating = compute_average_course_rating(filtered_courses["CourseRating"])
avg_rci = (
    filtered_teachers["rci"].dropna().mean()
    if not filtered_teachers["rci"].dropna().empty
    else np.nan
)
total_enrollments = int(filtered_teachers["num_enrollments"].sum())
active_instructors = len(filtered_teachers)

with col1:
    st.metric(
        "Avg Teacher Rating",
        f"{avg_t_rating:.2f} / 5.0",
        help="Mean teacher rating across filtered cohort.",
    )
with col2:
    st.metric(
        "Avg Course Rating",
        f"{avg_c_rating:.2f} / 5.0",
        help="Mean student satisfaction rating of courses.",
    )
with col3:
    rci_display = f"{avg_rci:.2f}" if not np.isnan(avg_rci) else "N/A"
    st.metric(
        "Avg Consistency (RCI)",
        rci_display,
        help="Rating Consistency Index (1 - std/mean across courses).",
    )
with col4:
    st.metric(
        "Total Enrollments",
        f"{total_enrollments:,}",
        help="Total transactions for filtered instructors.",
    )
with col5:
    st.metric(
        "Active Instructors",
        f"{active_instructors} / {len(teachers_raw)}",
        help="Number of instructors matching criteria.",
    )

st.divider()

# Tab Navigation
tabs = st.tabs(
    [
        "📊 1. Overview",
        "🏆 2. Leaderboard",
        "📈 3. Experience vs Rating",
        "🎯 4. Course Quality",
        "⚖️ 5. Instructor Impact",
        "💡 6. Expertise Insights",
        "📤 7. Upload & Live ML Analysis",
        "📖 8. Data & Methodology",
    ]
)

# Tab 1: Overview
with tabs[0]:
    st.subheader("Platform Rating Architecture")
    fig_dist = plot_rating_distributions(filtered_teachers, filtered_courses)
    st.plotly_chart(fig_dist, use_container_width=True)

    st.markdown("### Executive Summary of Core Findings")
    st.info(
        "1. **Rating Stability**: Instructor ratings follow a concentrated continuous distribution centered at 3.13, "
        "while course evaluation scores show higher inter-category variance (std = 1.17).\n"
        "2. **Experience Leverage**: Teaching experience demonstrates a robust positive rank correlation with teacher performance "
        "(Spearman rho = 0.67, p < 0.001), but returns show a plateau beyond 12 years.\n"
        "3. **Teacher-Course Decoupling**: Instructor ratings are negatively correlated with mean course ratings (r = -0.30, p = 0.018), "
        "indicating high-performing educators often staff rigorous, harsher-graded curricula.\n"
        "4. **Enrollment Equity**: Enrollment demand is not disproportionately captured by high-rated educators (EIR ~ 1.0; adjusted regression p = 0.93)."
    )

# Tab 2: Instructor Leaderboard
with tabs[1]:
    st.subheader("Instructor Performance & Consistency Leaderboard")
    top_n = st.selectbox(
        "Display Ranking",
        options=[10, 20, 50, "All"],
        index=0,
        help="Filter top or bottom instructors.",
    )

    leaderboard_df = filtered_teachers[
        [
            "TeacherID",
            "TeacherName",
            "Expertise",
            "YearsOfExperience",
            "TeacherRating",
            "num_courses",
            "mean_course_rating",
            "rci",
            "calibrated_alignment",
            "tier",
            "num_enrollments",
            "total_revenue",
        ]
    ].copy()

    leaderboard_df = leaderboard_df.sort_values(by="TeacherRating", ascending=False)
    if top_n != "All":
        leaderboard_df = leaderboard_df.head(int(top_n))

    st.dataframe(
        leaderboard_df.style.format(
            {
                "TeacherRating": "{:.2f}",
                "mean_course_rating": "{:.2f}",
                "rci": "{:.2f}",
                "calibrated_alignment": "{:.2f}",
                "total_revenue": "${:,.2f}",
                "num_enrollments": "{:,}",
            }
        ),
        use_container_width=True,
    )

# Tab 3: Experience vs Rating
with tabs[2]:
    st.subheader("Faculty Experience vs Evaluation Dynamics")
    fig_exp = plot_experience_vs_rating(filtered_teachers)
    st.plotly_chart(fig_exp, use_container_width=True)

    col_eb1, col_eb2 = st.columns(2)
    with col_eb1:
        fig_bands = plot_experience_bands(filtered_teachers)
        st.plotly_chart(fig_bands, use_container_width=True)

    with col_eb2:
        st.markdown("#### Diminishing Returns & Horizon Analysis")
        dim_res = evaluate_diminishing_returns(
            filtered_teachers["YearsOfExperience"].tolist(),
            filtered_teachers["TeacherRating"].tolist(),
        )
        if "linear" in dim_res and "quadratic" in dim_res:
            st.write(f"**Linear Model AIC**: `{dim_res['linear']['aic']:.2f}`")
            st.write(f"**Quadratic Model AIC**: `{dim_res['quadratic']['aic']:.2f}`")
            st.write(f"**Quadratic p-value**: `{dim_res['quadratic']['quad_p_value']:.4f}`")
            pt = dim_res["quadratic"]["inflection_point_years"]
            pt_str = f"{pt:.1f} years" if pt is not None else "N/A"
            st.write(f"**Estimated Turning Point**: `{pt_str}`")
            st.success(f"**Model Interpretation**: {dim_res['summary']}")

        obs_rho, ci_lower, ci_upper = bootstrap_correlation_ci(
            filtered_teachers["YearsOfExperience"].tolist(),
            filtered_teachers["TeacherRating"].tolist(),
        )
        st.write(f"**Bootstrap 95% CI (Spearman rho)**: `[{ci_lower:.3f}, {ci_upper:.3f}]`")


# Tab 4: Course Quality & Decoupling
with tabs[3]:
    st.subheader("Course Category Quality & Subject Variance")
    fig_cat = plot_category_level_heatmap(filtered_courses)
    st.plotly_chart(fig_cat, use_container_width=True)

    st.markdown("#### Course Complexity vs Instructor Grading Alignment")
    st.markdown(
        "A counter-intuitive pattern emerges in online education: highly experienced instructors with high ratings "
        "frequently teach foundational or mathematically rigorous coursework, producing lower student-awarded course ratings. "
        "Policy makers must not confuse course difficulty with instructor ineffectiveness."
    )

# Tab 5: Instructor Impact & Enrollment
with tabs[4]:
    st.subheader("Instructor Performance Tiers & Platform Demand")
    col_t1, col_t2 = st.columns(2)

    with col_t1:
        fig_tiers = plot_tier_comparison(filtered_teachers)
        st.plotly_chart(fig_tiers, use_container_width=True)

    with col_t2:
        tot_enroll = filtered_teachers["num_enrollments"].sum()
        tot_faculty = len(filtered_teachers)
        eir_dict = {}
        for tier in ["Low", "Mid", "High"]:
            sub = filtered_teachers[filtered_teachers["tier"] == tier]
            eir_dict[tier] = compute_enrollment_influence_ratio(
                sub["num_enrollments"].sum(), tot_enroll, len(sub), tot_faculty
            )
        fig_eir = plot_enrollment_influence_ratio(eir_dict)
        st.plotly_chart(fig_eir, use_container_width=True)

    st.markdown("#### Confounder-Controlled Enrollment Impact Model")
    enroll_model = analyze_enrollment_relationship(filtered_teachers)
    st.write(
        f"**Raw Enrollment Skewness**: `{enroll_model['raw_enrollment_skew']:.2f}` (High right-skew)"
    )
    st.write(
        f"**Bivariate Spearman Correlation**: rho = `{enroll_model['spearman_rho']:.3f}` (p = `{enroll_model['spearman_p_value']:.3f}`)"
    )
    st.write(
        f"**Confounder-Adjusted Model**: Rating Coef = `{enroll_model['adjusted_model']['rating_coef']:.3f}` "
        f"(p = `{enroll_model['adjusted_model']['rating_p_value']:.3f}`)"
    )
    st.info(f"**Policy Conclusion**: {enroll_model['verdict']}")

# Tab 6: Expertise Insights
with tabs[5]:
    st.subheader("Expertise Ranking & Faculty Development Targets")
    fig_exp_ins = plot_expertise_insights(filtered_teachers)
    st.plotly_chart(fig_exp_ins, use_container_width=True)

    st.markdown("#### Training Needs & Pedagogical Quality Opportunities")
    low_exp = (
        filtered_teachers.groupby("Expertise")["TeacherRating"]
        .mean()
        .sort_values(ascending=True)
        .head(3)
        .index.tolist()
    )
    st.warning(
        f"⚠️ **Target Training Gaps Identified**: The lowest performing discipline clusters on the platform are: "
        f"**{', '.join(low_exp)}**. We recommend targeted instructional design workshops and mentor pairings."
    )

# Tab 7: Upload & Live ML Analysis (NEW FEATURE)
with tabs[6]:
    st.subheader("📤 Real-Time Workbook Upload & Machine Learning Analysis Engine")
    st.markdown(
        "Upload any EduPro Excel spreadsheet (`.xlsx`) to perform immediate **in-memory Pydantic validation**, "
        "referential integrity auditing, plurality attribution, and backend ML statistical modeling."
    )

    col_up1, col_up2 = st.columns([2, 1])

    with col_up1:
        tab_uploader = st.file_uploader(
            "Select EduPro Excel Workbook (.xlsx)",
            type=["xlsx"],
            key="tab_excel_uploader",
            help="File must contain 'Users', 'Teachers', 'Courses', and 'Transactions' sheets.",
        )

    with col_up2:
        st.markdown("#### Baseline Template")
        st.markdown("Need a starter template or want to inspect current raw data?")
        if Path(RAW_EXCEL_FILE).exists():
            with open(RAW_EXCEL_FILE, "rb") as f:
                excel_bytes = f.read()
            st.download_button(
                label="⬇️ Download Baseline Excel Template",
                data=excel_bytes,
                file_name="EduPro_Online_Platform_Template.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

    # Process and display results if file provided in Tab or Sidebar
    active_upload = tab_uploader or uploaded_file

    if active_upload is not None:
        st.divider()
        st.subheader("🔍 Analysis Results & ML Model Diagnostics")

        file_content = active_upload.getvalue()
        upload_result = process_workbook_in_memory(file_content, run_ml_models=True)

        if not upload_result.is_valid:
            st.error("### ❌ Validation Failures Detected")
            for err in upload_result.errors:
                st.write(f"- {err}")
            if upload_result.row_counts:
                st.write("**Parsed Row Counts**:", upload_result.row_counts)
        else:
            st.success("### ✅ Schema Validation & Referential Integrity Verified (100% Valid)")

            # Row Counts & Overview
            rc = upload_result.row_counts
            c_r1, c_r2, c_r3, c_r4 = st.columns(4)
            c_r1.metric("Validated Teachers", f"{rc.get('Teachers', 0)}")
            c_r2.metric("Validated Courses", f"{rc.get('Courses', 0)}")
            c_r3.metric("Validated Transactions", f"{rc.get('Transactions', 0):,}")
            c_r4.metric("Active Learners", f"{rc.get('Users', 0):,}")

            st.markdown("#### Live Machine Learning Model Outputs")
            ml = upload_result.ml_insights

            col_m1, col_m2 = st.columns(2)
            with col_m1:
                st.markdown("##### 1. Experience vs. Rating Dynamics")
                if "diminishing_returns" in ml and "quadratic" in ml["diminishing_returns"]:
                    dr = ml["diminishing_returns"]
                    pt = dr["quadratic"]["inflection_point_years"]
                    pt_str = f"{pt:.1f} years" if pt is not None else "N/A"
                    st.write(f"- **Quadratic Model Turning Point**: `{pt_str}`")
                    st.write(
                        f"- **Quadratic Term p-value**: `{dr['quadratic']['quad_p_value']:.4f}`"
                    )
                    st.write(f"- **Interpretation**: {dr['summary']}")
                if "experience_correlation" in ml:
                    ec = ml["experience_correlation"]
                    st.write(
                        f"- **Bootstrap Spearman rho (95% CI)**: `{ec['spearman_rho']:.3f}` "
                        f"(`[{ec['ci_lower']:.3f}, {ec['ci_upper']:.3f}]`)"
                    )

            with col_m2:
                st.markdown("##### 2. Confounder-Adjusted Enrollment Model")
                if "enrollment_models" in ml:
                    em = ml["enrollment_models"]
                    st.write(f"- **Raw Enrollment Skewness**: `{em['raw_enrollment_skew']:.2f}`")
                    st.write(
                        f"- **Adjusted Rating Effect p-value**: `{em['adjusted_model']['rating_p_value']:.4f}`"
                    )
                    st.info(f"**Policy Conclusion**: {em['verdict']}")

            # Save as Production Baseline Button
            st.divider()
            st.markdown("#### ⚙️ Ingestion & Persistence Actions")
            col_act1, col_act2 = st.columns(2)

            with col_act1:
                if st.button("💾 Save as Production Raw Data & Recompute Checksum", type="primary"):
                    # Save raw file
                    Path(RAW_EXCEL_FILE).write_bytes(file_content)
                    new_hash = compute_file_sha256(RAW_EXCEL_FILE)
                    Path(RAW_HASH_FILE).write_text(new_hash, encoding="utf-8")

                    # Persist processed Parquet & CSV files
                    if (
                        upload_result.teacher_level_df is not None
                        and upload_result.course_level_df is not None
                        and upload_result.integrated_df is not None
                    ):
                        upload_result.teacher_level_df.to_parquet(
                            TEACHER_LEVEL_PARQUET_FILE, index=False
                        )
                        upload_result.teacher_level_df.to_csv(TEACHER_LEVEL_CSV_FILE, index=False)
                        upload_result.course_level_df.to_parquet(
                            COURSE_LEVEL_PARQUET_FILE, index=False
                        )
                        upload_result.course_level_df.to_csv(COURSE_LEVEL_CSV_FILE, index=False)
                        upload_result.integrated_df.to_parquet(INTEGRATED_PARQUET_FILE, index=False)
                        upload_result.integrated_df.to_csv(INTEGRATED_CSV_FILE, index=False)

                    st.success(
                        f"🎉 Workbook successfully saved as production baseline! SHA-256: `{new_hash}`"
                    )
                    st.cache_data.clear()

            with col_act2:
                # Export processed data as CSV download
                if upload_result.teacher_level_df is not None:
                    csv_buffer = io.StringIO()
                    upload_result.teacher_level_df.to_csv(csv_buffer, index=False)
                    st.download_button(
                        label="📥 Download Cleaned Teacher Analytics (CSV)",
                        data=csv_buffer.getvalue(),
                        file_name="teacher_level_analyzed.csv",
                        mime="text/csv",
                    )
    else:
        st.info(
            "💡 Drag and drop an Excel file above or use the sidebar file uploader to test the live ML engine."
        )

# Tab 8: Data & Methodology
with tabs[7]:
    st.subheader("Data Provenance & Statistical Methodology")
    st.markdown(
        """
    ### Data Integrity & Audit Summary
    - **Source**: Enterprise EduPro Online Platform dataset.
    - **Records**: 10,000 transaction events, 60 distinct instructors, 60 courses, 3,000 learners.
    - **Cryptographic Hash**: Verified SHA-256 raw file digest.
    - **Privacy Protection**: Zero learner PII (email, names) is stored in analytical Parquet tables or exposed in this dashboard.

    ### KPI Definitions & Formulas
    - **Average Teacher Rating**: Arithmetic mean $\\bar{R}_{\\text{teacher}} = \\frac{1}{N} \\sum R_i$.
    - **Average Course Rating**: Arithmetic mean $\\bar{R}_{\\text{course}} = \\frac{1}{M} \\sum R_j$.
    - **Rating Consistency Index (RCI)**: $1 - (\\sigma / \\mu)$ of an instructor's course ratings, clipped to $[0, 1]$.
      *(Returns `NaN` for teachers with $\\le 1$ course; never silently filled with 0).*
    - **Experience Impact Score**: Spearman's monotonic rank correlation $\\rho$ with bootstrap 95% confidence intervals.
    - **Enrollment Influence Ratio (EIR)**: $(\\text{Tier Enrollment Share}) / (\\text{Tier Faculty Share})$.

    ### Essential Policy Governance Warnings
    > **Correlation $\\neq$ Causation**: High instructor ratings reflect historical learner evaluations and platform dynamics.
    > They do not demonstrate direct causality of student learning gains.
    >
    > **Sample Size Context ($n=60$)**: All statistical tests incorporate bootstrap confidence intervals,
    > non-parametric permutation adjustments, and multiple-testing corrections (Benjamini-Hochberg FDR)
    > to protect against false discovery in moderate-sized cohorts.
    """
    )
