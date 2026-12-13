"""Module 3: Skill Demand Intelligence."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.dashboard_utils import (
    BLUE_PALETTE,
    PRIMARY_BLUE,
    cached_filter_options,
    cached_jobspiq_skills,
    cached_role_vs_skill_matrix,
    cached_skill_category_breakdown,
    cached_skill_demand_naukri,
    get_db_mtime,
    render_data_notice,
    setup_page,
    style_plotly_fig,
)

setup_page(
    page_title="Skill Demand Intelligence",
    header_title="Skill Demand Intelligence",
    subtitle="Analyze technical skill frequencies in historical Naukri postings alongside separate Jobspiq 30-day market aggregates.",
)

mtime = get_db_mtime()
opts = cached_filter_options(mtime)

tab_naukri, tab_jobspiq = st.tabs(
    ["Naukri Historical Postings (Up to 2024-12-23)", "Jobspiq Market Aggregate (2026-12-01 Snapshot)"]
)

with tab_naukri:
    render_data_notice(
        "Population: 96,659 unique historical Naukri job postings (Software Engineer & Data Scientist categories). "
        "Percentages show the share of matching postings mentioning each skill."
    )

    f1, f2, f3 = st.columns([2, 2, 1.5])
    with f1:
        selected_role = st.selectbox("Filter by Role Category", ["All"] + opts["roles"], key="si_role")
    with f2:
        selected_city = st.selectbox("Filter by City", ["All"] + opts["cities"], key="si_city")
    with f3:
        top_view = st.radio("View", ["Top 10", "Top 20", "All Skills"], horizontal=True)

    limit_n = 10 if top_view == "Top 10" else (20 if top_view == "Top 20" else None)
    skill_df = cached_skill_demand_naukri(selected_role, selected_city, limit_n, mtime)

    if skill_df.empty:
        st.info("No skill observations match the selected role and city filters.")
    else:
        scope_jobs = int(skill_df["total_scope_jobs"].iloc[0])
        st.caption(f"Analyzing **{len(skill_df)}** observed skills across **{scope_jobs:,}** matching Naukri postings.")

        c1, c2 = st.columns([1.3, 1])
        with c1:
            chart_df = skill_df.head(20).sort_values("job_count", ascending=True)
            fig_bar = px.bar(
                chart_df,
                x="job_count",
                y="skill_name",
                orientation="h",
                labels={"job_count": "Postings Mentioning Skill", "skill_name": "Skill"},
                color_discrete_sequence=[PRIMARY_BLUE],
            )
            fig_bar.update_traces(
                customdata=chart_df["pct_of_jobs"],
                hovertemplate="%{y}: %{x:,} postings (%{customdata}%)<extra></extra>",
            )
            st.plotly_chart(
                style_plotly_fig(fig_bar, f"Observed Skill Demand ({top_view})", height=460),
                use_container_width=True,
            )

        with c2:
            cat_df = cached_skill_category_breakdown(selected_role if selected_city == "All" else None, mtime)
            if not cat_df.empty:
                fig_cat = px.bar(
                    cat_df.sort_values("unique_jobs", ascending=True),
                    x="unique_jobs",
                    y="category",
                    orientation="h",
                    labels={"unique_jobs": "Unique Postings", "category": "Skill Category"},
                    color_discrete_sequence=[BLUE_PALETTE[1]],
                )
                st.plotly_chart(
                    style_plotly_fig(fig_cat, "Skill Category Distribution", height=460),
                    use_container_width=True,
                )

        # Role vs Skill Heatmap (overall dataset)
        st.markdown("### Role vs. Skill Demand Heatmap (% of Role Postings)")
        matrix_df = cached_role_vs_skill_matrix(15, mtime)
        if not matrix_df.empty:
            pivot = matrix_df.pivot(index="role_category", columns="skill_name", values="pct_in_role").fillna(0)
            fig_heat = px.imshow(
                pivot,
                labels=dict(x="Technical Skill", y="Role Category", color="% of Postings"),
                color_continuous_scale="Blues",
                aspect="auto",
            )
            st.plotly_chart(style_plotly_fig(fig_heat, "Top 15 Skills Across Major Role Categories", height=430), use_container_width=True)

        # Searchable skill table & skill comparison
        st.markdown("### Search & Compare Skills")
        all_skills_df = cached_skill_demand_naukri(selected_role, selected_city, None, mtime)
        sc1, sc2 = st.columns([1.2, 1.8])
        with sc1:
            search_kw = st.text_input("Search Skill Table", placeholder="Type skill or category...")
        with sc2:
            compare_list = st.multiselect(
                "Compare Selected Skills Side-by-Side",
                options=all_skills_df["skill_name"].tolist(),
                default=[s for s in ["Python", "SQL", "Java", "AWS", "React"] if s in all_skills_df["skill_name"].tolist()][:4],
            )

        if compare_list:
            comp_df = all_skills_df[all_skills_df["skill_name"].isin(compare_list)]
            fig_cmp = px.bar(
                comp_df,
                x="skill_name",
                y="pct_of_jobs",
                text="pct_of_jobs",
                labels={"skill_name": "Skill", "pct_of_jobs": "% of Matching Postings"},
                color_discrete_sequence=[PRIMARY_BLUE],
            )
            fig_cmp.update_traces(texttemplate="%{text}%", textposition="outside")
            st.plotly_chart(style_plotly_fig(fig_cmp, "Selected Skill Comparison", height=320), use_container_width=True)

        table_df = all_skills_df.copy()
        if search_kw.strip():
            mask = (
                table_df["skill_name"].str.contains(search_kw.strip(), case=False, na=False)
                | table_df["category"].str.contains(search_kw.strip(), case=False, na=False)
            )
            table_df = table_df[mask]

        st.dataframe(
            table_df[["skill_name", "category", "job_count", "pct_of_jobs"]].rename(
                columns={
                    "skill_name": "Skill",
                    "category": "Category",
                    "job_count": "Naukri Postings",
                    "pct_of_jobs": "% of Scope Postings",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

with tab_jobspiq:
    jp_df = cached_jobspiq_skills(mtime)
    if jp_df.empty:
        st.info("Jobspiq skill demand data is unavailable.")
    else:
        snap = jp_df["snapshot_date"].iloc[0]
        win = int(jp_df["window_days"].iloc[0])
        attr = jp_df["attribution"].iloc[0]
        render_data_notice(
            f"Separate Dataset — Jobspiq Aggregate Market Snapshot (As of {snap}, {win}-day window). "
            f"Attribution: {attr}. Do not combine these counts with Naukri historical postings."
        )

        top_n_jp = st.slider("Number of Top Skills to Display", min_value=10, max_value=len(jp_df), value=20, step=5)
        jp_view = jp_df.head(top_n_jp).sort_values("share_of_tech_jobs_pct", ascending=True)
        fig_jp = px.bar(
            jp_view,
            x="share_of_tech_jobs_pct",
            y="skill_name",
            orientation="h",
            labels={"share_of_tech_jobs_pct": "Share of Active India Tech Postings (%)", "skill_name": "Skill"},
            color_discrete_sequence=[BLUE_PALETTE[3]],
        )
        fig_jp.update_traces(
            customdata=jp_view["active_jobs"],
            hovertemplate="%{y}: %{x}% (%{customdata:,} active jobs)<extra></extra>",
        )
        st.plotly_chart(
            style_plotly_fig(fig_jp, f"Jobspiq Top {top_n_jp} Skills in India Tech Postings ({snap})", height=max(380, top_n_jp * 22)),
            use_container_width=True,
        )

        st.dataframe(
            jp_df[["rank", "skill_name", "active_jobs", "share_of_tech_jobs_pct", "snapshot_date"]].rename(
                columns={
                    "rank": "Rank",
                    "skill_name": "Skill",
                    "active_jobs": "Active Tech Jobs (30d)",
                    "share_of_tech_jobs_pct": "Share of Tech Jobs (%)",
                    "snapshot_date": "Snapshot Date",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )
