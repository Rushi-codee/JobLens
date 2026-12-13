"""SQLite database creation and population for JobLens.

Reads Phase 3 processed CSVs from data/processed/ and populates database/joblens.db
using a normalized relational schema while keeping Naukri job postings and
Jobspiq aggregate benchmarks in separate tables.
"""

from __future__ import annotations

import csv
import logging
import sqlite3
from pathlib import Path
from typing import Any

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("joblens.database")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DEFAULT_DB_PATH = PROJECT_ROOT / "database" / "joblens.db"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS job_skills;
DROP TABLE IF EXISTS jobs;
DROP TABLE IF EXISTS skills;
DROP TABLE IF EXISTS locations;
DROP TABLE IF EXISTS companies;
DROP TABLE IF EXISTS jobspiq_skills_demand;
DROP TABLE IF EXISTS jobspiq_salary_benchmarks;
DROP TABLE IF EXISTS data_sources;

CREATE TABLE data_sources (
    source_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    url TEXT NOT NULL,
    license TEXT NOT NULL,
    snapshot_date TEXT NOT NULL,
    download_date TEXT NOT NULL,
    notes TEXT
);

CREATE TABLE companies (
    company_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_name TEXT NOT NULL,
    normalized_name TEXT NOT NULL UNIQUE
);

CREATE TABLE locations (
    location_id INTEGER PRIMARY KEY AUTOINCREMENT,
    raw_location TEXT NOT NULL,
    city TEXT NOT NULL,
    state TEXT NOT NULL,
    is_remote INTEGER NOT NULL DEFAULT 0,
    UNIQUE(raw_location, city, state, is_remote)
);

CREATE TABLE jobs (
    job_id TEXT PRIMARY KEY,
    source_id INTEGER NOT NULL,
    source_categories TEXT NOT NULL,
    company_id INTEGER,
    location_id INTEGER,
    title_raw TEXT,
    title_clean TEXT,
    role_category TEXT NOT NULL,
    experience_raw TEXT,
    min_exp_years INTEGER,
    max_exp_years INTEGER,
    experience_level TEXT NOT NULL,
    salary_raw TEXT,
    salary_disclosed INTEGER NOT NULL DEFAULT 0,
    salary_min_lpa REAL,
    salary_max_lpa REAL,
    currency TEXT,
    employment_type TEXT NOT NULL,
    work_arrangement TEXT NOT NULL,
    tags_and_skills TEXT,
    description_clean TEXT,
    source_url TEXT,
    posted_date TEXT,
    date_status TEXT NOT NULL,
    FOREIGN KEY (source_id) REFERENCES data_sources(source_id),
    FOREIGN KEY (company_id) REFERENCES companies(company_id),
    FOREIGN KEY (location_id) REFERENCES locations(location_id)
);

CREATE TABLE skills (
    skill_id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL
);

CREATE TABLE job_skills (
    job_id TEXT NOT NULL,
    skill_id INTEGER NOT NULL,
    matched_in TEXT NOT NULL,
    evidence TEXT,
    PRIMARY KEY (job_id, skill_id),
    FOREIGN KEY (job_id) REFERENCES jobs(job_id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id) ON DELETE CASCADE
);

CREATE TABLE jobspiq_skills_demand (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_date TEXT NOT NULL,
    window_days INTEGER NOT NULL,
    rank INTEGER NOT NULL,
    skill_name TEXT NOT NULL,
    active_jobs INTEGER NOT NULL,
    share_of_tech_jobs_pct REAL NOT NULL,
    page_url TEXT,
    attribution TEXT NOT NULL
);

CREATE TABLE jobspiq_salary_benchmarks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_date TEXT NOT NULL,
    window_days INTEGER NOT NULL,
    group_type TEXT NOT NULL,
    group_name TEXT NOT NULL,
    stated_salaries INTEGER NOT NULL,
    lower_quartile_lpa REAL NOT NULL,
    median_lpa REAL NOT NULL,
    upper_quartile_lpa REAL NOT NULL,
    attribution TEXT NOT NULL
);

