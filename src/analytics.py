"""SQL-backed analytics engine for JobLens.

All queries run against database/joblens.db using parameterized SQL.
Naukri historical job-posting analytics and Jobspiq aggregate market
statistics are queried from separate tables and never combined.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

from src.database import DEFAULT_DB_PATH, get_connection


def _read_df(query: str, params: tuple[Any, ...] | list[Any] = (), db_path: Path | str | None = None) -> pd.DataFrame:
    """Execute a read-only SQL query and return a DataFrame."""
    conn = get_connection(db_path or DEFAULT_DB_PATH)
    try:
        return pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()


def get_data_sources(db_path: Path | str | None = None) -> pd.DataFrame:
    """Return provenance metadata for all loaded datasets."""
    return _read_df("SELECT * FROM data_sources ORDER BY source_id;", db_path=db_path)


def get_overview_kpis(db_path: Path | str | None = None) -> dict[str, Any]:
    """Compute top-level KPI metrics from the SQLite database."""
    conn = get_connection(db_path or DEFAULT_DB_PATH)
    try:
        row = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM jobs) AS total_jobs,
                (SELECT COUNT(DISTINCT job_id) FROM job_skills) AS jobs_with_skills,
                (SELECT COUNT(*) FROM skills) AS total_skills,
                (SELECT COUNT(*) FROM companies) AS total_companies,
                (SELECT COUNT(DISTINCT city) FROM locations WHERE city != 'Not Specified') AS total_cities,
                (SELECT COUNT(DISTINCT state) FROM locations WHERE state NOT IN ('Not Specified', 'Other / Unmapped')) AS total_states,
                (SELECT COUNT(*) FROM jobs WHERE salary_disclosed = 1) AS disclosed_salary_jobs,
                (SELECT MIN(posted_date) FROM jobs WHERE date_status = 'valid') AS min_date,
                (SELECT MAX(posted_date) FROM jobs WHERE date_status = 'valid') AS max_date
            """
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


def get_role_distribution(db_path: Path | str | None = None) -> pd.DataFrame:
    """Return job counts by standardized role category."""
    return _read_df(
        """
        SELECT role_category, COUNT(*) AS job_count
        FROM jobs
        GROUP BY role_category
        ORDER BY job_count DESC;
        """,
        db_path=db_path,
    )


def get_experience_distribution(db_path: Path | str | None = None) -> pd.DataFrame:
    """Return job counts by experience level."""
    return _read_df(
        """
        SELECT experience_level, COUNT(*) AS job_count
        FROM jobs
        GROUP BY experience_level
        ORDER BY CASE experience_level
            WHEN 'Fresher (0-2 yrs)' THEN 1
            WHEN 'Junior (1-3 yrs)' THEN 2
            WHEN 'Mid-Level (3-6 yrs)' THEN 3
            WHEN 'Senior (6+ yrs)' THEN 4
            ELSE 5
        END;
        """,
        db_path=db_path,
    )


def get_work_arrangement_distribution(db_path: Path | str | None = None) -> pd.DataFrame:
    """Return job counts by work arrangement (Onsite, Remote, Hybrid, Not Specified)."""
    return _read_df(
        """
        SELECT work_arrangement, COUNT(*) AS job_count
        FROM jobs
        GROUP BY work_arrangement
        ORDER BY job_count DESC;
        """,
        db_path=db_path,
    )


def get_employment_type_distribution(db_path: Path | str | None = None) -> pd.DataFrame:
    """Return job counts by employment type."""
    return _read_df(
        """
        SELECT employment_type, COUNT(*) AS job_count
        FROM jobs
        GROUP BY employment_type
        ORDER BY job_count DESC;
        """,
        db_path=db_path,
    )


def get_posting_trends_by_year(db_path: Path | str | None = None) -> pd.DataFrame:
    """Return posting counts by year for records with valid posted_date."""
    return _read_df(
        """
        SELECT SUBSTR(posted_date, 1, 4) AS posting_year, COUNT(*) AS job_count
        FROM jobs
        WHERE date_status = 'valid' AND posted_date IS NOT NULL
        GROUP BY posting_year
        ORDER BY posting_year ASC;
        """,
        db_path=db_path,
    )


