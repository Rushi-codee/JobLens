"""Shared UI, caching, styling, and formatting helpers for JobLens Streamlit pages."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.analytics import (
    get_data_quality_metrics,
    get_data_sources,
    get_employment_type_distribution,
    get_experience_distribution,
    get_filter_options,
    get_jobspiq_salary_benchmarks,
    get_jobspiq_skills_demand,
    get_naukri_salary_records,
    get_overview_kpis,
    get_posting_trends_by_year,
    get_role_distribution,
    get_role_vs_skill_matrix,
    get_skill_category_breakdown,
    get_skill_demand_naukri,
    get_top_locations,
    get_work_arrangement_distribution,
)
from src.database import DEFAULT_DB_PATH

PRIMARY_BLUE = "#2563EB"
BLUE_PALETTE = ["#2563EB", "#3B82F6", "#60A5FA", "#1D4ED8", "#93C5FD", "#1E40AF"]
MUTED_SLATE = "#64748B"
LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "joblens-logo.png"

CUSTOM_CSS = """
<style>
    .stApp {
        background-color: #F8FAFC;
    }
    .block-container,
    [data-testid="stMainBlockContainer"] {
        padding-top: 5.25rem !important;
        padding-bottom: 2.5rem;
        max-width: 1240px;
    }
    @media (max-width: 768px) {
        .block-container,
        [data-testid="stMainBlockContainer"] {
            padding-top: 5rem !important;
            padding-left: 1rem !important;
            padding-right: 1rem !important;
        }
    }
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E2E8F0;
    }
    .jl-page-header {
        margin-top: 0.25rem;
        margin-bottom: 1.25rem;
    }
    .jl-page-title {
        font-size: 1.85rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0 0 0.25rem 0;
        line-height: 1.25;
        overflow-wrap: break-word;
    }
    .jl-page-subtitle {
        font-size: 0.98rem;
        color: #475569;
        margin: 0;
    }
    .jl-kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 1rem 1.15rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        height: 100%;
    }
    .jl-kpi-label {
        font-size: 0.82rem;
        font-weight: 600;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.03em;
        margin-bottom: 0.35rem;
    }
    .jl-kpi-value {
        font-size: 1.65rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.2;
    }
    .jl-kpi-note {
        font-size: 0.78rem;
        color: #64748B;
        margin-top: 0.3rem;
    }
    .jl-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 1.15rem 1.25rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        margin-bottom: 1rem;
    }
    .jl-notice {
        background: #EFF6FF;
        border-left: 4px solid #2563EB;
        border-radius: 6px;
        padding: 0.75rem 1rem;
        color: #1E3A8A;
        font-size: 0.88rem;
        margin-bottom: 1.1rem;
    }
    .jl-warn {
        background: #FFFBEB;
        border-left: 4px solid #D97706;
        border-radius: 6px;
        padding: 0.75rem 1rem;
        color: #92400E;
        font-size: 0.88rem;
        margin-bottom: 1.1rem;
    }
    .jl-badge {
        display: inline-block;
        background: #EFF6FF;
        color: #1D4ED8;
        border: 1px solid #BFDBFE;
        border-radius: 9999px;
        padding: 0.18rem 0.65rem;
        font-size: 0.78rem;
        font-weight: 500;
        margin: 0.15rem 0.25rem 0.15rem 0;
    }
    .jl-badge-missing {
        background: #FEF2F2;
        color: #B91C1C;
        border: 1px solid #FECACA;
    }
    .jl-badge-matched {
        background: #ECFDF5;
        color: #047857;
        border: 1px solid #A7F3D0;
    }
</style>
"""


def get_db_mtime() -> float:
    """Return modification timestamp of joblens.db for cache invalidation."""
    if DEFAULT_DB_PATH.exists():
        return DEFAULT_DB_PATH.stat().st_mtime
    return 0.0


def ensure_database_ready() -> None:
    """Verify SQLite database exists; stop cleanly with guidance if unavailable."""
    if not DEFAULT_DB_PATH.exists():
        st.error(
            f"SQLite database not found at `{DEFAULT_DB_PATH}`. "
            "Run `python -m src.database` after Phase 3 processing to build the database."
        )
        st.stop()


def setup_page(page_title: str, header_title: str, subtitle: str) -> None:
    """Configure Streamlit page, inject light-theme CSS, and render sidebar + header."""
    page_icon: str = str(LOGO_PATH) if LOGO_PATH.exists() else ":material/query_stats:"
    st.set_page_config(
        page_title=f"{page_title} | JobLens",
        page_icon=page_icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    render_sidebar_branding()
    st.markdown(
        f"""
        <div class="jl-page-header">
            <div class="jl-page-title">{html.escape(header_title)}</div>
            <p class="jl-page-subtitle">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    ensure_database_ready()