CREATE INDEX idx_jobs_role ON jobs(role_category);
CREATE INDEX idx_jobs_company ON jobs(company_id);
CREATE INDEX idx_jobs_location ON jobs(location_id);
CREATE INDEX idx_jobs_exp ON jobs(experience_level);
CREATE INDEX idx_jobs_work ON jobs(work_arrangement);
CREATE INDEX idx_jobs_emp ON jobs(employment_type);
CREATE INDEX idx_jobs_date ON jobs(posted_date);
CREATE INDEX idx_jobs_salary ON jobs(salary_disclosed);
CREATE INDEX idx_locations_city ON locations(city);
CREATE INDEX idx_locations_state ON locations(state);
CREATE INDEX idx_job_skills_skill ON job_skills(skill_id);
CREATE INDEX idx_job_skills_job ON job_skills(job_id);
"""


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Return a SQLite connection with row_factory enabled."""
    target = Path(db_path) if db_path else DEFAULT_DB_PATH
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _to_int_or_none(val: str | None) -> int | None:
    if val is None or val.strip() == "":
        return None
    return int(float(val))


def _to_float_or_none(val: str | None) -> float | None:
    if val is None or val.strip() == "":
        return None
    return float(val)


def _to_bool_int(val: str | None) -> int:
    if val is None:
        return 0
    return 1 if val.strip().lower() in {"true", "1", "yes"} else 0


