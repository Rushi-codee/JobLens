# JobLens – Placement Intelligence

> **Decode the Job Market. Discover Your Career Direction.**

**JobLens – Placement Intelligence** is an interactive data analytics and placement intelligence platform built to analyze the Indian technology job market. Using real public job-posting and market-benchmark datasets, SQLite, SQL analytics, Regex skill extraction, and a clean Streamlit + Plotly dashboard, JobLens helps students understand in-demand technical skills, job roles, hiring locations, salary benchmarks, and personal skill gaps.

> **Important Disclaimer:** JobLens is an academic data analytics platform. It does **not** predict hiring probability or guarantee job placement. Historical Naukri postings (up to `2024-12-23`) are never represented as current live vacancies, and Jobspiq market aggregates (`2026-12-01`) are kept analytically separate.

---

## Problem Statement & Objectives

Students preparing for technology placements often lack a clear, data-backed view of what skills are actually requested across different roles and cities. JobLens addresses this by:

1. Identifying the most frequently observed technical skills and role categories in Indian tech job postings.
2. Providing an interactive, filterable explorer for historical job listings.
3. Comparing observed job-posting skill frequencies against Jobspiq's 30-day market-wide skill snapshot.
4. Allowing students to benchmark their self-reported skills against target roles using a transparent skill-coverage formula.
5. Visualizing city-wise job concentrations and documented salary benchmarks (with sample sizes and selection-bias disclosures).
6. Enabling one-click CSV exports and reproducible quality/extraction reports.

---

## Key Features (6 Interactive Modules)

1. **Industry Overview (`pages/1_Industry_Overview.py`)** — Macro KPI cards (`96,659` unique postings, `83.2%` skill extraction coverage, `20,778` companies, `70` canonical skills), role distribution, top 10 skills, experience levels, work arrangements, and yearly posting trends.
2. **Job Market Explorer (`pages/2_Job_Market_Explorer.py`)** — SQLite-backed multi-filter search (title keyword, company, role, city, skill, experience, work mode, year, disclosed salary), pagination (25/page), Reset Filters, and full posting detail inspection.
3. **Skill Demand Intelligence (`pages/3_Skill_Demand_Intelligence.py`)** — Top 10 / Top 20 / All skill rankings, category breakdown, role-vs-skill heatmap, side-by-side skill comparison, searchable table, and a separate tab for Jobspiq's 30-day aggregate skill demand.
4. **My Skill Gap Analyzer (`pages/4_My_Skill_Gap_Analyzer.py`)** — Interactive student tool with target role, optional city filter, and multi-select current skills; outputs matched skills, missing skills, transparent match percentage, learning priorities, and CSV download.
5. **Location & Salary Insights (`pages/5_Location_Salary_Insights.py`)** — Top hiring cities with role/skill filters, city deep-dive charts, disclosed Naukri salary distributions (excluding undisclosed salaries), and separate Jobspiq stated-salary quartiles (LPA) with sample sizes.
6. **Reports & Insights (`pages/6_Reports_Insights.py`)** — Live-calculated key findings, SQLite data-quality summary, calculation methodology, and 4 CSV downloads.

---

## Technology Stack

- **Language:** Python 3
- **Data Processing:** Pandas, NumPy, Python Regex (`re`) + JSON skill taxonomy
- **Database & Querying:** SQLite (`database/joblens.db`), parameterized SQL
- **Frontend & Visualizations:** Streamlit, Plotly
- **Testing:** Pytest

---

## Project Structure

```text
JobLens/
│
├── app.py                              # Main Streamlit landing page
├── requirements.txt                    # Python dependencies
├── README.md                           # Project documentation & setup guide
├── DATA_SOURCES.md                     # Data provenance, licences, and limitations
├── .gitignore                          # Git ignore rules
│
├── .streamlit/
│   └── config.toml                     # Light-theme UI configuration
│
├── data/
│   ├── skill_taxonomy.json             # Configurable dictionary of 70 canonical skills & aliases
│   ├── raw/                            # Untouched original datasets (git-ignored)
│   │   ├── jobspiq/                    # Jobspiq 2026-12-01 CSV snapshots
│   │   └── naukri/                     # Naukri JSONL raw files
│   ├── processed/                      # Cleaned CSVs & JSON summaries (git-ignored)
│   └── external/                       # Reserved for external reference files
│
├── database/
│   └── joblens.db                      # Populated SQLite database (git-ignored)
│
├── src/
│   ├── data_loader.py                  # Phase 2: Streaming data acquisition & validation
│   ├── data_cleaner.py                 # Phase 3: HTML cleaning, deduplication & standardization
│   ├── skill_extractor.py              # Phase 3: Boundary-safe Regex skill extraction engine
│   ├── database.py                     # Phase 4: SQLite schema creation & population
│   ├── analytics.py                    # Phase 4: Parameterized SQL analytics queries
│   └── dashboard_utils.py              # Phase 5: Shared UI helpers, caching & Plotly styling
│
├── pages/
│   ├── 1_Industry_Overview.py
│   ├── 2_Job_Market_Explorer.py
│   ├── 3_Skill_Demand_Intelligence.py
│   ├── 4_My_Skill_Gap_Analyzer.py
│   ├── 5_Location_Salary_Insights.py
│   └── 6_Reports_Insights.py
│
├── tests/
│   ├── test_data_cleaner.py
│   ├── test_skill_extractor.py
│   ├── test_analytics.py
│   └── test_dashboard.py
│
├── reports/
│   ├── data_acquisition_report.md
│   ├── data_quality_report.md
│   ├── data_cleaning_report.md
│   ├── skill_extraction_report.md
│   └── dashboard_implementation_report.md
│
└── assets/
    └── joblens-logo.png                # Official JobLens sidebar & favicon logo
```

