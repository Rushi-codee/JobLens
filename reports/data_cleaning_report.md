# Data Cleaning & Deduplication Report — JobLens (Phase 3)

**Generated:** 2026-12-09 09:19:49 UTC

## 1. Input & Output Record Counts
- **Raw Software Engineer Records:** 89,966 (Internal duplicates removed: 2,592 → Stage 1 unique: 87,374)
- **Raw Data Scientist Records:** 13,691 (Internal duplicates removed: 12 → Stage 1 unique: 13,679)
- **Total Raw Records Read:** 103,657
- **Cross-File Duplicate `jobId`s:** 4,394 (Identical: 4,392, Conflicting: 2)
- **Final Unique Cleaned Jobs:** 96,659
- **Reconciliation Check Passed:** `True`

## 2. Duplicate Resolution Rule
- Deterministic completeness score: (non_empty_core_fields, description_length, valid_date_flag, software_engineer_tiebreak). Preserves source_categories='software_engineer;data_scientist'.
- Conflicting records resolved preferring Software Engineer record: 1
- Conflicting records resolved preferring Data Scientist record: 1

## 3. Data Quality & Validation Summary (Post-Deduplication)
- **Valid Posted Dates:** 95,724 (2015-04-17 to 2024-12-23)
- **Unknown Epoch Sentinel Dates (`1970-01-01` → `NULL`):** 935
- **Disclosed Salaries:** 5,442 | **Undisclosed (`Not disclosed` → `NULL`, never `0`):** 91,217
- **Missing `tags_and_skills`:** 977
- **Missing `description_clean`:** 3
- **Missing `location_raw`:** 3
- **Missing `experience_raw`:** 984

## 4. Analytical Separation Verification
- Jobspiq `2026-12-01` aggregate tables remain separate in `data/processed/jobspiq_skills_demand.csv` (76 rows) and `data/processed/jobspiq_salary_benchmarks.csv` (27 rows).
- All files in `data/raw/` remain untouched.
