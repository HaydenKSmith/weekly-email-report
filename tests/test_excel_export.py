"""Tests for the Excel summary workbook attached to the email."""

from datetime import date
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from weekly_report.excel_export import write_excel_summary
from weekly_report.metrics import compute_weekly_metrics


def test_excel_summary_has_kpi_and_detail_sheets(
    tmp_path: Path, operations_frame: pd.DataFrame
) -> None:
    metrics = compute_weekly_metrics(operations_frame, date(2026, 12, 27))
    path = tmp_path / "weekly_summary.xlsx"
    write_excel_summary(operations_frame, metrics, path)

    workbook = load_workbook(path)
    assert workbook.sheetnames == ["KPI summary", "Top issues by site", "Work orders"]

    kpi_sheet = workbook["KPI summary"]
    labels = [row[0].value for row in kpi_sheet.iter_rows(min_row=2, max_col=1)]
    assert "Jobs completed" in labels
    assert "Open backlog" in labels

    orders = workbook["Work orders"]
    # Header plus nine work orders.
    assert orders.max_row == 10
