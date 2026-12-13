"""Database and SQL analytics tests for JobLens (Phase 4 & 5 foundation)."""

from pathlib import Path

from src.analytics import (
    analyze_skill_gap,
    count_filtered_jobs,
    get_data_sources,
    get_job_detail,
    get_jobspiq_salary_benchmarks,
    get_jobspiq_skills_demand,
    get_naukri_salary_records,
    get_overview_kpis,
    get_role_distribution,
    get_skill_demand_naukri,
    get_top_locations,
    search_jobs,
)
from src.database import DEFAULT_DB_PATH


def test_database_exists_and_populated():
    assert DEFAULT_DB_PATH.exists()
    kpis = get_overview_kpis()
    assert kpis["total_jobs"] == 96659
    assert kpis["jobs_with_skills"] == 80402
    assert kpis["total_skills"] == 70
    assert kpis["total_companies"] > 0
    assert kpis["total_cities"] > 0


def test_data_sources_separation():
    sources = get_data_sources()
    assert len(sources) == 2
    jp_skills = get_jobspiq_skills_demand()
    jp_sal = get_jobspiq_salary_benchmarks()
    assert len(jp_skills) == 76
    assert len(jp_sal) == 27
    # Jobspiq and Naukri populations remain separate
    assert jp_skills["snapshot_date"].iloc[0] == "2026-12-01"


def test_filtering_and_pagination():
    total_py = count_filtered_jobs(skill_name="Python")
    assert total_py > 0
    df = search_jobs(skill_name="Python", limit=10, offset=0)
    assert len(df) == 10
    assert "Python" in df["extracted_skills"].iloc[0]

    # Empty state check
    none_cnt = count_filtered_jobs(title_kw="__nonexistent_xyz_title_999__")
    assert none_cnt == 0
    empty_df = search_jobs(title_kw="__nonexistent_xyz_title_999__", limit=10, offset=0)
    assert empty_df.empty


def test_job_detail_lookup():
    df = search_jobs(limit=1, offset=0)
    jid = df["job_id"].iloc[0]
    detail = get_job_detail(jid)
    assert detail is not None
    assert detail["job_id"] == jid
    assert isinstance(detail["skills"], list)


def test_skill_gap_calculation():
    roles = get_role_distribution()
    top_role = roles["role_category"].iloc[0]
    res = analyze_skill_gap(top_role, ["Python", "SQL"])
    assert res["sufficient_data"] is True
    assert res["total_identified_skills"] > 0
    expected_pct = round((res["matched_count"] / res["total_identified_skills"]) * 100, 2)
    assert res["match_percentage"] == expected_pct

    # Insufficient data check
    insufficient = analyze_skill_gap("Nonexistent Role XYZ", ["Python"])
    assert insufficient["sufficient_data"] is False


def test_location_and_salary_integrity():
    locs = get_top_locations(limit=10)
    assert len(locs) == 10
    assert locs["job_count"].is_monotonic_decreasing

    sal_df = get_naukri_salary_records()
    assert not sal_df.empty
    assert (sal_df["salary_min_lpa"] > 0).all()
    assert (sal_df["salary_max_lpa"] >= sal_df["salary_min_lpa"]).all()
