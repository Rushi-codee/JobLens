"""Dashboard integration and page syntax tests for JobLens (Phase 5)."""

import ast
from pathlib import Path

import pandas as pd

from src.dashboard_utils import df_to_csv_bytes, get_db_mtime, style_plotly_fig
import plotly.express as px

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_all_streamlit_pages_exist_and_compile():
    expected_files = [
        PROJECT_ROOT / "app.py",
        PROJECT_ROOT / "pages" / "1_Industry_Overview.py",
        PROJECT_ROOT / "pages" / "2_Job_Market_Explorer.py",
        PROJECT_ROOT / "pages" / "3_Skill_Demand_Intelligence.py",
        PROJECT_ROOT / "pages" / "4_My_Skill_Gap_Analyzer.py",
        PROJECT_ROOT / "pages" / "5_Location_Salary_Insights.py",
        PROJECT_ROOT / "pages" / "6_Reports_Insights.py",
    ]
    for path in expected_files:
        assert path.exists(), f"Missing page file: {path}"
        source = path.read_text(encoding="utf-8")
        ast.parse(source, filename=str(path))


def test_csv_export_helper():
    df = pd.DataFrame({"skill": ["Python", "SQL"], "count": [100, 80]})
    raw = df_to_csv_bytes(df)
    text = raw.decode("utf-8")
    assert "skill,count" in text
    assert "Python,100" in text


def test_plotly_styling_helper():
    df = pd.DataFrame({"x": ["A", "B"], "y": [10, 20]})
    fig = px.bar(df, x="x", y="y")
    styled = style_plotly_fig(fig, title="Test Chart", height=320)
    assert styled.layout.height == 320
    assert styled.layout.paper_bgcolor == "#FFFFFF"


def test_db_mtime_nonzero():
    assert get_db_mtime() > 0
