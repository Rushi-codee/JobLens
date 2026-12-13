"""Phase 3 Data Cleaning, Deduplication, and Skill Extraction Pipeline for JobLens.

Streams raw Naukri JSONL files from data/raw/naukri/ without modifying them,
cleans and standardizes fields, performs two-stage deduplication on jobId,
extracts canonical technical skills via SkillExtractor, preserves Jobspiq
aggregate datasets separately, and writes processed outputs + reports.
"""

from __future__ import annotations

import csv
import html
import json
import logging
import re
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.skill_extractor import SkillExtractor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("joblens.data_cleaner")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_NAUKRI_DIR = PROJECT_ROOT / "data" / "raw" / "naukri"
RAW_JOBSPIQ_DIR = PROJECT_ROOT / "data" / "raw" / "jobspiq"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"

_HTML_BREAK_RE = re.compile(r"</?(?:br|p|div|li|tr|h[1-6])\b[^>]*>", re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_MULTI_WS_RE = re.compile(r"\s+")
_EXP_RANGE_RE = re.compile(r"(\d+)\s*(?:-|to)\s*(\d+)\s*(?:yrs?|years?)?", re.IGNORECASE)
_EXP_SINGLE_RE = re.compile(r"(\d+)\s*\+?\s*(?:yrs?|years?)", re.IGNORECASE)
_SAL_LPA_RANGE_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)\s*(?:lacs?|lakhs?|lpa)\b",
    re.IGNORECASE,
)

# Canonical city -> (standard_city, state) mapping for major Indian tech hubs
CITY_STATE_MAP: dict[str, tuple[str, str]] = {
    "bengaluru": ("Bengaluru", "Karnataka"),
    "bangalore": ("Bengaluru", "Karnataka"),
    "bengaluru/bangalore": ("Bengaluru", "Karnataka"),
    "hyderabad": ("Hyderabad", "Telangana"),
    "hyderabad/secunderabad": ("Hyderabad", "Telangana"),
    "secunderabad": ("Hyderabad", "Telangana"),
    "pune": ("Pune", "Maharashtra"),
    "mumbai": ("Mumbai", "Maharashtra"),
    "navi mumbai": ("Navi Mumbai", "Maharashtra"),
    "thane": ("Thane", "Maharashtra"),
    "chennai": ("Chennai", "Tamil Nadu"),
    "gurugram": ("Gurugram", "Haryana"),
    "gurgaon": ("Gurugram", "Haryana"),
    "noida": ("Noida", "Uttar Pradesh"),
    "greater noida": ("Greater Noida", "Uttar Pradesh"),
    "delhi": ("Delhi", "Delhi"),
    "new delhi": ("Delhi", "Delhi"),
    "delhi / ncr": ("Delhi NCR", "Delhi NCR"),
    "delhi/ncr": ("Delhi NCR", "Delhi NCR"),
    "ncr": ("Delhi NCR", "Delhi NCR"),
    "faridabad": ("Faridabad", "Haryana"),
    "ghaziabad": ("Ghaziabad", "Uttar Pradesh"),
    "kolkata": ("Kolkata", "West Bengal"),
    "calcutta": ("Kolkata", "West Bengal"),
    "ahmedabad": ("Ahmedabad", "Gujarat"),
    "gandhinagar": ("Gandhinagar", "Gujarat"),
    "jaipur": ("Jaipur", "Rajasthan"),
    "chandigarh": ("Chandigarh", "Chandigarh"),
    "mohali": ("Mohali", "Punjab"),
    "kochi": ("Kochi", "Kerala"),
    "cochin": ("Kochi", "Kerala"),
    "thiruvananthapuram": ("Thiruvananthapuram", "Kerala"),
    "trivandrum": ("Thiruvananthapuram", "Kerala"),
    "coimbatore": ("Coimbatore", "Tamil Nadu"),
    "indore": ("Indore", "Madhya Pradesh"),
    "nagpur": ("Nagpur", "Maharashtra"),
    "bhubaneswar": ("Bhubaneswar", "Odisha"),
    "vadodara": ("Vadodara", "Gujarat"),
    "surat": ("Surat", "Gujarat"),
    "lucknow": ("Lucknow", "Uttar Pradesh"),
    "visakhapatnam": ("Visakhapatnam", "Andhra Pradesh"),
    "vizag": ("Visakhapatnam", "Andhra Pradesh"),
    "mysuru": ("Mysuru", "Karnataka"),
    "mysore": ("Mysuru", "Karnataka"),
}