def get_filter_options(db_path: Path | str | None = None) -> dict[str, list[str]]:
    """Return distinct filter options for Explorer, Skill Intelligence, and Gap Analyzer."""
    conn = get_connection(db_path or DEFAULT_DB_PATH)
    try:
        roles = [r[0] for r in conn.execute("SELECT DISTINCT role_category FROM jobs ORDER BY role_category").fetchall()]
        cities = [r[0] for r in conn.execute("SELECT DISTINCT city FROM locations WHERE city != 'Not Specified' ORDER BY city").fetchall()]
        skills = [r[0] for r in conn.execute("SELECT skill_name FROM skills ORDER BY skill_name").fetchall()]
        exp_levels = [r[0] for r in conn.execute("SELECT DISTINCT experience_level FROM jobs ORDER BY experience_level").fetchall()]
        work_modes = [r[0] for r in conn.execute("SELECT DISTINCT work_arrangement FROM jobs ORDER BY work_arrangement").fetchall()]
        years = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT SUBSTR(posted_date, 1, 4) AS y FROM jobs WHERE date_status = 'valid' AND posted_date IS NOT NULL ORDER BY y DESC"
            ).fetchall()
        ]
        return {
            "roles": roles,
            "cities": cities,
            "skills": skills,
            "experience_levels": exp_levels,
            "work_arrangements": work_modes,
            "years": years,
        }
    finally:
        conn.close()


def _build_job_where_clause(
    title_kw: str | None = None,
    company_kw: str | None = None,
    city: str | None = None,
    role_category: str | None = None,
    skill_name: str | None = None,
    experience_level: str | None = None,
    work_arrangement: str | None = None,
    posted_year: str | None = None,
    disclosed_salary_only: bool = False,
    min_salary_lpa: float | None = None,
) -> tuple[str, list[Any]]:
    """Build parameterized WHERE clause for job explorer queries."""
    clauses: list[str] = []
    params: list[Any] = []

    if title_kw and title_kw.strip():
        clauses.append("LOWER(COALESCE(j.title_clean, '')) LIKE ?")
        params.append(f"%{title_kw.strip().lower()}%")
    if company_kw and company_kw.strip():
        clauses.append("LOWER(COALESCE(c.company_name, '')) LIKE ?")
        params.append(f"%{company_kw.strip().lower()}%")
    if city and city != "All":
        clauses.append("l.city = ?")
        params.append(city)
    if role_category and role_category != "All":
        clauses.append("j.role_category = ?")
        params.append(role_category)
    if skill_name and skill_name != "All":
        clauses.append(
            "EXISTS (SELECT 1 FROM job_skills js JOIN skills s ON js.skill_id = s.skill_id WHERE js.job_id = j.job_id AND s.skill_name = ?)"
        )
        params.append(skill_name)
    if experience_level and experience_level != "All":
        clauses.append("j.experience_level = ?")
        params.append(experience_level)
    if work_arrangement and work_arrangement != "All":
        clauses.append("j.work_arrangement = ?")
        params.append(work_arrangement)
    if posted_year and posted_year != "All":
        clauses.append("j.date_status = 'valid' AND SUBSTR(j.posted_date, 1, 4) = ?")
        params.append(posted_year)
    if disclosed_salary_only:
        clauses.append("j.salary_disclosed = 1")
    if min_salary_lpa is not None and min_salary_lpa > 0:
        clauses.append("j.salary_disclosed = 1 AND j.salary_max_lpa >= ?")
        params.append(float(min_salary_lpa))

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    return where_sql, params


def count_filtered_jobs(db_path: Path | str | None = None, **filters: Any) -> int:
    """Count total jobs matching the Explorer filters."""
    where_sql, params = _build_job_where_clause(**filters)
    query = f"""
        SELECT COUNT(*) AS cnt
        FROM jobs j
        LEFT JOIN companies c ON j.company_id = c.company_id
        LEFT JOIN locations l ON j.location_id = l.location_id
        {where_sql}
    """
    conn = get_connection(db_path or DEFAULT_DB_PATH)
    try:
        return int(conn.execute(query, params).fetchone()["cnt"])
    finally:
        conn.close()