def render_sidebar_branding() -> None:
    """Display JobLens branding and dataset provenance in the left sidebar."""
    with st.sidebar:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), width=185)
        else:
            st.markdown("### JobLens")
        st.caption("Placement Intelligence Platform")
        st.divider()
        st.markdown("**Data Provenance**")
        st.caption(
            "• **Naukri Postings:** Historical snapshot (up to 2024-12-23), CC BY-NC 4.0\n"
            "• **Jobspiq Benchmarks:** 2026-12-01 aggregate snapshot, CC BY 4.0"
        )
        st.caption("Note: Job-posting demand reflects advertised roles, not guaranteed hiring.")


def render_kpi_card(label: str, value: str, note: str = "") -> None:
    """Render a styled white KPI card."""
    note_html = f'<div class="jl-kpi-note">{html.escape(note)}</div>' if note else ""
    st.markdown(
        f"""
        <div class="jl-kpi-card">
            <div class="jl-kpi-label">{html.escape(label)}</div>
            <div class="jl-kpi-value">{html.escape(value)}</div>
            {note_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_data_notice(text: str, kind: str = "info") -> None:
    """Render a clean provenance or warning callout box."""
    cls = "jl-warn" if kind == "warn" else "jl-notice"
    st.markdown(f'<div class="{cls}">{html.escape(text)}</div>', unsafe_allow_html=True)


def style_plotly_fig(fig: go.Figure, title: str = "", height: int = 380) -> go.Figure:
    """Apply consistent light-theme styling to Plotly charts."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color="#0F172A")),
        height=height,
        margin=dict(l=20, r=20, t=48 if title else 24, b=24),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="sans-serif", color="#1E293B", size=12),
        xaxis=dict(gridcolor="#F1F5F9", zerolinecolor="#E2E8F0"),
        yaxis=dict(gridcolor="#F1F5F9", zerolinecolor="#E2E8F0"),
        hoverlabel=dict(bgcolor="#FFFFFF", font_color="#0F172A", bordercolor="#CBD5E1"),
    )
    return fig


def df_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Convert DataFrame to UTF-8 CSV bytes for Streamlit download_button."""
    return df.to_csv(index=False).encode("utf-8")


# --- Cached read-only database queries (invalidated when joblens.db mtime changes) ---

@st.cache_data(ttl=3600)
def cached_data_sources(_mtime: float) -> pd.DataFrame:
    return get_data_sources()


@st.cache_data(ttl=3600)
def cached_overview_kpis(_mtime: float) -> dict[str, Any]:
    return get_overview_kpis()


@st.cache_data(ttl=3600)
def cached_role_distribution(_mtime: float) -> pd.DataFrame:
    return get_role_distribution()


@st.cache_data(ttl=3600)
def cached_experience_distribution(_mtime: float) -> pd.DataFrame:
    return get_experience_distribution()


@st.cache_data(ttl=3600)
def cached_work_arrangement_distribution(_mtime: float) -> pd.DataFrame:
    return get_work_arrangement_distribution()


@st.cache_data(ttl=3600)
def cached_employment_type_distribution(_mtime: float) -> pd.DataFrame:
    return get_employment_type_distribution()


@st.cache_data(ttl=3600)
def cached_posting_trends(_mtime: float) -> pd.DataFrame:
    return get_posting_trends_by_year()


@st.cache_data(ttl=3600)
def cached_filter_options(_mtime: float) -> dict[str, list[str]]:
    return get_filter_options()


@st.cache_data(ttl=3600)
def cached_skill_demand_naukri(role_category: str | None, city: str | None, limit: int | None, _mtime: float) -> pd.DataFrame:
    return get_skill_demand_naukri(role_category=role_category, city=city, limit=limit)


@st.cache_data(ttl=3600)
def cached_skill_category_breakdown(role_category: str | None, _mtime: float) -> pd.DataFrame:
    return get_skill_category_breakdown(role_category=role_category)


@st.cache_data(ttl=3600)
def cached_role_vs_skill_matrix(top_n_skills: int, _mtime: float) -> pd.DataFrame:
    return get_role_vs_skill_matrix(top_n_skills=top_n_skills)


@st.cache_data(ttl=3600)
def cached_jobspiq_skills(_mtime: float) -> pd.DataFrame:
    return get_jobspiq_skills_demand()


@st.cache_data(ttl=3600)
def cached_top_locations(role_category: str | None, skill_name: str | None, limit: int, _mtime: float) -> pd.DataFrame:
    return get_top_locations(role_category=role_category, skill_name=skill_name, limit=limit)


@st.cache_data(ttl=3600)
def cached_naukri_salary_records(_mtime: float) -> pd.DataFrame:
    return get_naukri_salary_records()


@st.cache_data(ttl=3600)
def cached_jobspiq_salaries(group_type: str | None, _mtime: float) -> pd.DataFrame:
    return get_jobspiq_salary_benchmarks(group_type=group_type)


@st.cache_data(ttl=3600)
def cached_data_quality_metrics(_mtime: float) -> dict[str, Any]:
    return get_data_quality_metrics()