def clean_html(text: str | None) -> str:
    """Strip HTML markup, unescape entities, and normalize whitespace."""
    if not text or not isinstance(text, str):
        return ""
    unescaped = html.unescape(text)
    with_breaks = _HTML_BREAK_RE.sub(" ", unescaped)
    no_tags = _HTML_TAG_RE.sub(" ", with_breaks)
    return _MULTI_WS_RE.sub(" ", no_tags).strip()


def normalize_text(val: Any) -> str | None:
    """Normalize string values; convert empty or null-like markers to None."""
    if val is None:
        return None
    if not isinstance(val, str):
        val = str(val)
    cleaned = _MULTI_WS_RE.sub(" ", val).strip()
    if not cleaned or cleaned.lower() in {"null", "none", "nan"}:
        return None
    return cleaned


def parse_date(val: Any) -> tuple[str | None, str]:
    """Parse Naukri createdDate. Treats 1970-01-01 epoch sentinel as unknown."""
    text = normalize_text(val)
    if not text:
        return None, "missing"
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            dt = datetime.strptime(text, fmt)
            if dt.year == 1970 and dt.month == 1 and dt.day == 1:
                return None, "unknown_epoch_sentinel"
            return dt.strftime("%Y-%m-%d"), "valid"
        except ValueError:
            continue
    return None, "invalid"


def parse_salary(val: Any) -> dict[str, Any]:
    """Validate salary without ever converting missing/'Not disclosed' to 0."""
    text = normalize_text(val)
    if not text:
        return {
            "salary_raw": None,
            "salary_disclosed": False,
            "salary_min_lpa": None,
            "salary_max_lpa": None,
        }
    lowered = text.lower()
    if lowered in {"not disclosed", "na", "n/a", "unpaid"} or "not disclosed" in lowered:
        return {
            "salary_raw": text,
            "salary_disclosed": False,
            "salary_min_lpa": None,
            "salary_max_lpa": None,
        }
    m = _SAL_LPA_RANGE_RE.search(text)
    if m:
        low, high = float(m.group(1)), float(m.group(2))
        if low <= high:
            return {
                "salary_raw": text,
                "salary_disclosed": True,
                "salary_min_lpa": low,
                "salary_max_lpa": high,
            }
    return {
        "salary_raw": text,
        "salary_disclosed": True,
        "salary_min_lpa": None,
        "salary_max_lpa": None,
    }


def parse_experience(val: Any) -> tuple[int | None, int | None, str]:
    """Parse experience string into (min_years, max_years, experience_level)."""
    text = normalize_text(val)
    if not text:
        return None, None, "Not Specified"
    m = _EXP_RANGE_RE.search(text)
    if m:
        min_y, max_y = int(m.group(1)), int(m.group(2))
    else:
        s = _EXP_SINGLE_RE.search(text)
        if not s:
            return None, None, "Not Specified"
        min_y = int(s.group(1))
        max_y = min_y

    if min_y <= 1 and max_y <= 2:
        level = "Fresher (0-2 yrs)"
    elif min_y <= 3:
        level = "Junior (1-3 yrs)"
    elif min_y <= 6:
        level = "Mid-Level (3-6 yrs)"
    else:
        level = "Senior (6+ yrs)"
    return min_y, max_y, level


