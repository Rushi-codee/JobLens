"""Unit tests for src/data_cleaner.py (Phase 3)."""

from pathlib import Path
import json

from src.data_cleaner import (
    clean_html,
    clean_naukri_record,
    merge_cross_file_records,
    normalize_text,
    parse_date,
    parse_experience,
    parse_salary,
    standardize_location,
    stream_and_clean_file,
)


def test_clean_html_strips_tags_and_entities():
    raw = "<p>Build <b>REST&nbsp;APIs</b> &amp; microservices.<br><br>Python required.</p>"
    assert clean_html(raw) == "Build REST APIs & microservices. Python required."
    assert clean_html(None) == ""


def test_normalize_text_missing_values():
    assert normalize_text(None) is None
    assert normalize_text("   ") is None
    assert normalize_text("null") is None
    assert normalize_text("  Bengaluru  ") == "Bengaluru"


def test_parse_salary_never_treats_not_disclosed_as_zero():
    res1 = parse_salary("Not disclosed")
    assert res1["salary_disclosed"] is False
    assert res1["salary_min_lpa"] is None
    assert res1["salary_max_lpa"] is None

    res2 = parse_salary(None)
    assert res2["salary_disclosed"] is False
    assert res2["salary_min_lpa"] is None

    res3 = parse_salary("6-12 Lacs P.A.")
    assert res3["salary_disclosed"] is True
    assert res3["salary_min_lpa"] == 6.0
    assert res3["salary_max_lpa"] == 12.0


def test_parse_date_handles_epoch_sentinel_and_valid():
    d1, s1 = parse_date("1970-01-01 00:00:00")
    assert d1 is None
    assert s1 == "unknown_epoch_sentinel"

    d2, s2 = parse_date("2024-12-23 12:13:38")
    assert d2 == "2024-12-23"
    assert s2 == "valid"

    d3, s3 = parse_date("not-a-date")
    assert d3 is None
    assert s3 == "invalid"


def test_standardize_location_and_experience():
    loc = standardize_location("Bangalore/Bengaluru, Pune")
    assert loc["city"] == "Bengaluru"
    assert loc["state"] == "Karnataka"
    assert loc["work_arrangement"] == "Onsite"

    rem = standardize_location("Remote")
    assert rem["is_remote"] is True
    assert rem["work_arrangement"] == "Remote"

    min_e, max_e, lvl = parse_experience("0-2 Yrs")
    assert (min_e, max_e, lvl) == (0, 2, "Fresher (0-2 yrs)")


def test_optional_fields_and_schema_variation():
    raw = {
        "jobId": "101",
        "title": "Software Intern",
        "companyName": "Acme",
        "internshipTags": ["Summer"],
        "salary": "Not disclosed",
        "createdDate": "2024-12-01 10:00:00",
        "jdURL": "https://www.naukri.com/job-101",
    }
    cleaned = clean_naukri_record(raw, "software_engineer")
    assert cleaned["employment_type"] == "Internship"
    assert cleaned["tags_and_skills"] is None
    assert cleaned["description_clean"] == ""


def test_duplicate_detection_and_cross_file_resolution(tmp_path: Path):
    se_file = tmp_path / "se.jsonl"
    ds_file = tmp_path / "ds.jsonl"

    r1 = {"jobId": "1", "title": "SDE", "companyName": "A", "jobDescription": "<p>Python</p>", "salary": "Not disclosed", "createdDate": "2024-12-01"}
    r1_dup = {"jobId": "1", "title": "SDE", "companyName": "A", "jobDescription": "<p>Python</p>", "salary": "Not disclosed", "createdDate": "2024-12-01"}
    r2_se = {"jobId": "2", "title": "Engineer", "companyName": "B", "jobDescription": "Short", "salary": "Not disclosed", "createdDate": "2024-12-01"}
    r2_ds = {"jobId": "2", "title": "Data Scientist", "companyName": "B", "location": "Pune", "jobDescription": "Much longer description with Python and SQL", "salary": "Not disclosed", "createdDate": "2024-12-02"}

    se_file.write_text("\n".join([json.dumps(r1), json.dumps(r1_dup), json.dumps(r2_se), "{bad json"]), encoding="utf-8")
    ds_file.write_text(json.dumps(r2_ds) + "\n", encoding="utf-8")

    se_recs, se_stats = stream_and_clean_file(se_file, "software_engineer")
    ds_recs, ds_stats = stream_and_clean_file(ds_file, "data_scientist")

    assert se_stats["internal_duplicates_removed"] == 1
    assert se_stats["malformed_records"] == 1
    assert ds_stats["unique_after_stage1"] == 1

    merged, merge_stats = merge_cross_file_records(se_recs, ds_recs)
    assert merge_stats["cross_file_duplicates"] == 1
    assert merge_stats["conflicting_records"] == 1
    assert merge_stats["resolved_prefer_data_scientist"] == 1
    assert merged["2"]["source_categories"] == "software_engineer;data_scientist"
    assert merged["2"]["title_clean"] == "Data Scientist"
