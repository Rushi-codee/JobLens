# Data Sources & Integrity Log — JobLens

This document records all public data sources acquired and used in **JobLens – Placement Intelligence**, including source URLs, licences, attribution, download dates, snapshot dates, record counts, field descriptions, and known limitations.

> **Core Analytical Rule:** Jobspiq aggregate market statistics (`2026-12-01`) and Naukri individual job postings (historical snapshot up to `2024-12-23`) are kept analytically separate. Their counts are never added together, and historical Naukri listings are never represented as current live vacancies. Job-posting demand measures *advertised demand*, not actual hiring.

---

## 1. Jobspiq India Tech Job Market Dataset

- **Official GitHub Repository:** <https://github.com/jobspiq/jobspiq-public>
- **Hugging Face Mirror:** <https://huggingface.co/datasets/jaydeepgoswami/Jobspiq>
- **Snapshot Selected:** `2026-12-01`
- **Download Date:** `2026-12-09` (UTC)
- **Licence:** **CC BY 4.0** (Creative Commons Attribution 4.0 International)
- **Required Attribution:** `Jobspiq (https://jobspiq.in/data), CC BY 4.0`

### Files Acquired (Preserved in `data/raw/jobspiq/`)
1. **`skills-demand-india.csv`** (`8.81 KB`, **76 records**, 0 missing, 0 duplicates)
   - Source URL: <https://raw.githubusercontent.com/jobspiq/jobspiq-public/main/data/2026-12-01/skills-demand-india.csv>
   - Window: 30 days before `2026-12-01`
   - Columns: `rank`, `skill`, `active_jobs`, `share_of_tech_jobs_pct`, `page_url`, `as_of`, `window_days`, `attribution`
2. **`tech-salaries-stated-india.csv`** (`2.72 KB`, **27 records**, 0 missing, 0 duplicates)
   - Source URL: <https://raw.githubusercontent.com/jobspiq/jobspiq-public/main/data/2026-12-01/tech-salaries-stated-india.csv>
   - Window: 90 days before `2026-12-01`
   - Columns: `group_type`, `group`, `stated_salaries`, `lower_quartile_lpa`, `median_lpa`, `upper_quartile_lpa`, `as_of`, `window_days`, `attribution`

### Known Limitations
- **Aggregate only:** Contains no individual job listings, company names, cities, or job descriptions.
- **Stated-salary selection bias:** Only employer-stated salaries are included (no estimates); groups with fewer than 25 stated salaries are excluded. Stated ranges reflect advertised pay, not actual compensation paid.

---

## 2. Naukri India Tech Job Postings Dataset

- **Repository:** <https://huggingface.co/datasets/muhammetakkurt/naukri-jobs-dataset>
- **Download Date:** `2026-12-09` (UTC)
- **Licence:** **CC BY-NC 4.0** (Creative Commons Attribution-NonCommercial 4.0)
- **Licence Restriction:** **Non-commercial academic use only.** Do not use commercially; provide attribution: `muhammetakkurt/naukri-jobs-dataset (Hugging Face), CC BY-NC 4.0`.
- **Snapshot / Date Range:** Postings with `createdDate` up to `2024-12-23` (some records contain `1970-01-01` epoch sentinel timestamps, to be handled in Phase 3).

### Files Acquired (Preserved in `data/raw/naukri/`)
1. **`naukri_software_engineer.jsonl`** (`156.47 MB`, **89,966 valid JSON records**, 0 malformed, 2,592 internal duplicate `jobId`s)
   - Source URL: <https://huggingface.co/datasets/muhammetakkurt/naukri-jobs-dataset/resolve/main/naukri_software_engineer.jsonl>
2. **`naukri_data_scientist.jsonl`** (`26.51 MB`, **13,691 valid JSON records**, 0 malformed, 12 internal duplicate `jobId`s)
   - Source URL: <https://huggingface.co/datasets/muhammetakkurt/naukri-jobs-dataset/resolve/main/naukri_data_scientist.jsonl>
- **Cross-file duplicate `jobId`s:** `4,394` overlapping `jobId`s across the two files (to be deduplicated in Phase 3).

### Key Fields
- Core fields: `jobId`, `title`, `companyName`, `location`, `experience`, `salary`, `currency`, `tagsAndSkills`, `jobDescription`, `jdURL`, `createdDate`, `mode`, `board`.
- Optional schema fields (present on a subset of records): `internshipTags` (4 records in SE file), `jobType`, `vacancy`, `hiringFor`, `ambitionBoxData`, `brandingTags`, `smbJobFields`.

### Known Limitations
- **Historical snapshot:** Reflects postings collected around late 2024, not current live vacancies.
- **Category scope:** Covers Software Engineer and Data Scientist search categories on Naukri, not the entire Indian job market.
- **Salary sparsity:** Over 93% of listings list `'Not disclosed'` for salary (`84,370` of `89,966` SE; `12,414` of `13,691` DS). Missing/undisclosed salaries are never treated as `0`.
- **HTML markup:** `jobDescription` contains raw HTML tags requiring cleaning prior to Regex skill extraction.

---

## 3. Verification Reports

- [Data Acquisition Report](reports/data_acquisition_report.md)
- [Data Quality & Schema Validation Report](reports/data_quality_report.md)
