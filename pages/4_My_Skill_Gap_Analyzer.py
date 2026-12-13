"""Module 4: My Skill Gap Analyzer."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.analytics import analyze_skill_gap
from src.dashboard_utils import (
    PRIMARY_BLUE,
    cached_filter_options,
    df_to_csv_bytes,
    get_db_mtime,
    render_data_notice,
    render_kpi_card,
    setup_page,
    style_plotly_fig,
)

setup_page(
    page_title="My Skill Gap Analyzer",
    header_title="My Skill Gap Analyzer",
    subtitle="Compare your self-reported technical skills against skills observed in historical Naukri postings for your target role.",
)

render_data_notice(
    "Methodology Note: Required skills are derived from observed mentions in historical Naukri job postings. "
    "This tool does not predict hiring probability or imply that missing skills automatically disqualify a candidate.",
    kind="warn",
)

mtime = get_db_mtime()
opts = cached_filter_options(mtime)

with st.form("skill_gap_form"):
    c1, c2 = st.columns([1.2, 1])
    with c1:
        default_role = "Software Engineer" if "Software Engineer" in opts["roles"] else opts["roles"][0]
        target_role = st.selectbox("Target Job Role", opts["roles"], index=opts["roles"].index(default_role))
    with c2:
        selected_city = st.selectbox("Optional City Filter", ["All"] + opts["cities"])

    student_skills = st.multiselect(
        "Your Current Technical Skills",
        options=opts["skills"],
        default=[s for s in ["Python", "SQL", "Git", "HTML", "CSS"] if s in opts["skills"]],
        help="Select all technical skills you currently have.",
    )
    submitted = st.form_submit_button("Analyze My Skills", type="primary")

if submitted or "last_gap_result" not in st.session_state:
    res = analyze_skill_gap(
        target_role=target_role,
        student_skills=student_skills,
        city=None if selected_city == "All" else selected_city,
    )
    st.session_state["last_gap_result"] = res
else:
    res = st.session_state["last_gap_result"]

if not res["sufficient_data"]:
    st.warning(
        f"Insufficient posting data for **{res['target_role']}** in **{res['city']}** "
        f"(found {res['total_role_jobs']} postings; minimum {res['min_required_jobs']} required for reliable analysis). "
        "Try selecting 'All' cities or a broader role category."
    )
else:
    st.markdown(
        f"### Analysis for **{res['target_role']}** "
        f"({'All Cities' if res['city'] == 'All' else res['city']}) — `{res['total_role_jobs']:,}` Postings"
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Skill Match Percentage", f"{res['match_percentage']}%", "Matched / Total identified")
    with k2:
        render_kpi_card("Identified Role Skills", f"{res['total_identified_skills']}", "Observed in role postings")
    with k3:
        render_kpi_card("Skills You Have", f"{res['matched_count']}", "Matched from your input")
    with k4:
        render_kpi_card("Skills Not Yet Entered", f"{res['missing_count']}", "Observed in role, not selected")

    with st.expander("How Skill Match Percentage is Calculated"):
        st.latex(
            r"\text{Skill Match \%} = \frac{\text{Number of Identified Role Skills Matched}}{\text{Total Identified Skills in Selected Role}} \times 100"
        )
        st.caption(
            f"Calculation for your selection: ({res['matched_count']} / {res['total_identified_skills']}) × 100 = {res['match_percentage']}%. "
            "Results depend on the historical Naukri dataset and your self-reported skills."
        )

    col_m, col_g = st.columns(2)
    with col_m:
        st.markdown("#### Skills You Already Have")
        if res["matched_skills"]:
            badges = "".join(f'<span class="jl-badge jl-badge-matched">{s}</span>' for s in res["matched_skills"])
            st.markdown(badges, unsafe_allow_html=True)
        else:
            st.info("None of your selected skills matched the observed skills for this role.")

    with col_g:
        st.markdown("#### Skills Not Yet Entered")
        if res["missing_skills"]:
            badges = "".join(f'<span class="jl-badge jl-badge-missing">{s}</span>' for s in res["missing_skills"][:25])
            st.markdown(badges, unsafe_allow_html=True)
            if len(res["missing_skills"]) > 25:
                st.caption(f"Showing top 25 of {len(res['missing_skills'])} unentered skills.")
        else:
            st.success("Your selected skills cover all taxonomy skills observed for this role.")

    details_df = res["details_df"]
    missing_df = details_df[~details_df["student_has"]].copy()

    c_chart1, c_chart2 = st.columns(2)
    with c_chart1:
        if not missing_df.empty:
            top_missing = missing_df.head(12).sort_values("pct_of_jobs", ascending=True)
            fig_miss = px.bar(
                top_missing,
                x="pct_of_jobs",
                y="skill_name",
                orientation="h",
                labels={"pct_of_jobs": "% of Role Postings", "skill_name": "Missing Skill"},
                color_discrete_sequence=[PRIMARY_BLUE],
            )
            fig_miss.update_traces(hovertemplate="%{y}: observed in %{x}% of postings<extra></extra>")
            st.plotly_chart(
                style_plotly_fig(fig_miss, "Recommended Learning Priorities (By Observed Frequency)", height=390),
                use_container_width=True,
            )

    with c_chart2:
        cat_summary = (
            details_df.groupby(["category", "student_has"])["skill_name"]
            .count()
            .reset_index(name="skill_count")
        )
        cat_summary["Status"] = cat_summary["student_has"].map({True: "Matched", False: "Not Entered"})
        fig_cat = px.bar(
            cat_summary,
            x="skill_count",
            y="category",
            color="Status",
            orientation="h",
            barmode="stack",
            color_discrete_map={"Matched": "#10B981", "Not Entered": "#CBD5E1"},
            labels={"skill_count": "Number of Skills", "category": "Category"},
        )
        st.plotly_chart(
            style_plotly_fig(fig_cat, "Skill Coverage by Category", height=390),
            use_container_width=True,
        )

    st.markdown("### Full Skill-Gap Breakdown & Export")
    export_df = details_df[["skill_name", "category", "job_count", "pct_of_jobs", "student_has"]].rename(
        columns={
            "skill_name": "Skill",
            "category": "Category",
            "job_count": "Role Postings Count",
            "pct_of_jobs": "% of Role Postings",
            "student_has": "Student Has Skill",
        }
    )
    st.download_button(
        label="Download Skill-Gap Report (CSV)",
        data=df_to_csv_bytes(export_df),
        file_name=f"joblens_skill_gap_{res['target_role'].lower().replace(' ', '_')}.csv",
        mime="text/csv",
    )
    st.dataframe(export_df, use_container_width=True, hide_index=True)