def standardize_location(location_raw: str | None, title_raw: str | None = None) -> dict[str, Any]:
    """Standardize primary city, state, and work arrangement from raw location."""
    loc = normalize_text(location_raw)
    title_lower = (title_raw or "").lower()
    loc_lower = (loc or "").lower()

    is_remote = "remote" in loc_lower or "work from home" in loc_lower or "wfh" in loc_lower or "remote" in title_lower
    if "hybrid" in loc_lower or "hybrid" in title_lower:
        work_arrangement = "Hybrid"
    elif is_remote:
        work_arrangement = "Remote"
    elif loc:
        work_arrangement = "Onsite"
    else:
        work_arrangement = "Not Specified"

    if not loc:
        return {
            "city": "Not Specified",
            "state": "Not Specified",
            "is_remote": is_remote,
            "work_arrangement": work_arrangement,
        }

    # Split multi-location strings on comma or semicolon and inspect tokens
    tokens = [t.strip() for t in re.split(r"[,;]+", loc) if t.strip()]
    for tok in tokens:
        # Remove parenthetical notes like "Bengaluru(Whitefield)"
        base = re.sub(r"\([^)]*\)", "", tok).strip().lower()
        if base in CITY_STATE_MAP:
            city, state = CITY_STATE_MAP[base]
            return {
                "city": city,
                "state": state,
                "is_remote": is_remote,
                "work_arrangement": work_arrangement,
            }
        # Handle slash-separated city names if not in direct map
        for part in [p.strip() for p in base.split("/") if p.strip()]:
            if part in CITY_STATE_MAP:
                city, state = CITY_STATE_MAP[part]
                return {
                    "city": city,
                    "state": state,
                    "is_remote": is_remote,
                    "work_arrangement": work_arrangement,
                }

    first_city = re.sub(r"\([^)]*\)", "", tokens[0]).strip() if tokens else loc
    if first_city.lower() in {"remote", "work from home", "wfh", "pan india"}:
        return {
            "city": "Remote / Pan India" if "pan" not in first_city.lower() else "Pan India",
            "state": "Remote / Pan India",
            "is_remote": True,
            "work_arrangement": "Remote" if work_arrangement == "Onsite" else work_arrangement,
        }

    return {
        "city": first_city.title(),
        "state": "Other / Unmapped",
        "is_remote": is_remote,
        "work_arrangement": work_arrangement,
    }


def categorize_role(title_clean: str | None) -> str:
    """Assign a broad, readable role category from cleaned job title."""
    t = (title_clean or "").lower()
    if any(k in t for k in ("intern", "trainee", "apprentice")):
        return "Intern / Trainee"
    if any(k in t for k in ("data scientist", "data science")):
        return "Data Scientist"
    if any(k in t for k in ("machine learning", "ml engineer", "ai engineer", "deep learning", "nlp", "computer vision", "generative ai", "llm")):
        return "ML / AI Engineer"
    if any(k in t for k in ("data analyst", "business analyst", "analytics", "bi developer", "power bi", "tableau")):
        return "Data & Business Analyst"
    if any(k in t for k in ("data engineer", "etl", "big data", "spark")):
        return "Data Engineer"
    if any(k in t for k in ("devops", "sre", "site reliability", "cloud engineer", "platform engineer", "aws", "azure", "kubernetes")):
        return "DevOps & Cloud Engineer"
    if any(k in t for k in ("qa", "quality assurance", "test engineer", "sdet", "automation test", "manual test")):
        return "QA & Test Engineer"
    if any(k in t for k in ("full stack", "fullstack", "full-stack")):
        return "Full Stack Developer"
    if any(k in t for k in ("frontend", "front-end", "front end", "react", "angular", "ui developer")):
        return "Frontend Developer"
    if any(k in t for k in ("backend", "back-end", "back end")):
        return "Backend Developer"
    if any(k in t for k in ("software", "developer", "engineer", "programmer", "sde", "java", "python", ".net")):
        return "Software Engineer"
    return "Other Tech Role"


def infer_employment_type(job_type: Any, internship_tags: Any, title_clean: str | None) -> str:
    """Infer employment type safely across optional schema fields."""
    if isinstance(internship_tags, list) and len(internship_tags) > 0:
        return "Internship"
    t = (title_clean or "").lower()
    jt = (normalize_text(job_type) or "").lower()
    if "intern" in t or "intern" in jt:
        return "Internship"
    if any(k in jt for k in ("contract", "freelance", "temporary")):
        return "Contract"
    if "part" in jt:
        return "Part Time"
    if "full" in jt or "permanent" in jt:
        return "Full Time"
    return "Full Time" if "job" in jt else "Not Specified"


