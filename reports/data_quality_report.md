# Data Quality & Schema Validation Report — JobLens (Phase 2)

**Generated:** 2026-12-09 07:59:03 UTC

## 1. Jobspiq CSV Validation

### `skills-demand-india.csv`
- **Total Records:** 76
- **Expected Columns Match:** `True`
- **Duplicate Rows:** 0
- **Invalid Records:** 0

| Column | Inferred Type | Missing Values |
|---|---|---|
| `rank` | integer | 0 |
| `skill` | string | 0 |
| `active_jobs` | integer | 0 |
| `share_of_tech_jobs_pct` | float | 0 |
| `page_url` | string | 0 |
| `as_of` | string | 0 |
| `window_days` | integer | 0 |
| `attribution` | string | 0 |

### `tech-salaries-stated-india.csv`
- **Total Records:** 27
- **Expected Columns Match:** `True`
- **Duplicate Rows:** 0
- **Invalid Records:** 0

| Column | Inferred Type | Missing Values |
|---|---|---|
| `group_type` | string | 0 |
| `group` | string | 0 |
| `stated_salaries` | integer | 0 |
| `lower_quartile_lpa` | float | 0 |
| `median_lpa` | float | 0 |
| `upper_quartile_lpa` | float | 0 |
| `as_of` | string | 0 |
| `window_days` | integer | 0 |
| `attribution` | string | 0 |

## 2. Naukri JSONL Streaming Validation

### `naukri_software_engineer.jsonl`
- **Total Lines Read:** 89,966
- **Valid JSON Records:** 89,966
- **Invalid / Malformed Records:** 0
- **Duplicate `jobId` Within File:** 2,592
- **Missing `jobId`:** 0
- **Empty `title`:** 0
- **Missing `tagsAndSkills`:** 981
- **Missing `jdURL`:** 0
- **Salary Breakdown:** Disclosed string/value = 5,596 | `'Not disclosed'` / N/A = 84,370 | Missing/Null = 0 | Literal `0` = 0
- **Date Parsing (`createdDate`):** Valid = 89,966 (1970-01-01 to 2024-12-23) | Invalid = 0

| JSON Field | Observed Python Types | Records Present | Missing / Empty / Absent |
|---|---|---|---|
| `ambitionBoxData` | `dict` | 63,672 | 26,294 |
| `board` | `str` | 89,966 | 0 |
| `brandingTags` | `list` | 358 | 89,608 |
| `clientCareersUrl` | `str` | 601 | 89,365 |
| `clientGroupId` | `int` | 601 | 89,365 |
| `clientHeadline` | `str` | 989 | 88,977 |
| `clientLogo` | `str` | 7,821 | 82,145 |
| `companyId` | `int` | 89,966 | 0 |
| `companyJobsUrl` | `str` | 89,966 | 0 |
| `companyName` | `str` | 89,966 | 0 |
| `consultant` | `bool` | 7,839 | 82,127 |
| `createdDate` | `str` | 89,966 | 0 |
| `currency` | `str` | 89,966 | 0 |
| `exclusive` | `bool` | 358 | 89,608 |
| `experience` | `NoneType, str` | 89,966 | 987 |
| `footerPlaceholderColor` | `str` | 89,966 | 0 |
| `footerPlaceholderLabel` | `str` | 89,966 | 0 |
| `groupId` | `int` | 89,966 | 0 |
| `hideClientName` | `bool` | 7,839 | 82,127 |
| `hiringFor` | `str` | 3,453 | 86,513 |
| `internshipTags` | `list` | 4 | 89,962 |
| `isSaved` | `bool` | 89,966 | 0 |
| `isTopGroup` | `int` | 89,966 | 0 |
| `jdURL` | `str` | 89,966 | 0 |
| `jobDescription` | `str` | 89,966 | 0 |
| `jobId` | `str` | 89,966 | 0 |
| `jobType` | `str` | 979 | 88,987 |
| `location` | `NoneType, str` | 89,966 | 2 |
| `logoPath` | `str` | 89,700 | 266 |
| `logoPathV3` | `str` | 89,700 | 266 |
| `mode` | `str` | 89,966 | 0 |
| `salary` | `str` | 89,966 | 0 |
| `showMultipleApply` | `bool` | 89,966 | 0 |
| `smbJobFields` | `dict` | 64 | 89,902 |
| `tagsAndSkills` | `str` | 88,985 | 981 |
| `title` | `str` | 89,966 | 0 |
| `vacancy` | `int` | 4,533 | 85,433 |

