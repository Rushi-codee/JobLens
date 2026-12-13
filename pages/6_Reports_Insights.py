"""Module 6: Reports & Insights."""

from __future__ import annotations

import streamlit as st

from src.analytics import analyze_skill_gap, search_jobs
from src.dashboard_utils import (
    cached_data_quality_metrics,
    cached_filter_options,
    cached_jobspiq_salaries,
    cached_jobspiq_skills,
    cached_naukri_salary_records,
    cached_overview_kpis,
    cached_role_distribution,
    cached_skill_demand_naukri,
    cached_top_locations,
    df_to_csv_bytes,
    get_db_mtime,
    render_data_notice,
    render_kpi_card,
    setup_page,
)

setup_page(
    page_title="Reports & Insights",
    header_title="Reports & Insights",
    subtitle="Calculated market findings, data-quality summary, and CSV exports for academic reporting.",
)

mtime = get_db_mtime()
kpis = cached_overview_kpis(mtime)
dq = cached_data_quality_metrics(mtime)
roles_df = cached_role_distribution(mtime)
skills_df = cached_skill_demand_naukri(None, None, None, mtime)
locs_df = cached_top_locations(None, None, 50, mtime)
sal_df = cached_naukri_salary_records(mtime)
jp_skills = cached_jobspiq_skills(mtime)
jp_sal = cached_jobspiq_salaries("overall", mtime)
opts = cached_filter_options(mtime)

render_data_notice(
    "All summary figures below are dynamically computed from database/joblens.db. "
    "Naukri historical job postings and Jobspiq 2026-12-01 aggregates are reported separately."
)

# Key Calculated Findings
st.markdown("### Key Calculated Findings")
top_role = roles_df.iloc[0]
top_skill_1 = skills_df.iloc[0]
top_skill_2 = skills_df.iloc[1]
top_city = locs_df.iloc[0]
median_naukri_lpa = round(float(sal_df["salary_mid_lpa"].median()), 2) if not sal_df.empty else None
jp_top_skill = jp_skills.iloc[0] if not jp_skills.empty else None
jp_overall_med = float(jp_sal["median_lpa"].iloc[0]) if not jp_sal.empty else None

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card("Top Observed Role", str(top_role["role_category"]), f"{int(top_role['job_count']):,} Naukri postings")
with c2:
    render_kpi_card("Top Naukri Skill", str(top_skill_1["skill_name"]), f"{top_skill_1['pct_of_jobs']}% of unique postings")
with c3:
    render_kpi_card("Top Hiring City", str(top_city["city"]), f"{int(top_city['job_count']):,} historical postings")
with c4:
    if jp_overall_med is not None:
        render_kpi_card("Jobspiq Overall Median", f"{jp_overall_med} LPA", f"n={int(jp_sal['stated_salaries'].iloc[0])} stated salaries")
    else:
        render_kpi_card("Naukri Median Disclosed", f"{median_naukri_lpa} LPA", f"n={len(sal_df):,} postings")

st.markdown(
    f"""
    <div class="jl-card">
        <h4 style="margin-top:0;">Analytical Summary & Calculation Methodology</h4>
        <ul style="color:#334155; font-size:0.92rem; line-height:1.6;">
            <li><strong>Dataset Scope:</strong> Analyzed <strong>{kpis['total_jobs']:,}</strong> deduplicated historical Naukri postings across <strong>{kpis['total_companies']:,}</strong> companies and <strong>{kpis['total_cities']:,}</strong> standardized cities (valid dates: {kpis['min_date']} to {kpis['max_date']}).</li>
            <li><strong>Top Skills (Naukri Historical):</strong> <strong>{top_skill_1['skill_name']}</strong> ({int(top_skill_1['job_count']):,} postings, {top_skill_1['pct_of_jobs']}%) and <strong>{top_skill_2['skill_name']}</strong> ({int(top_skill_2['job_count']):,} postings, {top_skill_2['pct_of_jobs']}%), computed via boundary-safe Regex extraction over <code>tagsAndSkills</code> and cleaned descriptions.</li>
            <li><strong>Jobspiq 30-Day Snapshot (2026-12-01):</strong> Top active tech skill is <strong>{jp_top_skill['skill_name']}</strong> ({jp_top_skill['share_of_tech_jobs_pct']}% of active postings, {int(jp_top_skill['active_jobs']):,} jobs).</li>
            <li><strong>Salary Observations:</strong> Among <strong>{len(sal_df):,}</strong> Naukri postings with parsed LPA ranges, median midpoint salary is <strong>{median_naukri_lpa} LPA</strong>. Separately, Jobspiq's 90-day stated-salary benchmark (n={int(jp_sal['stated_salaries'].iloc[0])}) reports an overall median of <strong>{jp_overall_med} LPA</strong>.</li>
        </ul>
    </div>
    """,
    unsafe_allow_html=True,
)

