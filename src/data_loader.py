"""Phase 2 Data Acquisition & Validation for JobLens.

Downloads genuine public datasets into data/raw/ without modifying them,
streams large JSONL files line by line for schema and quality validation,
and generates data_acquisition_report.md and data_quality_report.md.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_JOBSPIQ_DIR = PROJECT_ROOT / "data" / "raw" / "jobspiq"
RAW_NAUKRI_DIR = PROJECT_ROOT / "data" / "raw" / "naukri"
REPORTS_DIR = PROJECT_ROOT / "reports"

JOBSPIQ_SNAPSHOT = "2026-12-01"
JOBSPIQ_BASE_URL = (
    f"https://raw.githubusercontent.com/jobspiq/jobspiq-public/main/data/{JOBSPIQ_SNAPSHOT}"
)
JOBSPIQ_FILES = {
    "skills-demand-india.csv": {
        "url": f"{JOBSPIQ_BASE_URL}/skills-demand-india.csv",
        "expected_cols": [
            "rank",
            "skill",
            "active_jobs",
            "share_of_tech_jobs_pct",
            "page_url",
            "as_of",
            "window_days",
            "attribution",
        ],
    },
    "tech-salaries-stated-india.csv": {
        "url": f"{JOBSPIQ_BASE_URL}/tech-salaries-stated-india.csv",
        "expected_cols": [
            "group_type",
            "group",
            "stated_salaries",
            "lower_quartile_lpa",
            "median_lpa",
            "upper_quartile_lpa",
            "as_of",
            "window_days",
            "attribution",
        ],
    },
}

NAUKRI_BASE_URL = "https://huggingface.co/datasets/muhammetakkurt/naukri-jobs-dataset/resolve/main"
NAUKRI_FILES = {
    "naukri_software_engineer.jsonl": f"{NAUKRI_BASE_URL}/naukri_software_engineer.jsonl",
    "naukri_data_scientist.jsonl": f"{NAUKRI_BASE_URL}/naukri_data_scientist.jsonl",
}


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a file using streaming reads."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def download_file(url: str, dest: Path, force: bool = False) -> tuple[bool, str]:
    """Download a file via streaming chunks if not already present.

    Returns (downloaded_now, timestamp_iso).
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0 and not force:
        mtime = datetime.fromtimestamp(dest.stat().st_mtime, tz=timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S UTC"
        )
        return False, mtime

    req = urllib.request.Request(url, headers={"User-Agent": "JobLens-DataAcquisition/1.0"})
    tmp_path = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(req, timeout=120) as resp, tmp_path.open("wb") as out:
        while chunk := resp.read(1024 * 256):
            out.write(chunk)
    tmp_path.replace(dest)
    now_iso = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    return True, now_iso


