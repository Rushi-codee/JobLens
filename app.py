"""JobLens – Placement Intelligence: Main Landing Page."""

from __future__ import annotations

import streamlit as st

from src.dashboard_utils import (
    cached_data_sources,
    cached_jobspiq_skills,
    cached_overview_kpis,
    get_db_mtime,
    render_data_notice,
    render_kpi_card,
    setup_page,
)

setup_page(
    page_title="Home",
    header_title="JobLens – Placement Intelligence",
    subtitle="Decode the Job Market. Discover Your Career Direction.",
)

st.markdown(
    """
    <div class="jl-card">
        <p style="font-size:1.02rem; color:#1E293B; margin-bottom:0.5rem;">
            Explore real job-market data, discover in-demand skills, and understand the skills
            required for your target career in the Indian technology ecosystem.
        </p>
        <p style="font-size:0.9rem; color:#475569; margin-bottom:0;">
            JobLens combines SQLite-backed SQL analytics, Regex skill extraction, and interactive
            visualizations to help students benchmark their technical skills against observed industry postings.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

render_data_notice(
    "Important Notice: Individual job listings in JobLens come from a historical Naukri dataset "
    "(postings up to 2024-12-23, CC BY-NC 4.0 for non-commercial academic use) and are NOT live open vacancies. "
    "Market-wide skill demand and employer-stated salary benchmarks come from Jobspiq's 2026-12-01 snapshot (CC BY 4.0) "
    "and are kept analytically separate.",
    kind="warn",
)

mtime = get_db_mtime()
kpis = cached_overview_kpis(mtime)
jp_skills = cached_jobspiq_skills(mtime)
sources_df = cached_data_sources(mtime)

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card("Naukri Unique Postings", f"{kpis['total_jobs']:,}", "Historical snapshot (up to 2024-12-23)")
with c2:
    render_kpi_card("Canonical Skills Tracked", f"{kpis['total_skills']:,}", f"Extracted in {kpis['jobs_with_skills']:,} postings")
with c3:
    render_kpi_card("Companies Represented", f"{kpis['total_companies']:,}", "Normalized from Naukri postings")
with c4:
    render_kpi_card("Jobspiq Tracked Skills", f"{len(jp_skills):,}", "30-day aggregate snapshot (2026-12-01)")

st.markdown("### Platform Modules")
col_a, col_b = st.columns(2)

with col_a:
    st.markdown(
        """
        <div class="jl-card">
            <h4 style="margin-top:0; color:#1D4ED8;">1. Industry Overview</h4>
            <p style="color:#475569; font-size:0.9rem;">
                High-level KPIs, role-category distribution, top 10 observed skills, experience levels,
                work arrangements, and multi-year posting trends.
            </p>
            <h4 style="color:#1D4ED8;">2. Job Market Explorer</h4>
            <p style="color:#475569; font-size:0.9rem;">
                Database-backed filtering across job title, company, city, skill, experience, salary disclosure,
                and work mode with paginated results and full description inspection.
            </p>
            <h4 style="color:#1D4ED8;">3. Skill Demand Intelligence</h4>
            <p style="color:#475569; font-size:0.9rem; margin-bottom:0;">
                Observed skill rankings, category breakdowns, role-vs-skill heatmaps, and a dedicated section
                for Jobspiq's 30-day market-wide skill demand snapshot.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_b:
    st.markdown(
        """
        <div class="jl-card">
            <h4 style="margin-top:0; color:#1D4ED8;">4. My Skill Gap Analyzer</h4>
            <p style="color:#475569; font-size:0.9rem;">
                Select a target role and your current skills to view matched skills, missing skills ranked by
                observed frequency, transparent coverage percentage, and a downloadable report.
            </p>
            <h4 style="color:#1D4ED8;">5. Location & Salary Insights</h4>
            <p style="color:#475569; font-size:0.9rem;">
                City-wise posting concentrations with role/skill filters, plus separate salary analyses for
                disclosed Naukri ranges and Jobspiq stated-salary quartiles (LPA).
            </p>
            <h4 style="color:#1D4ED8;">6. Reports & Insights</h4>
            <p style="color:#475569; font-size:0.9rem; margin-bottom:0;">
                Executive summary of calculated findings, data-quality metrics, and one-click CSV exports.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("### Dataset Coverage & Provenance")
st.dataframe(
    sources_df[["name", "license", "snapshot_date", "download_date", "notes"]].rename(
        columns={
            "name": "Dataset",
            "license": "Licence",
            "snapshot_date": "Snapshot / Date Range",
            "download_date": "Downloaded",
            "notes": "Scope & Limitations",
        }
    ),
    use_container_width=True,
    hide_index=True,
)
st.caption(
    "Disclaimer: JobLens is an academic analytics platform. It does not predict hiring probability or guarantee placement."
)