def search_jobs(
    db_path: Path | str | None = None,
    limit: int = 25,
    offset: int = 0,
    **filters: Any,
) -> pd.DataFrame:
    """Return paginated job listings matching Explorer filters."""
    where_sql, params = _build_job_where_clause(**filters)
    query = f"""
        SELECT
            j.job_id,
            j.title_clean AS title,
            j.role_category,
            COALESCE(c.company_name, 'Not Specified') AS company,
            COALESCE(l.city, 'Not Specified') AS city,
            COALESCE(l.state, 'Not Specified') AS state,
            COALESCE(j.experience_raw, 'Not Specified') AS experience,
            j.experience_level,
            CASE
                WHEN j.salary_disclosed = 1 THEN j.salary_raw
                ELSE 'Not disclosed'
            END AS salary,
            j.salary_disclosed,
            j.work_arrangement,
            j.employment_type,
            COALESCE(j.posted_date, 'Unknown') AS posted_date,
            j.source_url,
            COALESCE(GROUP_CONCAT(s.skill_name, ', '), '') AS extracted_skills
        FROM jobs j
        LEFT JOIN companies c ON j.company_id = c.company_id
        LEFT JOIN locations l ON j.location_id = l.location_id
        LEFT JOIN job_skills js ON j.job_id = js.job_id
        LEFT JOIN skills s ON js.skill_id = s.skill_id
        {where_sql}
        GROUP BY j.job_id
        ORDER BY CASE WHEN j.date_status = 'valid' THEN 0 ELSE 1 END, j.posted_date DESC, j.job_id
        LIMIT ? OFFSET ?;
    """
    return _read_df(query, params + [int(limit), int(offset)], db_path=db_path)


def get_job_detail(job_id: str, db_path: Path | str | None = None) -> dict[str, Any] | None:
    """Fetch full details for a single job listing by job_id."""
    conn = get_connection(db_path or DEFAULT_DB_PATH)
    try:
        row = conn.execute(
            """
            SELECT
                j.*,
                COALESCE(c.company_name, 'Not Specified') AS company_name,
                COALESCE(l.raw_location, 'Not Specified') AS raw_location,
                COALESCE(l.city, 'Not Specified') AS city,
                COALESCE(l.state, 'Not Specified') AS state
            FROM jobs j
            LEFT JOIN companies c ON j.company_id = c.company_id
            LEFT JOIN locations l ON j.location_id = l.location_id
            WHERE j.job_id = ?
            """,
            (job_id,),
        ).fetchone()
        if not row:
            return None
        skills = [
            dict(r)
            for r in conn.execute(
                """
                SELECT s.skill_name, s.category, js.matched_in, js.evidence
                FROM job_skills js
                JOIN skills s ON js.skill_id = s.skill_id
                WHERE js.job_id = ?
                ORDER BY s.skill_name
                """,
                (job_id,),
            ).fetchall()
        ]
        detail = dict(row)
        detail["skills"] = skills
        return detail
    finally:
        conn.close()


def get_skill_demand_naukri(
    role_category: str | None = None,
    city: str | None = None,
    limit: int | None = None,
    db_path: Path | str | None = None,
) -> pd.DataFrame:
    """Return observed skill frequencies from Naukri job postings."""
    clauses: list[str] = []
    params: list[Any] = []
    if role_category and role_category != "All":
        clauses.append("j.role_category = ?")
        params.append(role_category)
    if city and city != "All":
        clauses.append("l.city = ?")
        params.append(city)

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    limit_sql = f"LIMIT {int(limit)}" if limit else ""

    # Compute denominator matching the same filter scope
    total_query = f"""
        SELECT COUNT(*) AS cnt
        FROM jobs j
        LEFT JOIN locations l ON j.location_id = l.location_id
        {where_sql}
    """
    conn = get_connection(db_path or DEFAULT_DB_PATH)
    try:
        total_jobs = int(conn.execute(total_query, params).fetchone()["cnt"])
    finally:
        conn.close()

    query = f"""
        SELECT
            s.skill_name,
            s.category,
            COUNT(DISTINCT js.job_id) AS job_count
        FROM job_skills js
        JOIN skills s ON js.skill_id = s.skill_id
        JOIN jobs j ON js.job_id = j.job_id
        LEFT JOIN locations l ON j.location_id = l.location_id
        {where_sql}
        GROUP BY s.skill_id, s.skill_name, s.category
        ORDER BY job_count DESC, s.skill_name ASC
        {limit_sql};
    """
    df = _read_df(query, params, db_path=db_path)
    df["total_scope_jobs"] = total_jobs
    df["pct_of_jobs"] = (df["job_count"] / total_jobs * 100).round(2) if total_jobs > 0 else 0.0
    return df


def get_skill_category_breakdown(
    role_category: str | None = None,
    db_path: Path | str | None = None,
) -> pd.DataFrame:
    """Return total skill mentions grouped by skill category."""
    clauses: list[str] = []
    params: list[Any] = []
    if role_category and role_category != "All":
        clauses.append("j.role_category = ?")
        params.append(role_category)
    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    return _read_df(
        f"""
        SELECT
            s.category,
            COUNT(*) AS mention_count,
            COUNT(DISTINCT js.job_id) AS unique_jobs
        FROM job_skills js
        JOIN skills s ON js.skill_id = s.skill_id
        JOIN jobs j ON js.job_id = j.job_id
        {where_sql}
        GROUP BY s.category
        ORDER BY unique_jobs DESC;
        """,
        params,
        db_path=db_path,
    )