def format_size(num_bytes: int) -> str:
    """Format byte size into human-readable string."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.2f} KB ({num_bytes:,} bytes)"
    return f"{num_bytes / (1024 * 1024):.2f} MB ({num_bytes:,} bytes)"


def _infer_csv_type(values: list[str]) -> str:
    """Infer simple data type from non-empty string values."""
    non_empty = [v.strip() for v in values if v is not None and v.strip() != ""]
    if not non_empty:
        return "empty/unknown"
    try:
        for v in non_empty:
            int(v)
        return "integer"
    except ValueError:
        pass
    try:
        for v in non_empty:
            float(v)
        return "float"
    except ValueError:
        pass
    return "string"


def validate_jobspiq_csv(path: Path, expected_cols: list[str], url: str, dl_time: str) -> dict[str, Any]:
    """Validate a Jobspiq CSV snapshot without modifying the file."""
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        columns = list(reader.fieldnames or [])
        rows = list(reader)

    col_values: dict[str, list[str]] = {c: [] for c in columns}
    missing_counts: dict[str, int] = {c: 0 for c in columns}
    seen_rows: set[tuple[str, ...]] = set()
    duplicate_rows = 0

    for row in rows:
        row_key = tuple((row.get(c) or "").strip() for c in columns)
        if row_key in seen_rows:
            duplicate_rows += 1
        else:
            seen_rows.add(row_key)
        for c in columns:
            val = row.get(c)
            col_values[c].append(val or "")
            if val is None or val.strip() == "":
                missing_counts[c] += 1

    dtypes = {c: _infer_csv_type(col_values[c]) for c in columns}
    as_of_vals = sorted({v.strip() for v in col_values.get("as_of", []) if v.strip()})
    attributions = sorted({v.strip() for v in col_values.get("attribution", []) if v.strip()})

    return {
        "file_name": path.name,
        "file_path": str(path.relative_to(PROJECT_ROOT)),
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "source_url": url,
        "license": "CC BY 4.0",
        "attribution": ", ".join(attributions) if attributions else "Jobspiq (https://jobspiq.in/data), CC BY 4.0",
        "download_date": dl_time,
        "snapshot_date": ", ".join(as_of_vals) if as_of_vals else JOBSPIQ_SNAPSHOT,
        "total_records": len(rows),
        "columns": columns,
        "expected_columns_match": columns == expected_cols,
        "missing_counts": missing_counts,
        "duplicate_count": duplicate_rows,
        "invalid_records": 0 if columns == expected_cols else len(rows),
        "dtypes": dtypes,
    }


def _is_missing_value(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str) and val.strip() == "":
        return True
    if isinstance(val, (list, dict)) and len(val) == 0:
        return True
    return False


def _parse_naukri_date(val: Any) -> datetime | None:
    if not isinstance(val, str) or not val.strip():
        return None
    text = val.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def validate_naukri_jsonl(path: Path, url: str, dl_time: str) -> tuple[dict[str, Any], set[str]]:
    """Stream-validate a Naukri JSONL file line by line without loading all records into memory."""
    total_lines = 0
    valid_records = 0
    invalid_records: list[dict[str, Any]] = []
    field_presence: Counter[str] = Counter()
    field_missing: Counter[str] = Counter()
    field_types: dict[str, set[str]] = {}
    seen_job_ids: set[str] = set()
    duplicate_job_ids = 0
    missing_job_id = 0
    empty_titles = 0
    missing_skills = 0
    missing_urls = 0
    salary_disclosed = 0
    salary_not_disclosed = 0
    salary_missing_or_null = 0
    salary_zero_literal = 0
    parsed_dates: list[datetime] = []
    invalid_dates = 0

    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line_num, raw_line in enumerate(f, 1):
            stripped = raw_line.strip()
            if not stripped:
                total_lines += 1
                invalid_records.append({"line": line_num, "reason": "Empty/blank line"})
                continue
            total_lines += 1
            try:
                obj = json.loads(stripped)
            except json.JSONDecodeError as exc:
                invalid_records.append({"line": line_num, "reason": f"JSONDecodeError: {exc.msg}"})
                continue

            if not isinstance(obj, dict):
                invalid_records.append({"line": line_num, "reason": f"Expected JSON object, got {type(obj).__name__}"})
                continue

            valid_records += 1
            for k, v in obj.items():
                field_presence[k] += 1
                field_types.setdefault(k, set()).add(type(v).__name__)
                if _is_missing_value(v):
                    field_missing[k] += 1

            # Job ID checks
            jid = obj.get("jobId")
            if _is_missing_value(jid):
                missing_job_id += 1
            else:
                jid_str = str(jid).strip()
                if jid_str in seen_job_ids:
                    duplicate_job_ids += 1
                else:
                    seen_job_ids.add(jid_str)

            # Title check
            if _is_missing_value(obj.get("title")):
                empty_titles += 1

            # Skills & URL checks
            if _is_missing_value(obj.get("tagsAndSkills")):
                missing_skills += 1
            if _is_missing_value(obj.get("jdURL")):
                missing_urls += 1

            # Salary checks (never treat missing as zero)
            sal = obj.get("salary")
            if _is_missing_value(sal):
                salary_missing_or_null += 1
            elif isinstance(sal, (int, float)) and sal == 0:
                salary_zero_literal += 1
            elif isinstance(sal, str) and sal.strip().lower() in {"not disclosed", "na", "n/a", "none"}:
                salary_not_disclosed += 1
            else:
                salary_disclosed += 1

            # Date checks
            cdate = obj.get("createdDate")
            if not _is_missing_value(cdate):
                dt = _parse_naukri_date(cdate)
                if dt is None:
                    invalid_dates += 1
                else:
                    parsed_dates.append(dt)

    all_fields = sorted(field_presence.keys())
    # A field absent from a record is also missing for that record
    missing_summary = {}
    for field in all_fields:
        absent = valid_records - field_presence[field]
        missing_summary[field] = absent + field_missing[field]

    min_date = min(parsed_dates).strftime("%Y-%m-%d") if parsed_dates else "N/A"
    max_date = max(parsed_dates).strftime("%Y-%m-%d") if parsed_dates else "N/A"

    summary = {
        "file_name": path.name,
        "file_path": str(path.relative_to(PROJECT_ROOT)),
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "source_url": url,
        "license": "CC BY-NC 4.0 (Non-Commercial Academic Use Only)",
        "attribution": "muhammetakkurt/naukri-jobs-dataset (Hugging Face), CC BY-NC 4.0",
        "download_date": dl_time,
        "snapshot_date": f"{min_date} to {max_date}" if parsed_dates else "Unknown",
        "total_lines": total_lines,
        "total_records": valid_records,
        "fields": all_fields,
        "field_presence": dict(field_presence),
        "missing_counts": missing_summary,
        "duplicate_count": duplicate_job_ids,
        "missing_job_id": missing_job_id,
        "empty_titles": empty_titles,
        "missing_skills": missing_skills,
        "missing_urls": missing_urls,
        "salary_disclosed": salary_disclosed,
        "salary_not_disclosed": salary_not_disclosed,
        "salary_missing_or_null": salary_missing_or_null,
        "salary_zero_literal": salary_zero_literal,
        "valid_dates": len(parsed_dates),
        "invalid_dates": invalid_dates,
        "invalid_records": invalid_records,
        "dtypes": {k: ", ".join(sorted(v)) for k, v in sorted(field_types.items())},
    }
    return summary, seen_job_ids


def write_acquisition_report(jobspiq_stats: list[dict[str, Any]], naukri_stats: list[dict[str, Any]], cross_dups: int) -> Path:
    """Generate reports/data_acquisition_report.md."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORTS_DIR / "data_acquisition_report.md"

    lines = [
        "# Data Acquisition Report — JobLens (Phase 2)",
        "",
        f"**Generated:** {datetime.now(tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
        "",
        "> **Analytical Separation Rule:** Jobspiq aggregate statistics (`CC BY 4.0`, Dec 2026) and Naukri individual job postings (`CC BY-NC 4.0`, historical snapshot) are stored and analyzed separately. Their counts are never combined, and historical Naukri postings are never presented as current live vacancies.",
        "",
        "## 1. Acquired Files Summary",
        "",
        "| Dataset | File | Size | Records | Snapshot / Date Range | Licence |",
        "|---|---|---|---|---|---|",
    ]
    for s in jobspiq_stats:
        lines.append(
            f"| Jobspiq | `{s['file_path']}` | {format_size(s['size_bytes'])} | {s['total_records']:,} | {s['snapshot_date']} | {s['license']} |"
        )
    for s in naukri_stats:
        lines.append(
            f"| Naukri | `{s['file_path']}` | {format_size(s['size_bytes'])} | {s['total_records']:,} | {s['snapshot_date']} | {s['license']} |"
        )

    lines.extend(["", "## 2. Source Details & Integrity Checksums", ""])
    for s in jobspiq_stats + naukri_stats:
        lines.extend([
            f"### `{s['file_name']}`",
            f"- **Local Path:** `{s['file_path']}`",
            f"- **Source URL:** {s['source_url']}",
            f"- **Licence:** {s['license']}",
            f"- **Required Attribution:** `{s['attribution']}`",
            f"- **Download Date:** {s['download_date']}",
            f"- **Snapshot / Collection Date:** {s['snapshot_date']}",
            f"- **File Size:** {format_size(s['size_bytes'])}",
            f"- **SHA-256:** `{s['sha256']}`",
            f"- **Valid Records:** {s['total_records']:,}",
            "",
        ])

    lines.extend([
        "## 3. Cross-File Notes",
        f"- Overlapping `jobId` values across `naukri_software_engineer.jsonl` and `naukri_data_scientist.jsonl`: **{cross_dups:,}** (to be deduplicated in Phase 3).",
        "- All raw files were saved directly to `data/raw/` and have not been modified.",
        "",
    ])

    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