# Data Quality Summary
st.markdown("### Data-Quality Summary (From SQLite)")
dq_rows = [
    {"Metric": "Total Unique Naukri Postings", "Count": f"{dq['total_jobs']:,}"},
    {"Metric": "Valid Posted Dates", "Count": f"{dq['valid_dates']:,}"},
    {"Metric": "Epoch Sentinel Dates (1970-01-01 → NULL)", "Count": f"{dq['epoch_sentinel_dates']:,}"},
    {"Metric": "Disclosed Salaries (Valid Flag)", "Count": f"{dq['disclosed_salaries']:,}"},
    {"Metric": "Parsed LPA Ranges (> 0)", "Count": f"{dq['parsed_lpa_salaries']:,}"},
    {"Metric": "Undisclosed Salaries (Kept NULL, never 0)", "Count": f"{dq['undisclosed_salaries']:,}"},
    {"Metric": "Missing tagsAndSkills", "Count": f"{dq['missing_tags']:,}"},
    {"Metric": "Missing Job Descriptions", "Count": f"{dq['missing_descriptions']:,}"},
]
st.dataframe(dq_rows, use_container_width=True, hide_index=True)

# CSV Exports
st.markdown("### Export Analytical Datasets (CSV)")
exp_role = st.selectbox("Filter Job Listings Export by Role Category", ["All"] + opts["roles"], key="rep_role")
export_jobs_df = search_jobs(role_category=exp_role, limit=5000, offset=0)

gap_res = st.session_state.get("last_gap_result") or analyze_skill_gap("Software Engineer", ["Python", "SQL"])
gap_export_df = gap_res["details_df"] if gap_res.get("sufficient_data") else skills_df

d1, d2, d3, d4 = st.columns(4)
with d1:
    st.download_button(
        "Filtered Job Listings (CSV)",
        data=df_to_csv_bytes(export_jobs_df),
        file_name="joblens_filtered_jobs.csv",
        mime="text/csv",
        use_container_width=True,
    )
    st.caption(f"Up to 5,000 rows ({len(export_jobs_df):,} matched)")
with d2:
    st.download_button(
        "Skill Demand Stats (CSV)",
        data=df_to_csv_bytes(skills_df),
        file_name="joblens_naukri_skill_demand.csv",
        mime="text/csv",
        use_container_width=True,
    )
    st.caption(f"{len(skills_df)} canonical skills")
with d3:
    st.download_button(
        "Location Analysis (CSV)",
        data=df_to_csv_bytes(locs_df),
        file_name="joblens_top_locations.csv",
        mime="text/csv",
        use_container_width=True,
    )
    st.caption(f"Top {len(locs_df)} cities")
with d4:
    st.download_button(
        "Skill-Gap Summary (CSV)",
        data=df_to_csv_bytes(gap_export_df),
        file_name="joblens_skill_gap_summary.csv",
        mime="text/csv",
        use_container_width=True,
    )
    st.caption(f"Role: {gap_res['target_role']}")