def get_role_vs_skill_matrix(top_n_skills: int = 15, db_path: Path | str | None = None) -> pd.DataFrame:
    """Return a pivot-ready DataFrame of % of jobs mentioning top skills across major roles."""
    top_skills_df = get_skill_demand_naukri(limit=top_n_skills, db_path=db_path)
    if top_skills_df.empty:
        return pd.DataFrame()
    top_skills = top_skills_df["skill_name"].tolist()
    placeholders = ",".join("?" for _ in top_skills)

    df = _read_df(
        f"""
        WITH role_totals AS (
            SELECT role_category, COUNT(*) AS role_jobs
            FROM jobs
            GROUP BY role_category
            HAVING role_jobs >= 200
        )
        SELECT
            j.role_category,
            s.skill_name,
            COUNT(DISTINCT js.job_id) AS job_count,
            rt.role_jobs,
            ROUND(COUNT(DISTINCT js.job_id) * 100.0 / rt.role_jobs, 2) AS pct_in_role
        FROM job_skills js
        JOIN skills s ON js.skill_id = s.skill_id
        JOIN jobs j ON js.job_id = j.job_id
        JOIN role_totals rt ON j.role_category = rt.role_category
        WHERE s.skill_name IN ({placeholders})
        GROUP BY j.role_category, s.skill_name, rt.role_jobs
        ORDER BY rt.role_jobs DESC, pct_in_role DESC;
        """,
        top_skills,
        db_path=db_path,
    )
    return df


def get_jobspiq_skills_demand(db_path: Path | str | None = None) -> pd.DataFrame:
    """Return Jobspiq aggregate 30-day skills demand dataset (kept separate from Naukri)."""
    return _read_df(
        """
        SELECT rank, skill_name, active_jobs, share_of_tech_jobs_pct, snapshot_date, window_days, page_url, attribution
        FROM jobspiq_skills_demand
        ORDER BY rank ASC;
        """,
        db_path=db_path,
    )