def validate_url(url: Any) -> tuple[str | None, bool]:
    """Validate HTTP/HTTPS URL format."""
    text = normalize_text(url)
    if not text:
        return None, False
    is_valid = text.startswith("http://") or text.startswith("https://")
    return text, is_valid


def clean_naukri_record(raw: dict[str, Any], source_category: str) -> dict[str, Any]:
    """Clean and normalize a single raw Naukri JSON record."""
    job_id = normalize_text(raw.get("jobId"))
    title_raw = normalize_text(raw.get("title"))
    company_raw = normalize_text(raw.get("companyName"))
    location_raw = normalize_text(raw.get("location"))
    experience_raw = normalize_text(raw.get("experience"))
    tags_and_skills = normalize_text(raw.get("tagsAndSkills"))
    desc_clean = clean_html(raw.get("jobDescription"))
    posted_date, date_status = parse_date(raw.get("createdDate"))
    sal_info = parse_salary(raw.get("salary"))
    min_exp, max_exp, exp_level = parse_experience(experience_raw)
    loc_info = standardize_location(location_raw, title_raw)
    source_url, url_valid = validate_url(raw.get("jdURL"))
    emp_type = infer_employment_type(raw.get("jobType"), raw.get("internshipTags"), title_raw)

    return {
        "job_id": job_id,
        "source_categories": source_category,
        "title_raw": title_raw,
        "title_clean": title_raw,
        "role_category": categorize_role(title_raw),
        "company_raw": company_raw,
        "company_clean": company_raw,
        "location_raw": location_raw,
        "city": loc_info["city"],
        "state": loc_info["state"],
        "is_remote": loc_info["is_remote"],
        "work_arrangement": loc_info["work_arrangement"],
        "experience_raw": experience_raw,
        "min_exp_years": min_exp,
        "max_exp_years": max_exp,
        "experience_level": exp_level,
        "salary_raw": sal_info["salary_raw"],
        "salary_disclosed": sal_info["salary_disclosed"],
        "salary_min_lpa": sal_info["salary_min_lpa"],
        "salary_max_lpa": sal_info["salary_max_lpa"],
        "currency": normalize_text(raw.get("currency")),
        "employment_type": emp_type,
        "tags_and_skills": tags_and_skills,
        "description_clean": desc_clean,
        "source_url": source_url,
        "url_valid": url_valid,
        "posted_date": posted_date,
        "date_status": date_status,
        "mode": normalize_text(raw.get("mode")),
        "board": normalize_text(raw.get("board")),
    }


def _record_completeness_score(rec: dict[str, Any]) -> tuple[int, int, int, int]:
    """Deterministic score for resolving conflicting cross-file duplicate jobIds."""
    core_keys = (
        "title_clean",
        "company_clean",
        "location_raw",
        "experience_raw",
        "tags_and_skills",
        "source_url",
    )
    non_empty = sum(1 for k in core_keys if rec.get(k))
    desc_len = len(rec.get("description_clean") or "")
    has_valid_date = 1 if rec.get("date_status") == "valid" else 0
    se_priority = 1 if "software_engineer" in rec.get("source_categories", "") else 0
    return (non_empty, desc_len, has_valid_date, se_priority)


