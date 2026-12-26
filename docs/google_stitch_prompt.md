# Google Stitch AI Design Prompt & Specification Kit

This document provides ready-to-use prompts for **Google Stitch** ([stitch.withgoogle.com](https://stitch.withgoogle.com/)), Google Labs' AI-native UI design and code generation tool.

---

## 🎨 Master Prompt for Google Stitch (`stitch.withgoogle.com`)

Copy and paste the prompt below into the **Google Stitch** prompt bar to generate matching UI variants:

```text
Design a clean, modern, enterprise data analytics dashboard called "EduPro: Instructor Performance & Course Quality Evaluation" using Google Material Design 3 and Tailwind CSS styling.

Target Audience: Educational leadership and government policy regulators.
Key Theme: Academic rigor, defensible empirical statistics, high trust, institutional governance.
Color Palette: Clean white (#ffffff) and slate (#f8fafc) background, Google Blue (#1a73e8) primary accents, Emerald Green (#10b981) for verification badges, Indigo (#4f46e5) for secondary charts, dark slate (#0f172a) for high contrast text.

Key Layout Sections:
1. Navigation Header:
   - EduPro Analytics logo with a graduation cap icon.
   - Badge: "Google Stitch UI - Material Design 3".
   - Action buttons: "Download Template (.xlsx)" and "Export PDF Report".

2. Hero Scope Banner:
   - Dark gradient background (navy to slate).
   - Headline: "Instructor Performance & Course Quality Evaluation".
   - Subtitle: "Empirical non-parametric evaluation platform with cryptographic raw data integrity".

3. Interactive Drag-and-Drop Ingestion Card:
   - Dashed border dropzone with an upload icon.
   - Text: "Drag and drop your EduPro Excel workbook (.xlsx) here to run real-time Pydantic validation & ML analysis".
   - 4-column validation checklist cards showing:
     * Teachers Validated (with green checkmark pill)
     * Courses Validated (with green checkmark pill)
     * Transactions & Attribution Resolved (with green checkmark pill)
     * Learner Profiles & PII Sanitized (with green shield pill)

4. Executive KPI Metric Strip (5 cards):
   - Average Teacher Rating (3.13 / 5.0)
   - Average Course Rating (3.10 / 5.0)
   - Calibrated Alignment Index (CAI: 0.74 / 1.0)
   - Total Platform Revenue ($911,400)
   - Active Faculty Cohort (60 Teachers)

5. Real-Time Machine Learning Insights (2 interactive chart cards):
   - Card A: "Experience vs. Rating Dynamics" with a line chart showing a quadratic diminishing returns curve, a plateau marker badge ("Plateau ~ 12 Years"), and Spearman bootstrap rho = 0.671.
   - Card B: "Discipline Quality Comparison" with a horizontal bar chart ranking subject areas (Digital Marketing top at 3.71, Design at 1.99).

6. Interactive Instructor Leaderboard Table:
   - Search bar to filter faculty.
   - Columns: Instructor ID, Name, Discipline, Experience, Rating, Courses Taught, Total Enrollments.
   - Clean alternating row hover effects and rounded badges.

7. Institutional Governance Footer:
   - Note on non-causal statistical interpretation and governance compliance.
```

---

## 🛠️ How to Export from Google Stitch to This Project

1. Go to **[stitch.withgoogle.com](https://stitch.withgoogle.com/)**.
2. Paste the prompt above.
3. Once Stitch generates the design, refine any components using follow-up prompts (e.g., *"Make the cards more rounded"* or *"Add dark mode"*).
4. Click **Export Code** (HTML/Tailwind or React).
5. Replace or supplement `frontend/index.html` with your exported code.
6. The FastAPI backend at `app/api.py` will immediately serve it at `http://localhost:8000` with live API endpoints!