def analyze_skill_gap(
    target_role: str,
    student_skills: list[str],
    city: str | None = None,
    min_role_jobs: int = 10,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Compare student's self-reported skills against observed skills in matching role postings.

    Formula:
        Skill Match Percentage = (Matched Identified Skills / Total Identified Skills in Role) * 100
    """
    role_skills_df = get_skill_demand_naukri(role_category=target_role, city=city, db_path=db_path)
    total_role_jobs = int(role_skills_df["total_scope_jobs"].iloc[0]) if not role_skills_df.empty else 0

    if total_role_jobs < min_role_jobs or role_skills_df.empty:
        return {
            "sufficient_data": False,
            "target_role": target_role,
            "city": city or "All",
            "total_role_jobs": total_role_jobs,
            "min_required_jobs": min_role_jobs,
            "total_identified_skills": 0,
            "matched_skills": [],
            "missing_skills": [],
            "match_percentage": 0.0,
            "details_df": pd.DataFrame(),
        }

    student_set = {s.strip() for s in student_skills if s and s.strip()}
    role_skills_df = role_skills_df.copy()
    role_skills_df["student_has"] = role_skills_df["skill_name"].isin(student_set)

    matched_df = role_skills_df[role_skills_df["student_has"]]
    missing_df = role_skills_df[~role_skills_df["student_has"]]

    total_identified = len(role_skills_df)
    matched_count = len(matched_df)
    match_pct = round((matched_count / total_identified) * 100, 2) if total_identified > 0 else 0.0

    return {
        "sufficient_data": True,
        "target_role": target_role,
        "city": city or "All",
        "total_role_jobs": total_role_jobs,
        "min_required_jobs": min_role_jobs,
        "total_identified_skills": total_identified,
        "matched_count": matched_count,
        "missing_count": len(missing_df),
        "matched_skills": matched_df["skill_name"].tolist(),
        "missing_skills": missing_df["skill_name"].tolist(),
        "match_percentage": match_pct,
        "details_df": role_skills_df,
    }


def get_top_locations(
    role_category: str | None = None,
    skill_name: str | None = None,
    limit: int = 20,
    db_path: Path | str | None = None,
) -> pd.DataFrame:
    """Return top cities by historical job-posting count with optional role/skill filter."""
    clauses = ["l.city != 'Not Specified'"]
    params: list[Any] = []
    skill_join = ""

    if role_category and role_category != "All":
        clauses.append("j.role_category = ?")
        params.append(role_category)
    if skill_name and skill_name != "All":
        skill_join = "JOIN job_skills js ON j.job_id = js.job_id JOIN skills s ON js.skill_id = s.skill_id"
        clauses.append("s.skill_name = ?")
        params.append(skill_name)

    where_sql = "WHERE " + " AND ".join(clauses)
    return _read_df(
        f"""
        SELECT
            l.city,
            l.state,
            COUNT(DISTINCT j.job_id) AS job_count
        FROM jobs j
        JOIN locations l ON j.location_id = l.location_id
        {skill_join}
        {where_sql}
        GROUP BY l.city, l.state
        ORDER BY job_count DESC
        LIMIT ?;
        """,
        params + [int(limit)],
        db_path=db_path,
    )


def get_roles_by_location(city: str, db_path: Path | str | None = None) -> pd.DataFrame:
    """Return role distribution for a specific standardized city."""
    return _read_df(
        """
        SELECT j.role_category, COUNT(*) AS job_count
        FROM jobs j
        JOIN locations l ON j.location_id = l.location_id
        WHERE l.city = ?
        GROUP BY j.role_category
        ORDER BY job_count DESC;
        """,
        [city],
        db_path=db_path,
    )


def get_naukri_salary_records(db_path: Path | str | None = None) -> pd.DataFrame:
    """Return only Naukri postings with valid disclosed LPA salary ranges (never missing or 0)."""
    return _read_df(
        """
        SELECT
            j.job_id,
            j.role_category,
            j.experience_level,
            j.salary_raw,
            j.salary_min_lpa,
            j.salary_max_lpa,
            (j.salary_min_lpa + j.salary_max_lpa) / 2.0 AS salary_mid_lpa
        FROM jobs j
        WHERE j.salary_disclosed = 1
          AND j.salary_min_lpa IS NOT NULL
          AND j.salary_max_lpa IS NOT NULL
          AND j.salary_min_lpa > 0
          AND j.salary_max_lpa >= j.salary_min_lpa;
        """,
        db_path=db_path,
    )


def get_jobspiq_salary_benchmarks(
    group_type: str | None = None,
    db_path: Path | str | None = None,
) -> pd.DataFrame:
    """Return Jobspiq employer-stated salary benchmarks (LPA quartiles, >=25 sample size)."""
    if group_type and group_type != "All":
        return _read_df(
            """
            SELECT group_type, group_name, stated_salaries, lower_quartile_lpa, median_lpa, upper_quartile_lpa, snapshot_date, window_days, attribution
            FROM jobspiq_salary_benchmarks
            WHERE group_type = ?
            ORDER BY median_lpa DESC;
            """,
            [group_type],
            db_path=db_path,
        )
    return _read_df(
        """
        SELECT group_type, group_name, stated_salaries, lower_quartile_lpa, median_lpa, upper_quartile_lpa, snapshot_date, window_days, attribution
        FROM jobspiq_salary_benchmarks
        ORDER BY group_type, median_lpa DESC;
        """,
        db_path=db_path,
    )


def get_data_quality_metrics(db_path: Path | str | None = None) -> dict[str, Any]:
    """Return data-quality summary counts directly from the SQLite database."""
    conn = get_connection(db_path or DEFAULT_DB_PATH)
    try:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_jobs,
                SUM(CASE WHEN date_status = 'valid' THEN 1 ELSE 0 END) AS valid_dates,
                SUM(CASE WHEN date_status = 'unknown_epoch_sentinel' THEN 1 ELSE 0 END) AS epoch_sentinel_dates,
                SUM(CASE WHEN salary_disclosed = 1 THEN 1 ELSE 0 END) AS disclosed_salaries,
                SUM(CASE WHEN salary_disclosed = 0 THEN 1 ELSE 0 END) AS undisclosed_salaries,
                SUM(CASE WHEN salary_min_lpa IS NOT NULL AND salary_max_lpa IS NOT NULL THEN 1 ELSE 0 END) AS parsed_lpa_salaries,
                SUM(CASE WHEN tags_and_skills IS NULL THEN 1 ELSE 0 END) AS missing_tags,
                SUM(CASE WHEN description_clean IS NULL OR description_clean = '' THEN 1 ELSE 0 END) AS missing_descriptions
            FROM jobs;
            """
        ).fetchone()
        return dict(row)
    finally:
        conn.close()