---

## Architecture & Data Flow

```text
Raw Public Data (data/raw/)
   │
   ▼  src/data_loader.py (streaming download & SHA-256 validation)
   ▼  src/data_cleaner.py (HTML strip, 2-stage jobId deduplication, city/title/salary normalization)
   ▼  src/skill_extractor.py (Regex + data/skill_taxonomy.json)
Processed Datasets (data/processed/)
   │
   ▼  src/database.py
SQLite Database (database/joblens.db)
   │
   ▼  src/analytics.py (parameterized SQL queries)
Streamlit Dashboard (app.py + pages/*.py)
```

---

## Database Design (`database/joblens.db`)

- `data_sources` — Source URLs, licences, snapshot dates, and download dates.
- `companies` — Normalized company lookup table (`20,778` unique companies).
- `locations` — Standardized city, state, and remote flags (`2,845` location records).
- `jobs` — Deduplicated Naukri postings (`96,659` records) with cleaned titles, role categories, experience, disclosed salary flags/ranges, and `NULL` for undisclosed salaries or `1970-01-01` sentinel dates.
- `skills` — Canonical skill dictionary (`70` skills across 12 categories).
- `job_skills` — Deduplicated many-to-many mapping (`314,729` edges) with match source and evidence.
- `jobspiq_skills_demand` — Separate table for Jobspiq 30-day aggregate skill demand (`76` rows).
- `jobspiq_salary_benchmarks` — Separate table for Jobspiq 90-day stated-salary quartiles (`27` rows).

---

## Data Sources & Limitations

1. **Naukri India Tech Job Postings (`muhammetakkurt/naukri-jobs-dataset`)**
   - **Licence:** **CC BY-NC 4.0** (Non-commercial academic use only).
   - **Scope:** Historical snapshot (valid dates `2015-04-17` to `2024-12-23`) covering Software Engineer and Data Scientist categories. Over 94% of postings list salary as `"Not disclosed"`.
2. **Jobspiq India Tech Job Market Dataset (`jobspiq/jobspiq-public`)**
   - **Licence:** **CC BY 4.0** (`Jobspiq (https://jobspiq.in/data), CC BY 4.0`).
   - **Scope:** `2026-12-01` aggregate snapshot (30-day skill demand; 90-day employer-stated salary quartiles with minimum 25 stated salaries per group).

See [DATA_SOURCES.md](DATA_SOURCES.md) for complete provenance, checksums, and limitations.

---

## Setup & Execution Guide

### 1. Clone the Repository & Create a Virtual Environment

```powershell
git clone https://github.com/Rushi-codee/JobLens.git
cd JobLens
python -m venv .venv
.venv\Scripts\Activate.ps1
```

*(On macOS/Linux: `source .venv/bin/activate`)*

### 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 3. Run the Data Pipeline (First-Time Setup)

If `data/raw/`, `data/processed/`, or `database/joblens.db` are not yet present locally, run Phases 2–4 in order:

```powershell
# Step 1: Download raw public datasets into data/raw/ and validate schemas
python -m src.data_loader

# Step 2: Clean, deduplicate, and extract skills into data/processed/
python -m src.data_cleaner

# Step 3: Build and populate database/joblens.db
python -m src.database
```

### 4. Run Automated Tests

```powershell
python -m pytest tests/ -v
```

### 5. Launch the Dashboard

```powershell
python -m streamlit run app.py
```

Open **`http://localhost:8501`** in your browser.

---

## Future Enhancements

- Add scheduled snapshots of Jobspiq's monthly releases for longitudinal skill-trend tracking.
- Expand `data/skill_taxonomy.json` to include cybersecurity, mobile, and embedded-systems tooling.
- Add resume keyword parsing (local-only PDF/text upload) to auto-populate the Skill Gap Analyzer.