def _records_conflict(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Return True if two records with the same jobId differ on core fields."""
    compare_fields = (
        "title_raw",
        "company_raw",
        "location_raw",
        "salary_raw",
        "posted_date",
        "tags_and_skills",
        "description_clean",
    )
    return any(a.get(f) != b.get(f) for f in compare_fields)


def stream_and_clean_file(
    jsonl_path: Path, source_category: str
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Stage 1: Stream a single JSONL file, clean records, and deduplicate internally."""
    records_by_id: dict[str, dict[str, Any]] = {}
    total_raw = 0
    malformed = 0
    missing_job_id = 0
    internal_dups = 0

    with jsonl_path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            stripped = line.strip()
            if not stripped:
                continue
            total_raw += 1
            try:
                raw_obj = json.loads(stripped)
            except json.JSONDecodeError:
                malformed += 1
                continue
            if not isinstance(raw_obj, dict):
                malformed += 1
                continue

            cleaned = clean_naukri_record(raw_obj, source_category)
            jid = cleaned["job_id"]
            if not jid:
                missing_job_id += 1
                continue

            if jid in records_by_id:
                internal_dups += 1
                continue
            records_by_id[jid] = cleaned

    stats = {
        "file": jsonl_path.name,
        "source_category": source_category,
        "raw_records": total_raw,
        "malformed_records": malformed,
        "missing_job_id": missing_job_id,
        "internal_duplicates_removed": internal_dups,
        "unique_after_stage1": len(records_by_id),
    }
    logger.info("Stage 1 [%s]: raw=%d, internal_dups=%d, unique=%d", source_category, total_raw, internal_dups, len(records_by_id))
    return records_by_id, stats


def merge_cross_file_records(
    se_records: dict[str, dict[str, Any]],
    ds_records: dict[str, dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Stage 2: Merge Software Engineer and Data Scientist records, resolving cross-file duplicates."""
    merged = dict(se_records)
    cross_dups = 0
    cross_conflicts = 0
    resolved_prefer_se = 0
    resolved_prefer_ds = 0

    for jid, ds_rec in ds_records.items():
        if jid not in merged:
            merged[jid] = ds_rec
            continue

        cross_dups += 1
        se_rec = merged[jid]
        if _records_conflict(se_rec, ds_rec):
            cross_conflicts += 1
            if _record_completeness_score(ds_rec) > _record_completeness_score(se_rec):
                winner = dict(ds_rec)
                resolved_prefer_ds += 1
            else:
                winner = dict(se_rec)
                resolved_prefer_se += 1
        else:
            winner = dict(se_rec)

        winner["source_categories"] = "software_engineer;data_scientist"
        merged[jid] = winner

    stats = {
        "cross_file_duplicates": cross_dups,
        "conflicting_records": cross_conflicts,
        "identical_cross_file_records": cross_dups - cross_conflicts,
        "resolved_prefer_software_engineer": resolved_prefer_se,
        "resolved_prefer_data_scientist": resolved_prefer_ds,
        "resolution_rule": (
            "Deterministic completeness score: (non_empty_core_fields, description_length, "
            "valid_date_flag, software_engineer_tiebreak). Preserves source_categories='software_engineer;data_scientist'."
        ),
        "final_unique_records": len(merged),
    }
    logger.info("Stage 2 cross-file merge: overlap=%d, conflicts=%d, final_unique=%d", cross_dups, cross_conflicts, len(merged))
    return merged, stats


def copy_jobspiq_processed() -> dict[str, int]:
    """Copy Jobspiq snapshot CSVs to data/processed/ without merging with Naukri."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    mapping = {
        "skills-demand-india.csv": "jobspiq_skills_demand.csv",
        "tech-salaries-stated-india.csv": "jobspiq_salary_benchmarks.csv",
    }
    for src_name, dst_name in mapping.items():
        src = RAW_JOBSPIQ_DIR / src_name
        dst = PROCESSED_DIR / dst_name
        shutil.copy2(src, dst)
        with dst.open("r", encoding="utf-8", newline="") as f:
            counts[dst_name] = sum(1 for _ in csv.DictReader(f))
    return counts


def run_phase3_pipeline() -> dict[str, Any]:
    """Execute the full Phase 3 cleaning, deduplication, skill extraction, and reporting pipeline."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    se_path = RAW_NAUKRI_DIR / "naukri_software_engineer.jsonl"
    ds_path = RAW_NAUKRI_DIR / "naukri_data_scientist.jsonl"

    se_records, se_stage1 = stream_and_clean_file(se_path, "software_engineer")
    ds_records, ds_stage1 = stream_and_clean_file(ds_path, "data_scientist")
    merged_jobs, stage2_stats = merge_cross_file_records(se_records, ds_records)

    extractor = SkillExtractor()

    jobs_csv_path = PROCESSED_DIR / "naukri_jobs_cleaned.csv"
    skills_csv_path = PROCESSED_DIR / "naukri_job_skills.csv"

    job_fieldnames = [
        "job_id",
        "source_categories",
        "title_raw",
        "title_clean",
        "role_category",
        "company_raw",
        "company_clean",
        "location_raw",
        "city",
        "state",
        "is_remote",
        "work_arrangement",
        "experience_raw",
        "min_exp_years",
        "max_exp_years",
        "experience_level",
        "salary_raw",
        "salary_disclosed",
        "salary_min_lpa",
        "salary_max_lpa",
        "currency",
        "employment_type",
        "tags_and_skills",
        "description_clean",
        "source_url",
        "url_valid",
        "posted_date",
        "date_status",
        "mode",
        "board",
    ]
    skill_fieldnames = ["job_id", "skill_name", "category", "matched_in", "evidence"]

    # Quality & skill counters
    missing_after: Counter[str] = Counter()
    date_status_counts: Counter[str] = Counter()
    salary_disclosed_count = 0
    jobs_with_skills = 0
    total_skill_mentions = 0
    skill_freq: Counter[str] = Counter()
    skill_source_counts: Counter[str] = Counter()
    sample_extractions: list[dict[str, Any]] = []
    valid_dates: list[str] = []

    with (
        jobs_csv_path.open("w", encoding="utf-8", newline="") as jf,
        skills_csv_path.open("w", encoding="utf-8", newline="") as sf,
    ):
        j_writer = csv.DictWriter(jf, fieldnames=job_fieldnames)
        s_writer = csv.DictWriter(sf, fieldnames=skill_fieldnames)
        j_writer.writeheader()
        s_writer.writeheader()

        for jid, rec in merged_jobs.items():
            j_writer.writerow(rec)

            for col in ("title_clean", "company_clean", "location_raw", "experience_raw", "tags_and_skills", "description_clean", "posted_date"):
                if not rec.get(col):
                    missing_after[col] += 1

            date_status_counts[rec["date_status"]] += 1
            if rec["posted_date"]:
                valid_dates.append(rec["posted_date"])
            if rec["salary_disclosed"]:
                salary_disclosed_count += 1

            matches = extractor.extract(rec["tags_and_skills"], rec["description_clean"])
            if matches:
                jobs_with_skills += 1
            for m in matches:
                s_writer.writerow(
                    {
                        "job_id": jid,
                        "skill_name": m.canonical_skill,
                        "category": m.category,
                        "matched_in": m.matched_in,
                        "evidence": m.evidence,
                    }
                )
                skill_freq[m.canonical_skill] += 1
                skill_source_counts[m.matched_in] += 1
                total_skill_mentions += 1

            if len(sample_extractions) < 5 and len(matches) >= 3:
                sample_extractions.append(
                    {
                        "job_id": jid,
                        "title": rec["title_clean"],
                        "tags_and_skills": rec["tags_and_skills"],
                        "extracted_skills": [
                            {"skill": m.canonical_skill, "matched_in": m.matched_in, "evidence": m.evidence}
                            for m in matches[:6]
                        ],
                    }
                )

    jobspiq_counts = copy_jobspiq_processed()

    total_unique = len(merged_jobs)
    duplicate_summary = {
        "stage1_files": [se_stage1, ds_stage1],
        "stage2_merge": stage2_stats,
        "reconciliation_check": (
            se_stage1["raw_records"]
            + ds_stage1["raw_records"]
            - se_stage1["internal_duplicates_removed"]
            - ds_stage1["internal_duplicates_removed"]
            - stage2_stats["cross_file_duplicates"]
            == total_unique
        ),
    }

    data_quality_summary = {
        "generated_utc": datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "total_unique_jobs": total_unique,
        "date_status_counts": dict(date_status_counts),
        "valid_date_range": f"{min(valid_dates)} to {max(valid_dates)}" if valid_dates else "N/A",
        "salary_disclosed_jobs": salary_disclosed_count,
        "salary_undisclosed_jobs": total_unique - salary_disclosed_count,
        "missing_after_cleaning": dict(missing_after),
        "jobspiq_separate_records": jobspiq_counts,
    }

    skill_extraction_summary = {
        "total_jobs_processed": total_unique,
        "jobs_with_extracted_skills": jobs_with_skills,
        "extraction_coverage_pct": round((jobs_with_skills / total_unique) * 100, 2) if total_unique else 0.0,
        "total_skill_edges": total_skill_mentions,
        "unique_canonical_skills_observed": len(skill_freq),
        "taxonomy_skill_count": len(extractor.skills_meta),
        "match_source_breakdown": dict(skill_source_counts),
        "top_25_skills": [{"skill": k, "count": v, "pct_of_jobs": round((v / total_unique) * 100, 2)} for k, v in skill_freq.most_common(25)],
        "sample_extractions": sample_extractions,
    }

    (PROCESSED_DIR / "duplicate_summary.json").write_text(json.dumps(duplicate_summary, indent=2), encoding="utf-8")
    (PROCESSED_DIR / "data_quality_summary.json").write_text(json.dumps(data_quality_summary, indent=2), encoding="utf-8")
    (PROCESSED_DIR / "skill_extraction_summary.json").write_text(json.dumps(skill_extraction_summary, indent=2), encoding="utf-8")

    _write_cleaning_report(duplicate_summary, data_quality_summary)
    _write_skill_report(skill_extraction_summary)

    logger.info("Phase 3 pipeline complete. Unique jobs=%d, Skill edges=%d", total_unique, total_skill_mentions)
    return {
        "duplicate_summary": duplicate_summary,
        "data_quality_summary": data_quality_summary,
        "skill_extraction_summary": skill_extraction_summary,
    }


def _write_cleaning_report(dup: dict[str, Any], qual: dict[str, Any]) -> None:
    se, ds = dup["stage1_files"]
    m = dup["stage2_merge"]
    total_raw = se["raw_records"] + ds["raw_records"]
    lines = [
        "# Data Cleaning & Deduplication Report — JobLens (Phase 3)",
        "",
        f"**Generated:** {qual['generated_utc']}",
        "",
        "## 1. Input & Output Record Counts",
        f"- **Raw Software Engineer Records:** {se['raw_records']:,} (Internal duplicates removed: {se['internal_duplicates_removed']:,} → Stage 1 unique: {se['unique_after_stage1']:,})",
        f"- **Raw Data Scientist Records:** {ds['raw_records']:,} (Internal duplicates removed: {ds['internal_duplicates_removed']:,} → Stage 1 unique: {ds['unique_after_stage1']:,})",
        f"- **Total Raw Records Read:** {total_raw:,}",
        f"- **Cross-File Duplicate `jobId`s:** {m['cross_file_duplicates']:,} (Identical: {m['identical_cross_file_records']:,}, Conflicting: {m['conflicting_records']:,})",
        f"- **Final Unique Cleaned Jobs:** {m['final_unique_records']:,}",
        f"- **Reconciliation Check Passed:** `{dup['reconciliation_check']}`",
        "",
        "## 2. Duplicate Resolution Rule",
        f"- {m['resolution_rule']}",
        f"- Conflicting records resolved preferring Software Engineer record: {m['resolved_prefer_software_engineer']:,}",
        f"- Conflicting records resolved preferring Data Scientist record: {m['resolved_prefer_data_scientist']:,}",
        "",
        "## 3. Data Quality & Validation Summary (Post-Deduplication)",
        f"- **Valid Posted Dates:** {qual['date_status_counts'].get('valid', 0):,} ({qual['valid_date_range']})",
        f"- **Unknown Epoch Sentinel Dates (`1970-01-01` → `NULL`):** {qual['date_status_counts'].get('unknown_epoch_sentinel', 0):,}",
        f"- **Disclosed Salaries:** {qual['salary_disclosed_jobs']:,} | **Undisclosed (`Not disclosed` → `NULL`, never `0`):** {qual['salary_undisclosed_jobs']:,}",
        f"- **Missing `tags_and_skills`:** {qual['missing_after_cleaning'].get('tags_and_skills', 0):,}",
        f"- **Missing `description_clean`:** {qual['missing_after_cleaning'].get('description_clean', 0):,}",
        f"- **Missing `location_raw`:** {qual['missing_after_cleaning'].get('location_raw', 0):,}",
        f"- **Missing `experience_raw`:** {qual['missing_after_cleaning'].get('experience_raw', 0):,}",
        "",
        "## 4. Analytical Separation Verification",
        f"- Jobspiq `2026-12-01` aggregate tables remain separate in `data/processed/jobspiq_skills_demand.csv` ({qual['jobspiq_separate_records']['jobspiq_skills_demand.csv']} rows) and `data/processed/jobspiq_salary_benchmarks.csv` ({qual['jobspiq_separate_records']['jobspiq_salary_benchmarks.csv']} rows).",
        "- All files in `data/raw/` remain untouched.",
        "",
    ]
    (REPORTS_DIR / "data_cleaning_report.md").write_text("\n".join(lines), encoding="utf-8")


def _write_skill_report(skill_sum: dict[str, Any]) -> None:
    lines = [
        "# Skill Extraction Report — JobLens (Phase 3)",
        "",
        f"- **Total Unique Jobs Processed:** {skill_sum['total_jobs_processed']:,}",
        f"- **Jobs with >= 1 Extracted Skill:** {skill_sum['jobs_with_extracted_skills']:,} ({skill_sum['extraction_coverage_pct']}%)",
        f"- **Total Deduplicated Job-Skill Edges:** {skill_sum['total_skill_edges']:,}",
        f"- **Unique Canonical Skills Observed:** {skill_sum['unique_canonical_skills_observed']} / {skill_sum['taxonomy_skill_count']} in taxonomy",
        "",
        "## Match Source Breakdown",
        f"- `tagsAndSkills+jobDescription`: {skill_sum['match_source_breakdown'].get('tagsAndSkills+jobDescription', 0):,}",
        f"- `tagsAndSkills` only: {skill_sum['match_source_breakdown'].get('tagsAndSkills', 0):,}",
        f"- `jobDescription` only: {skill_sum['match_source_breakdown'].get('jobDescription', 0):,}",
        "",
        "## Top 25 Most Frequently Observed Skills (Naukri Historical Snapshot)",
        "",
        "| Rank | Skill | Job Postings | % of Unique Jobs |",
        "|---|---|---|---|",
    ]
    for idx, item in enumerate(skill_sum["top_25_skills"], 1):
        lines.append(f"| {idx} | {item['skill']} | {item['count']:,} | {item['pct_of_jobs']}% |")

    lines.extend(["", "## Sample Traceable Extractions", ""])
    for ex in skill_sum["sample_extractions"]:
        lines.append(f"- **Job `{ex['job_id']}` ({ex['title']})** — Tags: `{ex['tags_and_skills']}`")
        for s in ex["extracted_skills"]:
            lines.append(f"  - `{s['skill']}` ({s['matched_in']}: `{s['evidence']}`)")

    lines.extend([
        "",
        "## Safeguards & Known Limitations",
        "- Word/symbol boundaries (`(?<![A-Za-z0-9_+#.])...(?![A-Za-z0-9_+#.])`) prevent substring false positives (e.g. `Java` inside `JavaScript`).",
        "- Short skills (`R`, `C`, `Go`, `AI`) require case-sensitive / context-checked matching in prose or exact token matching in `tagsAndSkills`.",
        "- Extraction is limited to the configured taxonomy in `data/skill_taxonomy.json` and measures *mentioned* skills, not verified hiring requirements.",
        "",
    ])
    (REPORTS_DIR / "skill_extraction_report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run_phase3_pipeline()