def build_database(
    processed_dir: Path | None = None,
    db_path: Path | None = None,
) -> dict[str, int]:
    """Create and populate the SQLite database from Phase 3 processed CSVs."""
    proc = processed_dir or PROCESSED_DIR
    target_db = db_path or DEFAULT_DB_PATH
    target_db.parent.mkdir(parents=True, exist_ok=True)

    jobs_csv = proc / "naukri_jobs_cleaned.csv"
    skills_csv = proc / "naukri_job_skills.csv"
    jp_skills_csv = proc / "jobspiq_skills_demand.csv"
    jp_salary_csv = proc / "jobspiq_salary_benchmarks.csv"

    for required in (jobs_csv, skills_csv, jp_skills_csv, jp_salary_csv):
        if not required.exists():
            raise FileNotFoundError(f"Required processed dataset missing: {required}")

    conn = get_connection(target_db)
    try:
        conn.executescript(SCHEMA_SQL)

        # 1. Insert data sources metadata
        conn.executemany(
            """
            INSERT INTO data_sources (name, url, license, snapshot_date, download_date, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "Naukri India Tech Postings",
                    "https://huggingface.co/datasets/muhammetakkurt/naukri-jobs-dataset",
                    "CC BY-NC 4.0 (Non-Commercial Academic Use)",
                    "2015-04-17 to 2024-12-23",
                    "2026-12-09",
                    "Historical snapshot of Software Engineer and Data Scientist postings on Naukri; not live vacancies.",
                ),
                (
                    "Jobspiq India Tech Market",
                    "https://github.com/jobspiq/jobspiq-public",
                    "CC BY 4.0",
                    "2026-12-01",
                    "2026-12-09",
                    "Aggregate 30-day skill demand and 90-day employer-stated salary benchmarks. Kept analytically separate.",
                ),
            ],
        )
        naukri_source_id = conn.execute(
            "SELECT source_id FROM data_sources WHERE name = ?", ("Naukri India Tech Postings",)
        ).fetchone()["source_id"]

        # 2. Load Naukri jobs with normalized company & location lookup tables
        company_cache: dict[str, int] = {}
        location_cache: dict[tuple[str, str, str, int], int] = {}
        job_rows: list[tuple[Any, ...]] = []

        with jobs_csv.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                comp_name = (row.get("company_clean") or "").strip()
                comp_id: int | None = None
                if comp_name:
                    comp_norm = comp_name.lower()
                    comp_id = company_cache.get(comp_norm)
                    if comp_id is None:
                        cur = conn.execute(
                            "INSERT INTO companies (company_name, normalized_name) VALUES (?, ?)",
                            (comp_name, comp_norm),
                        )
                        comp_id = cur.lastrowid
                        company_cache[comp_norm] = comp_id

                loc_raw = (row.get("location_raw") or "Not Specified").strip()
                city = (row.get("city") or "Not Specified").strip()
                state = (row.get("state") or "Not Specified").strip()
                is_rem = _to_bool_int(row.get("is_remote"))
                loc_key = (loc_raw, city, state, is_rem)
                loc_id = location_cache.get(loc_key)
                if loc_id is None:
                    cur = conn.execute(
                        "INSERT INTO locations (raw_location, city, state, is_remote) VALUES (?, ?, ?, ?)",
                        loc_key,
                    )
                    loc_id = cur.lastrowid
                    location_cache[loc_key] = loc_id

                job_rows.append(
                    (
                        row["job_id"],
                        naukri_source_id,
                        row["source_categories"],
                        comp_id,
                        loc_id,
                        row.get("title_raw") or None,
                        row.get("title_clean") or None,
                        row.get("role_category") or "Other Tech Role",
                        row.get("experience_raw") or None,
                        _to_int_or_none(row.get("min_exp_years")),
                        _to_int_or_none(row.get("max_exp_years")),
                        row.get("experience_level") or "Not Specified",
                        row.get("salary_raw") or None,
                        _to_bool_int(row.get("salary_disclosed")),
                        _to_float_or_none(row.get("salary_min_lpa")),
                        _to_float_or_none(row.get("salary_max_lpa")),
                        row.get("currency") or None,
                        row.get("employment_type") or "Not Specified",
                        row.get("work_arrangement") or "Not Specified",
                        row.get("tags_and_skills") or None,
                        row.get("description_clean") or None,
                        row.get("source_url") or None,
                        row.get("posted_date") or None,
                        row.get("date_status") or "missing",
                    )
                )

        conn.executemany(
            """
            INSERT INTO jobs (
                job_id, source_id, source_categories, company_id, location_id,
                title_raw, title_clean, role_category, experience_raw,
                min_exp_years, max_exp_years, experience_level,
                salary_raw, salary_disclosed, salary_min_lpa, salary_max_lpa,
                currency, employment_type, work_arrangement, tags_and_skills,
                description_clean, source_url, posted_date, date_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            job_rows,
        )

        # 3. Load skills and job_skills edges
        skill_cache: dict[str, int] = {}
        edge_rows: list[tuple[str, int, str, str]] = []
        with skills_csv.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                sname = row["skill_name"]
                scat = row["category"]
                sid = skill_cache.get(sname)
                if sid is None:
                    cur = conn.execute(
                        "INSERT INTO skills (skill_name, category) VALUES (?, ?)",
                        (sname, scat),
                    )
                    sid = cur.lastrowid
                    skill_cache[sname] = sid
                edge_rows.append((row["job_id"], sid, row["matched_in"], row.get("evidence") or ""))

        conn.executemany(
            "INSERT INTO job_skills (job_id, skill_id, matched_in, evidence) VALUES (?, ?, ?, ?)",
            edge_rows,
        )

        # 4. Load Jobspiq aggregate skills demand
        with jp_skills_csv.open("r", encoding="utf-8", newline="") as f:
            jp_skill_rows = [
                (
                    r["as_of"],
                    int(r["window_days"]),
                    int(r["rank"]),
                    r["skill"],
                    int(r["active_jobs"]),
                    float(r["share_of_tech_jobs_pct"]),
                    r.get("page_url") or "",
                    r["attribution"],
                )
                for r in csv.DictReader(f)
            ]
        conn.executemany(
            """
            INSERT INTO jobspiq_skills_demand
            (snapshot_date, window_days, rank, skill_name, active_jobs, share_of_tech_jobs_pct, page_url, attribution)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            jp_skill_rows,
        )

        # 5. Load Jobspiq stated salary benchmarks
        with jp_salary_csv.open("r", encoding="utf-8", newline="") as f:
            jp_sal_rows = [
                (
                    r["as_of"],
                    int(r["window_days"]),
                    r["group_type"],
                    r["group"],
                    int(r["stated_salaries"]),
                    float(r["lower_quartile_lpa"]),
                    float(r["median_lpa"]),
                    float(r["upper_quartile_lpa"]),
                    r["attribution"],
                )
                for r in csv.DictReader(f)
            ]
        conn.executemany(
            """
            INSERT INTO jobspiq_salary_benchmarks
            (snapshot_date, window_days, group_type, group_name, stated_salaries, lower_quartile_lpa, median_lpa, upper_quartile_lpa, attribution)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            jp_sal_rows,
        )

        conn.commit()
        counts = {
            "jobs": len(job_rows),
            "companies": len(company_cache),
            "locations": len(location_cache),
            "skills": len(skill_cache),
            "job_skills": len(edge_rows),
            "jobspiq_skills": len(jp_skill_rows),
            "jobspiq_salaries": len(jp_sal_rows),
        }
        logger.info("SQLite database built at %s: %s", target_db, counts)
        return counts
    finally:
        conn.close()


if __name__ == "__main__":
    build_database()