### `naukri_data_scientist.jsonl`
- **Total Lines Read:** 13,691
- **Valid JSON Records:** 13,691
- **Invalid / Malformed Records:** 0
- **Duplicate `jobId` Within File:** 12
- **Missing `jobId`:** 0
- **Empty `title`:** 0
- **Missing `tagsAndSkills`:** 56
- **Missing `jdURL`:** 0
- **Salary Breakdown:** Disclosed string/value = 1,277 | `'Not disclosed'` / N/A = 12,414 | Missing/Null = 0 | Literal `0` = 0
- **Date Parsing (`createdDate`):** Valid = 13,691 (1970-01-01 to 2024-12-23) | Invalid = 0

| JSON Field | Observed Python Types | Records Present | Missing / Empty / Absent |
|---|---|---|---|
| `ambitionBoxData` | `dict` | 10,231 | 3,460 |
| `board` | `str` | 13,691 | 0 |
| `brandingTags` | `list` | 103 | 13,588 |
| `clientCareersUrl` | `str` | 128 | 13,563 |
| `clientGroupId` | `int` | 128 | 13,563 |
| `clientHeadline` | `str` | 255 | 13,436 |
| `clientLogo` | `str` | 1,658 | 12,033 |
| `companyId` | `int` | 13,691 | 0 |
| `companyJobsUrl` | `str` | 13,691 | 0 |
| `companyName` | `str` | 13,691 | 0 |
| `consultant` | `bool` | 1,659 | 12,032 |
| `createdDate` | `str` | 13,691 | 0 |
| `currency` | `str` | 13,691 | 0 |
| `exclusive` | `bool` | 103 | 13,588 |
| `experience` | `NoneType, str` | 13,691 | 60 |
| `footerPlaceholderColor` | `str` | 13,691 | 0 |
| `footerPlaceholderLabel` | `str` | 13,691 | 0 |
| `groupId` | `int` | 13,691 | 0 |
| `hideClientName` | `bool` | 1,659 | 12,032 |
| `hiringFor` | `str` | 896 | 12,795 |
| `isSaved` | `bool` | 13,691 | 0 |
| `isTopGroup` | `int` | 13,691 | 0 |
| `jdURL` | `str` | 13,691 | 0 |
| `jobDescription` | `str` | 13,691 | 0 |
| `jobId` | `str` | 13,691 | 0 |
| `jobType` | `str` | 59 | 13,632 |
| `location` | `NoneType, str` | 13,691 | 1 |
| `logoPath` | `str` | 13,641 | 50 |
| `logoPathV3` | `str` | 13,641 | 50 |
| `mode` | `str` | 13,691 | 0 |
| `salary` | `str` | 13,691 | 0 |
| `showMultipleApply` | `bool` | 13,691 | 0 |
| `smbJobFields` | `dict` | 10 | 13,681 |
| `tagsAndSkills` | `str` | 13,635 | 56 |
| `title` | `str` | 13,691 | 0 |
| `vacancy` | `int` | 1,079 | 12,612 |

## 3. Cross-File Duplicate Check (Naukri)
- **Overlapping `jobId` across Software Engineer & Data Scientist files:** 4,394

## 4. Key Phase 3 Cleaning Actions Identified
1. Deduplicate Naukri records across both JSONL files using `jobId` (preserving first occurrence or merging role tags).
2. Handle optional schema fields such as `internshipTags` gracefully when normalizing records.
3. Strip HTML tags (`<br>`, `<p>`, etc.) from `jobDescription` before Regex skill extraction.
4. Parse and standardize `location` (split multi-city strings, normalize Bengaluru/Bangalore, etc.) and `experience` ranges.
5. Keep `salary` strings untouched when `'Not disclosed'` or missing (never coerce to `0`).
