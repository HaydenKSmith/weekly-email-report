"""Tests for HTML and plain-text email rendering."""

from datetime import date
from pathlib import Path

import pandas as pd

from weekly_report.charts import render_charts
from weekly_report.metrics import compute_weekly_metrics
from weekly_report.renderer import render_html, render_text


def test_html_includes_kpis_week_range_and_chart_cids(
    tmp_path: Path, operations_frame: pd.DataFrame
) -> None:
    metrics = compute_weekly_metrics(operations_frame, date(2026, 12, 27))
    charts = render_charts(metrics, tmp_path)
    html = render_html(metrics, chart_paths=charts, embed_images=True)

    assert "21 Dec 2026" in html
    assert "27 Dec 2026" in html
    assert "Jobs completed" in html
    assert ">4<" in html or ">4</" in html
    assert "Open backlog" in html
    assert "Harbor Yard" in html
    assert "cid:completions_trend" in html
    assert "cid:backlog_trend" in html


def test_html_file_preview_uses_relative_image_paths(
    tmp_path: Path, operations_frame: pd.DataFrame
) -> None:
    metrics = compute_weekly_metrics(operations_frame, date(2026, 12, 27))
    charts = render_charts(metrics, tmp_path)
    html = render_html(metrics, chart_paths=charts, embed_images=False)

    assert "cid:" not in html
    assert "completions_trend.png" in html


def test_plain_text_includes_headline_numbers(operations_frame: pd.DataFrame) -> None:
    metrics = compute_weekly_metrics(operations_frame, date(2026, 12, 27))
    text = render_text(metrics)

    assert "Jobs completed: 4" in text
    assert "Open backlog: 3" in text
    assert "21 Dec 2026" in text
