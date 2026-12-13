# Data Acquisition Report — JobLens (Phase 2)

**Generated:** 2026-12-09 07:59:03 UTC

> **Analytical Separation Rule:** Jobspiq aggregate statistics (`CC BY 4.0`, Dec 2026) and Naukri individual job postings (`CC BY-NC 4.0`, historical snapshot) are stored and analyzed separately. Their counts are never combined, and historical Naukri postings are never presented as current live vacancies.

## 1. Acquired Files Summary

| Dataset | File | Size | Records | Snapshot / Date Range | Licence |
|---|---|---|---|---|---|
| Jobspiq | `data\raw\jobspiq\skills-demand-india.csv` | 8.81 KB (9,017 bytes) | 76 | 2026-12-01 | CC BY 4.0 |
| Jobspiq | `data\raw\jobspiq\tech-salaries-stated-india.csv` | 2.72 KB (2,781 bytes) | 27 | 2026-12-01 | CC BY 4.0 |
| Naukri | `data\raw\naukri\naukri_software_engineer.jsonl` | 156.47 MB (164,070,951 bytes) | 89,966 | 1970-01-01 to 2024-12-23 | CC BY-NC 4.0 (Non-Commercial Academic Use Only) |
| Naukri | `data\raw\naukri\naukri_data_scientist.jsonl` | 26.51 MB (27,796,734 bytes) | 13,691 | 1970-01-01 to 2024-12-23 | CC BY-NC 4.0 (Non-Commercial Academic Use Only) |

## 2. Source Details & Integrity Checksums

### `skills-demand-india.csv`
- **Local Path:** `data\raw\jobspiq\skills-demand-india.csv`
- **Source URL:** https://raw.githubusercontent.com/jobspiq/jobspiq-public/main/data/2026-12-01/skills-demand-india.csv
- **Licence:** CC BY 4.0
- **Required Attribution:** `Jobspiq (https://jobspiq.in/data), CC BY 4.0`
- **Download Date:** 2026-12-09 07:57:19 UTC
- **Snapshot / Collection Date:** 2026-12-01
- **File Size:** 8.81 KB (9,017 bytes)
- **SHA-256:** `e22c1d2c88c22329cce8563b8b231af9ddd51276b4117521a26516cf4675232b`
- **Valid Records:** 76

### `tech-salaries-stated-india.csv`
- **Local Path:** `data\raw\jobspiq\tech-salaries-stated-india.csv`
- **Source URL:** https://raw.githubusercontent.com/jobspiq/jobspiq-public/main/data/2026-12-01/tech-salaries-stated-india.csv
- **Licence:** CC BY 4.0
- **Required Attribution:** `Jobspiq (https://jobspiq.in/data), CC BY 4.0`
- **Download Date:** 2026-12-09 07:57:20 UTC
- **Snapshot / Collection Date:** 2026-12-01
- **File Size:** 2.72 KB (2,781 bytes)
- **SHA-256:** `8634704e336fe87880cd337ce82401950f2dd115fc5cd66961f24f19d7353bb3`
- **Valid Records:** 27

### `naukri_software_engineer.jsonl`
- **Local Path:** `data\raw\naukri\naukri_software_engineer.jsonl`
- **Source URL:** https://huggingface.co/datasets/muhammetakkurt/naukri-jobs-dataset/resolve/main/naukri_software_engineer.jsonl
- **Licence:** CC BY-NC 4.0 (Non-Commercial Academic Use Only)
- **Required Attribution:** `muhammetakkurt/naukri-jobs-dataset (Hugging Face), CC BY-NC 4.0`
- **Download Date:** 2026-12-09 07:58:38 UTC
- **Snapshot / Collection Date:** 1970-01-01 to 2024-12-23
- **File Size:** 156.47 MB (164,070,951 bytes)
- **SHA-256:** `2be601ede449d0dc55b7fe947ecd3b1b318d877cb6e815e3f9ce13e055e089cb`
- **Valid Records:** 89,966

### `naukri_data_scientist.jsonl`
- **Local Path:** `data\raw\naukri\naukri_data_scientist.jsonl`
- **Source URL:** https://huggingface.co/datasets/muhammetakkurt/naukri-jobs-dataset/resolve/main/naukri_data_scientist.jsonl
- **Licence:** CC BY-NC 4.0 (Non-Commercial Academic Use Only)
- **Required Attribution:** `muhammetakkurt/naukri-jobs-dataset (Hugging Face), CC BY-NC 4.0`
- **Download Date:** 2026-12-09 07:59:02 UTC
- **Snapshot / Collection Date:** 1970-01-01 to 2024-12-23
- **File Size:** 26.51 MB (27,796,734 bytes)
- **SHA-256:** `8deae3acc32107aea89e1cbb3ce5e4107647d872d9166e1a4b983da93e85d3b7`
- **Valid Records:** 13,691

## 3. Cross-File Notes
- Overlapping `jobId` values across `naukri_software_engineer.jsonl` and `naukri_data_scientist.jsonl`: **4,394** (to be deduplicated in Phase 3).
- All raw files were saved directly to `data/raw/` and have not been modified.
