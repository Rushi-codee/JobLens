"""Module 2: Job Market Explorer."""

from __future__ import annotations

import streamlit as st

from src.analytics import count_filtered_jobs, get_job_detail, search_jobs
from src.dashboard_utils import (
    cached_filter_options,
    get_db_mtime,
    render_data_notice,
    setup_page,
)

setup_page(
    page_title="Job Market Explorer",
    header_title="Job Market Explorer",
    subtitle="Search and inspect historical Naukri job postings with SQLite-backed filtering and pagination.",
)

render_data_notice(
    "Historical Records Notice: These postings are from a historical Naukri snapshot (up to 2024-12-23, CC BY-NC 4.0). "
    "External apply links may be expired. Undisclosed salaries are shown as 'Not disclosed' (never 0)."
)

mtime = get_db_mtime()
opts = cached_filter_options(mtime)

# Initialize session state keys for clean Reset Filters support
FILTER_DEFAULTS = {
    "exp_title_kw": "",
    "exp_company_kw": "",
    "exp_role": "All",
    "exp_city": "All",
    "exp_skill": "All",
    "exp_level": "All",
    "exp_work": "All",
    "exp_year": "All",
    "exp_disclosed_only": False,
    "exp_min_lpa": 0.0,
    "exp_page": 1,
}
for k, v in FILTER_DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


def reset_filters() -> None:
    for k, v in FILTER_DEFAULTS.items():
        st.session_state[k] = v


with st.expander("Filter Job Postings", expanded=True):
    r1c1, r1c2, r1c3, r1c4 = st.columns(4)
    with r1c1:
        title_kw = st.text_input("Job Title Keyword", key="exp_title_kw", placeholder="e.g. Backend, ML, Python")
    with r1c2:
        company_kw = st.text_input("Company Name", key="exp_company_kw", placeholder="e.g. TCS, Infosys, Amazon")
    with r1c3:
        role_cat = st.selectbox("Role Category", ["All"] + opts["roles"], key="exp_role")
    with r1c4:
        city = st.selectbox("City", ["All"] + opts["cities"], key="exp_city")

    r2c1, r2c2, r2c3, r2c4 = st.columns(4)
    with r2c1:
        skill = st.selectbox("Technical Skill", ["All"] + opts["skills"], key="exp_skill")
    with r2c2:
        exp_lvl = st.selectbox("Experience Level", ["All"] + opts["experience_levels"], key="exp_level")
    with r2c3:
        work_mode = st.selectbox("Work Arrangement", ["All"] + opts["work_arrangements"], key="exp_work")
    with r2c4:
        year = st.selectbox("Posting Year", ["All"] + opts["years"], key="exp_year")

    r3c1, r3c2, r3c3 = st.columns([1.2, 1.2, 1.6])
    with r3c1:
        disclosed_only = st.checkbox("Disclosed Salary Only", key="exp_disclosed_only")
    with r3c2:
        min_lpa = st.number_input("Min Upper Salary (LPA)", min_value=0.0, max_value=150.0, step=1.0, key="exp_min_lpa")
    with r3c3:
        st.write("")
        st.button("Reset Filters", on_click=reset_filters, use_container_width=False)

filters = {
    "title_kw": title_kw,
    "company_kw": company_kw,
    "role_category": role_cat,
    "city": city,
    "skill_name": skill,
    "experience_level": exp_lvl,
    "work_arrangement": work_mode,
    "posted_year": year,
    "disclosed_salary_only": disclosed_only,
    "min_salary_lpa": min_lpa if min_lpa > 0 else None,
}

total_matches = count_filtered_jobs(**filters)
page_size = 25
total_pages = max(1, (total_matches + page_size - 1) // page_size)
if st.session_state["exp_page"] > total_pages:
    st.session_state["exp_page"] = 1

st.markdown(f"**Matching Historical Postings:** `{total_matches:,}`")

if total_matches == 0:
    st.info("No job postings match the selected filters. Try broadening your search or clicking **Reset Filters**.")
else:
    p_col1, p_col2, _ = st.columns([1, 2, 4])
    with p_col1:
        page_num = st.number_input("Page", min_value=1, max_value=total_pages, key="exp_page")
    with p_col2:
        st.markdown(f"<div style='padding-top:1.9rem; color:#64748B;'>Page {page_num} of {total_pages:,} (25 per page)</div>", unsafe_allow_html=True)

    offset = (int(page_num) - 1) * page_size
    df = search_jobs(limit=page_size, offset=offset, **filters)

    display_df = df[
        ["job_id", "title", "company", "city", "experience", "salary", "work_arrangement", "posted_date", "extracted_skills"]
    ].rename(
        columns={
            "job_id": "Job ID",
            "title": "Job Title",
            "company": "Company",
            "city": "City",
            "experience": "Experience",
            "salary": "Salary",
            "work_arrangement": "Work Mode",
            "posted_date": "Posted Date",
            "extracted_skills": "Extracted Skills",
        }
    )
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.markdown("### Inspect Job Posting Details")
    job_choices = {f"{r['title']} — {r['company']} ({r['city']}) [{r['job_id']}]": r["job_id"] for _, r in df.iterrows()}
    selected_label = st.selectbox("Select a listing from the current page", list(job_choices.keys()))
    if selected_label:
        detail = get_job_detail(job_choices[selected_label])
        if detail:
            with st.container(border=True):
                d1, d2 = st.columns([3, 1])
                with d1:
                    st.markdown(f"#### {detail['title_clean']}")
                    st.caption(
                        f"**Company:** {detail['company_name']} | **Location:** {detail['raw_location']} | "
                        f"**Role Category:** {detail['role_category']}"
                    )
                with d2:
                    if detail.get("source_url"):
                        st.link_button("Original Posting URL", detail["source_url"], use_container_width=True)

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Experience", detail.get("experience_raw") or "Not Specified")
                m2.metric("Salary", detail["salary_raw"] if detail["salary_disclosed"] else "Not disclosed")
                m3.metric("Work Mode", detail.get("work_arrangement") or "Not Specified")
                m4.metric("Posted Date", detail.get("posted_date") or "Unknown")

                if detail["skills"]:
                    badges = "".join(
                        f'<span class="jl-badge">{s["skill_name"]}</span>' for s in detail["skills"]
                    )
                    st.markdown(f"**Extracted Skills ({len(detail['skills'])}):**<br>{badges}", unsafe_allow_html=True)
                else:
                    st.caption("No taxonomy skills matched in this posting.")

                st.markdown("**Cleaned Job Description:**")
                st.write(detail.get("description_clean") or "No description available.")
