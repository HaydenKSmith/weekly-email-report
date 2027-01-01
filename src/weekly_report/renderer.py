"""Render the weekly operations email as HTML and plain text."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from weekly_report.metrics import WeeklyMetrics, format_week_date

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"


def render_html(
    metrics: WeeklyMetrics,
    chart_paths: dict[str, Path],
    embed_images: bool = True,
) -> str:
    """Render the HTML email body.

    Args:
        metrics: Computed weekly figures.
        chart_paths: Mapping of chart id to PNG path.
        embed_images: When True, image tags use ``cid:`` references for SMTP.
            When False, they use file names so a dry-run HTML file can be opened
            in a browser from the output folder.
    """
    env = Environment(
        loader=FileSystemLoader(TEMPLATE_DIR),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template("weekly_email.html")
    images = {
        chart_id: (f"cid:{chart_id}" if embed_images else path.name)
        for chart_id, path in chart_paths.items()
    }
    return template.render(
        metrics=metrics,
        images=images,
        week_start=format_week_date(metrics.week_start),
        week_ending=format_week_date(metrics.week_ending),
        previous_week_ending=format_week_date(metrics.previous_week_ending),
        format_change=_format_change,
        format_hours=_format_hours,
        change_class=_change_class,
    )


def render_text(metrics: WeeklyMetrics) -> str:
    """Render a plain-text fallback for mail programs that skip HTML."""
    lines = [
        "Weekly operations report",
        f"{format_week_date(metrics.week_start)} – {format_week_date(metrics.week_ending)}",
        "",
        f"Jobs completed: {metrics.jobs_completed} "
        f"({_format_change(metrics.jobs_completed_change_pct)} vs previous week)",
        f"Jobs opened: {metrics.jobs_opened}",
        f"Open backlog: {metrics.open_backlog} "
        f"({_format_change(metrics.open_backlog_change_pct)} vs previous week)",
        f"High-priority open: {metrics.high_priority_open}",
        f"Average turnaround: {_format_hours(metrics.avg_turnaround_hours)} hours "
        f"({_format_change(metrics.avg_turnaround_change_pct)} vs previous week)",
        f"Median turnaround: {_format_hours(metrics.median_turnaround_hours)} hours",
        "",
        "Top issues opened this week:",
    ]
    if metrics.top_issues_by_site:
        for item in metrics.top_issues_by_site[:8]:
            lines.append(f"- {item.site}: {item.issue_category} ({item.count})")
    else:
        lines.append("- None")
    lines.extend(
        [
            "",
            "The Excel workbook attached to the HTML email has the full KPI table,",
            "issue breakdown, and work-order list.",
        ]
    )
    return "\n".join(lines)


def _format_change(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:+.1f}%"


def _format_hours(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.1f}"


def _change_class(value: float | None, invert: bool = False) -> str:
    """CSS class for a week-over-week change.

    For backlog and turnaround, a rise is unfavourable, so ``invert`` flips
    the colour meaning.
    """
    if value is None or value == 0:
        return "change-flat"
    improved = value < 0 if invert else value > 0
    return "change-good" if improved else "change-bad"
