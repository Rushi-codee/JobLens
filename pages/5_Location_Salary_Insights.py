"""Module 5: Location & Salary Insights."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.analytics import get_roles_by_location, get_skill_demand_naukri
from src.dashboard_utils import (
    BLUE_PALETTE,
    PRIMARY_BLUE,
    cached_filter_options,
    cached_jobspiq_salaries,
    cached_naukri_salary_records,
    cached_top_locations,
    get_db_mtime,
    render_data_notice,
    setup_page,
    style_plotly_fig,
)

setup_page(
    page_title="Location & Salary Insights",
    header_title="Location & Salary Insights",
    subtitle="Explore geographic concentrations of historical job postings and analyze disclosed vs. employer-stated salary benchmarks.",
)

mtime = get_db_mtime()
opts = cached_filter_options(mtime)

tab_loc, tab_sal = st.tabs(["A. Location Insights (Naukri)", "B. Salary Insights (Naukri & Jobspiq Separate)"])

with tab_loc:
    render_data_notice(
        "Location counts are derived from standardized city/state values in historical Naukri job postings (up to 2024-12-23)."
    )

    lc1, lc2, lc3 = st.columns([2, 2, 1])
    with lc1:
        loc_role = st.selectbox("Filter Locations by Role Category", ["All"] + opts["roles"], key="loc_role")
    with lc2:
        loc_skill = st.selectbox("Filter Locations by Technical Skill", ["All"] + opts["skills"], key="loc_skill")
    with lc3:
        top_k = st.slider("Top Cities", 5, 30, 15)

    loc_df = cached_top_locations(loc_role, loc_skill, top_k, mtime)
    if loc_df.empty:
        st.info("No location records match the selected role and skill filters.")
    else:
        loc_plot = loc_df.sort_values("job_count", ascending=True)
        fig_loc = px.bar(
            loc_plot,
            x="job_count",
            y="city",
            orientation="h",
            labels={"job_count": "Historical Job Postings", "city": "City"},
            color_discrete_sequence=[PRIMARY_BLUE],
        )
        fig_loc.update_traces(
            customdata=loc_plot["state"],
            hovertemplate="%{y} (%{customdata}): %{x:,} postings<extra></extra>",
        )
        st.plotly_chart(style_plotly_fig(fig_loc, f"Top {len(loc_df)} Cities by Job Postings", height=430), use_container_width=True)

        st.markdown("### City Deep-Dive: Role & Skill Demand")
        selected_city = st.selectbox("Select a City to Inspect", loc_df["city"].tolist())
        c_left, c_right = st.columns(2)
        with c_left:
            city_roles = get_roles_by_location(selected_city)
            if not city_roles.empty:
                fig_cr = px.bar(
                    city_roles.head(10).sort_values("job_count", ascending=True),
                    x="job_count",
                    y="role_category",
                    orientation="h",
                    labels={"job_count": "Postings", "role_category": "Role Category"},
                    color_discrete_sequence=[BLUE_PALETTE[1]],
                )
                st.plotly_chart(style_plotly_fig(fig_cr, f"Top Roles in {selected_city}", height=360), use_container_width=True)
        with c_right:
            city_skills = get_skill_demand_naukri(city=selected_city, limit=12)
            if not city_skills.empty:
                fig_cs = px.bar(
                    city_skills.sort_values("job_count", ascending=True),
                    x="job_count",
                    y="skill_name",
                    orientation="h",
                    labels={"job_count": "Postings", "skill_name": "Skill"},
                    color_discrete_sequence=[BLUE_PALETTE[2]],
                )
                st.plotly_chart(style_plotly_fig(fig_cs, f"Top Skills in {selected_city}", height=360), use_container_width=True)

with tab_sal:
    render_data_notice(
        "Salary Integrity Notice: Over 94% of Naukri postings do not disclose salary and are excluded (never treated as 0). "
        "Jobspiq stated-salary quartiles come from a separate 90-day snapshot (2026-12-01, CC BY 4.0) and reflect advertised pay only.",
        kind="warn",
    )

    st.markdown("### 1. Naukri Disclosed Salaries (Historical Snapshot, INR LPA)")
    sal_df = cached_naukri_salary_records(mtime)
    if sal_df.empty:
        st.info("No valid disclosed LPA salary records available.")
    else:
        st.caption(
            f"Valid parsed LPA ranges available for **{len(sal_df):,}** postings "
            "(calculated using midpoint of disclosed min–max LPA range)."
        )
        s1, s2 = st.columns(2)
        with s1:
            fig_hist = px.histogram(
                sal_df[sal_df["salary_mid_lpa"] <= 60],
                x="salary_mid_lpa",
                nbins=30,
                labels={"salary_mid_lpa": "Disclosed Midpoint Salary (INR LPA, capped at 60 LPA for readability)"},
                color_discrete_sequence=[PRIMARY_BLUE],
            )
            st.plotly_chart(style_plotly_fig(fig_hist, "Distribution of Disclosed Naukri Salaries (LPA)", height=360), use_container_width=True)

        with s2:
            role_sal = (
                sal_df.groupby("role_category")["salary_mid_lpa"]
                .agg(sample_size="count", median_lpa="median")
                .reset_index()
                .sort_values("median_lpa", ascending=True)
            )
            fig_rs = px.bar(
                role_sal,
                x="median_lpa",
                y="role_category",
                orientation="h",
                text="sample_size",
                labels={"median_lpa": "Median Disclosed Salary (LPA)", "role_category": "Role Category"},
                color_discrete_sequence=[BLUE_PALETTE[1]],
            )
            fig_rs.update_traces(texttemplate="n=%{text}", textposition="outside")
            st.plotly_chart(style_plotly_fig(fig_rs, "Median Disclosed Salary by Role (with Sample Size n)", height=360), use_container_width=True)

        exp_sal = (
            sal_df.groupby("experience_level")["salary_mid_lpa"]
            .agg(sample_size="count", q1_lpa=lambda x: x.quantile(0.25), median_lpa="median", q3_lpa=lambda x: x.quantile(0.75))
            .reset_index()
        )
        st.dataframe(
            exp_sal.rename(
                columns={
                    "experience_level": "Experience Level",
                    "sample_size": "Sample Size (n)",
                    "q1_lpa": "Q1 (LPA)",
                    "median_lpa": "Median (LPA)",
                    "q3_lpa": "Q3 (LPA)",
                }
            ).round(2),
            use_container_width=True,
            hide_index=True,
        )
        small_groups = exp_sal[exp_sal["sample_size"] < 25]["experience_level"].tolist()
        if small_groups:
            st.warning(f"Small sample size warning (n < 25) for experience group(s): {', '.join(small_groups)}.")

    st.divider()
    st.markdown("### 2. Jobspiq Employer-Stated Salary Benchmarks (2026-12-01, Separate Population)")
    jp_sal_all = cached_jobspiq_salaries("All", mtime)
    if jp_sal_all.empty:
        st.info("Jobspiq salary benchmark data is unavailable.")
    else:
        snap = jp_sal_all["snapshot_date"].iloc[0]
        win = int(jp_sal_all["window_days"].iloc[0])
        attr = jp_sal_all["attribution"].iloc[0]
        st.caption(
            f"As of **{snap}** ({win}-day window) | Currency: **INR Lakhs Per Annum (LPA)** | "
            f"Minimum 25 stated salaries per group | Attribution: {attr}"
        )

        gtype = st.selectbox("Select Benchmark Grouping", ["experience", "role_family", "skill", "overall"])
        jp_sub = cached_jobspiq_salaries(gtype, mtime)
        if not jp_sub.empty:
            fig_jp = go.Figure()
            fig_jp.add_trace(
                go.Bar(
                    name="Lower Quartile (Q1)",
                    x=jp_sub["group_name"],
                    y=jp_sub["lower_quartile_lpa"],
                    marker_color="#93C5FD",
                )
            )
            fig_jp.add_trace(
                go.Bar(
                    name="Median (Q2)",
                    x=jp_sub["group_name"],
                    y=jp_sub["median_lpa"],
                    marker_color=PRIMARY_BLUE,
                )
            )
            fig_jp.add_trace(
                go.Bar(
                    name="Upper Quartile (Q3)",
                    x=jp_sub["group_name"],
                    y=jp_sub["upper_quartile_lpa"],
                    marker_color="#1E3A8A",
                )
            )
            fig_jp.update_layout(barmode="group", yaxis_title="Stated Salary (INR LPA)")
            st.plotly_chart(style_plotly_fig(fig_jp, f"Jobspiq Stated Salary Quartiles by {gtype.replace('_', ' ').title()}", height=390), use_container_width=True)

            st.dataframe(
                jp_sub[["group_name", "stated_salaries", "lower_quartile_lpa", "median_lpa", "upper_quartile_lpa"]].rename(
                    columns={
                        "group_name": "Group",
                        "stated_salaries": "Sample Size (Stated Salaries)",
                        "lower_quartile_lpa": "Q1 (LPA)",
                        "median_lpa": "Median (LPA)",
                        "upper_quartile_lpa": "Q3 (LPA)",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
