"""Module 1: Industry Overview."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.dashboard_utils import (
    BLUE_PALETTE,
    PRIMARY_BLUE,
    cached_experience_distribution,
    cached_overview_kpis,
    cached_posting_trends,
    cached_role_distribution,
    cached_skill_demand_naukri,
    cached_work_arrangement_distribution,
    get_db_mtime,
    render_data_notice,
    render_kpi_card,
    setup_page,
    style_plotly_fig,
)

setup_page(
    page_title="Industry Overview",
    header_title="Industry Overview",
    subtitle="Macro snapshot of historical Naukri India technology job postings (Software Engineer & Data Scientist categories).",
)

mtime = get_db_mtime()
kpis = cached_overview_kpis(mtime)

render_data_notice(
    f"Source: Naukri India Tech Postings (CC BY-NC 4.0) | Valid posting dates: "
    f"{kpis['min_date']} to {kpis['max_date']} | Historical snapshot — not live open vacancies."
)

# Top KPI Cards
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    render_kpi_card("Total Unique Postings", f"{kpis['total_jobs']:,}")
with c2:
    pct_with_skills = round((kpis["jobs_with_skills"] / kpis["total_jobs"]) * 100, 1) if kpis["total_jobs"] else 0
    render_kpi_card("Jobs with Skills", f"{kpis['jobs_with_skills']:,}", f"{pct_with_skills}% extraction coverage")
with c3:
    render_kpi_card("Canonical Skills", f"{kpis['total_skills']:,}", "From maintained taxonomy")
with c4:
    render_kpi_card("Companies", f"{kpis['total_companies']:,}", "Unique normalized names")
with c5:
    render_kpi_card("Cities Represented", f"{kpis['total_cities']:,}", f"{kpis['total_states']} mapped states")

st.markdown("")

# Row 1: Role Category & Top 10 Skills
col1, col2 = st.columns(2)
with col1:
    role_df = cached_role_distribution(mtime)
    if role_df.empty:
        st.info("No role category data available.")
    else:
        fig_role = px.bar(
            role_df.sort_values("job_count", ascending=True),
            x="job_count",
            y="role_category",
            orientation="h",
            labels={"job_count": "Job Postings", "role_category": "Role Category"},
            color_discrete_sequence=[PRIMARY_BLUE],
        )
        fig_role.update_traces(hovertemplate="%{y}: %{x:,} postings<extra></extra>")
        st.plotly_chart(style_plotly_fig(fig_role, "Job Postings by Role Category", height=400), use_container_width=True)

with col2:
    top_skills_df = cached_skill_demand_naukri(None, None, 10, mtime)
    if top_skills_df.empty:
        st.info("No extracted skill data available.")
    else:
        fig_skill = px.bar(
            top_skills_df.sort_values("job_count", ascending=True),
            x="job_count",
            y="skill_name",
            orientation="h",
            labels={"job_count": "Job Postings", "skill_name": "Technical Skill"},
            color_discrete_sequence=[BLUE_PALETTE[1]],
        )
        fig_skill.update_traces(
            customdata=top_skills_df.sort_values("job_count", ascending=True)["pct_of_jobs"],
            hovertemplate="%{y}: %{x:,} postings (%{customdata}%)<extra></extra>",
        )
        st.plotly_chart(style_plotly_fig(fig_skill, "Top 10 Most Frequently Observed Skills", height=400), use_container_width=True)

# Row 2: Experience Level & Work Arrangement
col3, col4 = st.columns(2)
with col3:
    exp_df = cached_experience_distribution(mtime)
    if exp_df.empty:
        st.info("No experience level data available.")
    else:
        fig_exp = px.bar(
            exp_df,
            x="experience_level",
            y="job_count",
            labels={"experience_level": "Experience Level", "job_count": "Job Postings"},
            color_discrete_sequence=[PRIMARY_BLUE],
        )
        fig_exp.update_traces(hovertemplate="%{x}: %{y:,} postings<extra></extra>")
        st.plotly_chart(style_plotly_fig(fig_exp, "Postings by Experience Level", height=360), use_container_width=True)

with col4:
    work_df = cached_work_arrangement_distribution(mtime)
    if work_df.empty:
        st.info("No work arrangement data available.")
    else:
        fig_work = px.pie(
            work_df,
            names="work_arrangement",
            values="job_count",
            hole=0.45,
            color_discrete_sequence=BLUE_PALETTE,
        )
        fig_work.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(style_plotly_fig(fig_work, "Work Arrangement Distribution", height=360), use_container_width=True)

# Row 3: Posting Trends by Year (valid dates only)
trend_df = cached_posting_trends(mtime)
if not trend_df.empty:
    fig_trend = px.bar(
        trend_df,
        x="posting_year",
        y="job_count",
        labels={"posting_year": "Posting Year (Valid Dates Only)", "job_count": "Job Postings"},
        color_discrete_sequence=[PRIMARY_BLUE],
    )
    fig_trend.update_traces(hovertemplate="Year %{x}: %{y:,} postings<extra></extra>")
    st.plotly_chart(
        style_plotly_fig(fig_trend, "Historical Posting Volume by Year (Excludes 935 Unknown 1970-01-01 Sentinel Dates)", height=340),
        use_container_width=True,
    )
    st.caption(
        "Note: Volume spikes in 2024 reflect when the Naukri snapshot was collected rather than overall Indian tech hiring growth."
    )