def write_quality_report(jobspiq_stats: list[dict[str, Any]], naukri_stats: list[dict[str, Any]], cross_dups: int) -> Path:
    """Generate reports/data_quality_report.md."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORTS_DIR / "data_quality_report.md"

    lines = [
        "# Data Quality & Schema Validation Report — JobLens (Phase 2)",
        "",
        f"**Generated:** {datetime.now(tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
        "",
        "## 1. Jobspiq CSV Validation",
        "",
    ]

    for s in jobspiq_stats:
        lines.extend([
            f"### `{s['file_name']}`",
            f"- **Total Records:** {s['total_records']:,}",
            f"- **Expected Columns Match:** `{s['expected_columns_match']}`",
            f"- **Duplicate Rows:** {s['duplicate_count']:,}",
            f"- **Invalid Records:** {s['invalid_records']:,}",
            "",
            "| Column | Inferred Type | Missing Values |",
            "|---|---|---|",
        ])
        for col in s["columns"]:
            lines.append(f"| `{col}` | {s['dtypes'][col]} | {s['missing_counts'][col]:,} |")
        lines.append("")

    lines.extend(["## 2. Naukri JSONL Streaming Validation", ""])
    for s in naukri_stats:
        lines.extend([
            f"### `{s['file_name']}`",
            f"- **Total Lines Read:** {s['total_lines']:,}",
            f"- **Valid JSON Records:** {s['total_records']:,}",
            f"- **Invalid / Malformed Records:** {len(s['invalid_records']):,}",
            f"- **Duplicate `jobId` Within File:** {s['duplicate_count']:,}",
            f"- **Missing `jobId`:** {s['missing_job_id']:,}",
            f"- **Empty `title`:** {s['empty_titles']:,}",
            f"- **Missing `tagsAndSkills`:** {s['missing_skills']:,}",
            f"- **Missing `jdURL`:** {s['missing_urls']:,}",
            f"- **Salary Breakdown:** Disclosed string/value = {s['salary_disclosed']:,} | `'Not disclosed'` / N/A = {s['salary_not_disclosed']:,} | Missing/Null = {s['salary_missing_or_null']:,} | Literal `0` = {s['salary_zero_literal']:,}",
            f"- **Date Parsing (`createdDate`):** Valid = {s['valid_dates']:,} ({s['snapshot_date']}) | Invalid = {s['invalid_dates']:,}",
            "",
        ])
        if s["invalid_records"]:
            lines.append("**Malformed Record Reasons (first 10):**")
            for item in s["invalid_records"][:10]:
                lines.append(f"- Line {item['line']}: {item['reason']}")
            lines.append("")

        lines.extend([
            "| JSON Field | Observed Python Types | Records Present | Missing / Empty / Absent |",
            "|---|---|---|---|",
        ])
        for field in s["fields"]:
            lines.append(
                f"| `{field}` | `{s['dtypes'][field]}` | {s['field_presence'][field]:,} | {s['missing_counts'][field]:,} |"
            )
        lines.append("")

    lines.extend([
        "## 3. Cross-File Duplicate Check (Naukri)",
        f"- **Overlapping `jobId` across Software Engineer & Data Scientist files:** {cross_dups:,}",
        "",
        "## 4. Key Phase 3 Cleaning Actions Identified",
        "1. Deduplicate Naukri records across both JSONL files using `jobId` (preserving first occurrence or merging role tags).",
        "2. Handle optional schema fields such as `internshipTags` gracefully when normalizing records.",
        "3. Strip HTML tags (`<br>`, `<p>`, etc.) from `jobDescription` before Regex skill extraction.",
        "4. Parse and standardize `location` (split multi-city strings, normalize Bengaluru/Bangalore, etc.) and `experience` ranges.",
        "5. Keep `salary` strings untouched when `'Not disclosed'` or missing (never coerce to `0`).",
        "",
    ])

    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


def run_acquisition(force: bool = False) -> None:
    """Download all Phase 2 datasets and generate acquisition + quality reports."""
    print("Downloading & validating Jobspiq snapshot:", JOBSPIQ_SNAPSHOT)
    jobspiq_stats = []
    for fname, meta in JOBSPIQ_FILES.items():
        dest = RAW_JOBSPIQ_DIR / fname
        downloaded, dl_time = download_file(meta["url"], dest, force=force)
        status = "Downloaded" if downloaded else "Verified existing"
        print(f"  [{status}] {dest.relative_to(PROJECT_ROOT)}")
        jobspiq_stats.append(validate_jobspiq_csv(dest, meta["expected_cols"], meta["url"], dl_time))

    print("Downloading & streaming Naukri JSONL files:")
    naukri_stats = []
    job_id_sets: list[set[str]] = []
    for fname, url in NAUKRI_FILES.items():
        dest = RAW_NAUKRI_DIR / fname
        downloaded, dl_time = download_file(url, dest, force=force)
        status = "Downloaded" if downloaded else "Verified existing"
        print(f"  [{status}] {dest.relative_to(PROJECT_ROOT)} ({format_size(dest.stat().st_size)})")
        stats, jids = validate_naukri_jsonl(dest, url, dl_time)
        naukri_stats.append(stats)
        job_id_sets.append(jids)

    cross_dups = len(job_id_sets[0].intersection(job_id_sets[1])) if len(job_id_sets) == 2 else 0

    acq_report = write_acquisition_report(jobspiq_stats, naukri_stats, cross_dups)
    qual_report = write_quality_report(jobspiq_stats, naukri_stats, cross_dups)
    print("Generated:", acq_report.relative_to(PROJECT_ROOT))
    print("Generated:", qual_report.relative_to(PROJECT_ROOT))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="JobLens Phase 2 Data Acquisition & Validation")
    parser.add_argument("--force", action="store_true", help="Re-download raw files even if present")
    args = parser.parse_args()
    run_acquisition(force=args.force)
