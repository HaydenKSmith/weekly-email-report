"""Build the weekly report and either write it to disk or send it."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from weekly_report.charts import render_charts
from weekly_report.config import Settings, load_settings
from weekly_report.excel_export import write_excel_summary
from weekly_report.loader import load_operations
from weekly_report.mailer import send_email
from weekly_report.metrics import (
    compute_weekly_metrics,
    format_week_date,
    last_completed_week_ending,
)
from weekly_report.renderer import render_html, render_text

HTML_FILENAME = "weekly_operations_report.html"
EXCEL_FILENAME = "weekly_operations_summary.xlsx"


@dataclass
class ReportResult:
    """Paths and send status produced by one report run."""

    html_path: Path
    excel_path: Path
    chart_paths: dict[str, Path]
    week_ending: date
    sent: bool


def run_report(
    data_path: str | Path | None = None,
    week_ending: date | None = None,
    output_dir: str | Path | None = None,
    dry_run: bool = False,
    settings: Settings | None = None,
    today: date | None = None,
) -> ReportResult:
    """Load data, compute KPIs, render the report, and optionally email it."""
    if settings is None:
        settings = load_settings(require_smtp=not dry_run)

    data_path = Path(data_path) if data_path is not None else settings.data_path
    output_dir = Path(output_dir) if output_dir is not None else settings.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    if week_ending is None:
        week_ending = last_completed_week_ending(today or date.today())

    frame = load_operations(data_path)
    metrics = compute_weekly_metrics(frame, week_ending)
    chart_paths = render_charts(metrics, output_dir)
    excel_path = write_excel_summary(frame, metrics, output_dir / EXCEL_FILENAME)

    preview_html = render_html(metrics, chart_paths, embed_images=False)
    html_path = output_dir / HTML_FILENAME
    html_path.write_text(preview_html, encoding="utf-8")

    sent = False
    if not dry_run:
        email_html = render_html(metrics, chart_paths, embed_images=True)
        subject = (
            "Weekly operations report: "
            f"{format_week_date(metrics.week_start)} – "
            f"{format_week_date(metrics.week_ending)}"
        )
        send_email(
            settings=settings,
            subject=subject,
            html_body=email_html,
            text_body=render_text(metrics),
            inline_images=chart_paths,
            attachments=[excel_path],
        )
        sent = True

    return ReportResult(
        html_path=html_path,
        excel_path=excel_path,
        chart_paths=chart_paths,
        week_ending=week_ending,
        sent=sent,
    )
