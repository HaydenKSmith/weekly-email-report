"""Tests for matplotlib chart rendering."""

from datetime import date
from pathlib import Path

import pandas as pd

from weekly_report.charts import render_charts
from weekly_report.metrics import compute_weekly_metrics


def test_render_charts_writes_png_files(
    tmp_path: Path, operations_frame: pd.DataFrame
) -> None:
    metrics = compute_weekly_metrics(operations_frame, date(2026, 12, 27))
    charts = render_charts(metrics, tmp_path)

    expected = {
        "completions_trend",
        "backlog_trend",
        "turnaround_trend",
        "issues_by_site",
    }
    assert set(charts) == expected
    for path in charts.values():
        assert path.exists()
        assert path.suffix == ".png"
        assert path.stat().st_size > 0
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
