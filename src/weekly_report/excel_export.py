"""Write the Excel workbook attached to the weekly email."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows

from weekly_report.metrics import WeeklyMetrics, format_week_date

HEADER_FILL = PatternFill("solid", fgColor="0F6C6C")
HEADER_FONT = Font(color="FFFFFF", bold=True)
LABEL_FONT = Font(bold=True, color="1F2933")


def write_excel_summary(
    frame: pd.DataFrame, metrics: WeeklyMetrics, path: str | Path
) -> Path:
    """Create a three-sheet workbook: KPIs, issues by site, and work orders."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    workbook = Workbook()
    _write_kpi_sheet(workbook.active, metrics)
    _write_issues_sheet(workbook.create_sheet("Top issues by site"), metrics)
    _write_orders_sheet(workbook.create_sheet("Work orders"), frame)
    workbook.save(path)
    return path


def _write_kpi_sheet(sheet, metrics: WeeklyMetrics) -> None:
    sheet.title = "KPI summary"
    sheet["A1"] = "Weekly operations summary"
    sheet["A1"].font = Font(bold=True, size=14, color="1F2933")
    sheet["A2"] = (
        f"{format_week_date(metrics.week_start)} – {format_week_date(metrics.week_ending)}"
    )

    headers = ("Metric", "This week", "Previous week", "Change")
    for column, header in enumerate(headers, start=1):
        cell = sheet.cell(row=4, column=column, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT

    rows = [
        (
            "Jobs completed",
            metrics.jobs_completed,
            metrics.jobs_completed_previous,
            _format_change(metrics.jobs_completed_change_pct),
        ),
        (
            "Jobs opened",
            metrics.jobs_opened,
            "",
            "",
        ),
        (
            "Open backlog",
            metrics.open_backlog,
            metrics.open_backlog_previous,
            _format_change(metrics.open_backlog_change_pct),
        ),
        (
            "High-priority open",
            metrics.high_priority_open,
            "",
            "",
        ),
        (
            "Average turnaround (hours)",
            _format_hours(metrics.avg_turnaround_hours),
            _format_hours(metrics.avg_turnaround_hours_previous),
            _format_change(metrics.avg_turnaround_change_pct),
        ),
        (
            "Median turnaround (hours)",
            _format_hours(metrics.median_turnaround_hours),
            "",
            "",
        ),
    ]
    for row_index, row in enumerate(rows, start=5):
        for column, value in enumerate(row, start=1):
            cell = sheet.cell(row=row_index, column=column, value=value)
            if column == 1:
                cell.font = LABEL_FONT

    sheet.column_dimensions["A"].width = 32
    sheet.column_dimensions["B"].width = 16
    sheet.column_dimensions["C"].width = 16
    sheet.column_dimensions["D"].width = 14


def _write_issues_sheet(sheet, metrics: WeeklyMetrics) -> None:
    headers = ("Site", "Issue category", "Work orders opened")
    for column, header in enumerate(headers, start=1):
        cell = sheet.cell(row=1, column=column, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="left")

    for row_index, item in enumerate(metrics.top_issues_by_site, start=2):
        sheet.cell(row=row_index, column=1, value=item.site)
        sheet.cell(row=row_index, column=2, value=item.issue_category)
        sheet.cell(row=row_index, column=3, value=item.count)

    sheet.column_dimensions["A"].width = 18
    sheet.column_dimensions["B"].width = 22
    sheet.column_dimensions["C"].width = 24


def _write_orders_sheet(sheet, frame: pd.DataFrame) -> None:
    export = frame.copy()
    export["opened_at"] = pd.to_datetime(export["opened_at"]).dt.strftime(
        "%Y-%m-%d %H:%M"
    )
    export["completed_at"] = pd.to_datetime(export["completed_at"]).dt.strftime(
        "%Y-%m-%d %H:%M"
    )
    export["completed_at"] = export["completed_at"].fillna("")

    for row_index, row in enumerate(dataframe_to_rows(export, index=False, header=True), start=1):
        for column, value in enumerate(row, start=1):
            cell = sheet.cell(row=row_index, column=column, value=value)
            if row_index == 1:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT

    for column in sheet.columns:
        letter = column[0].column_letter
        sheet.column_dimensions[letter].width = 20


def _format_change(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:+.1f}%"


def _format_hours(value: float | None) -> str | float:
    if value is None:
        return "n/a"
    return round(value, 1)
