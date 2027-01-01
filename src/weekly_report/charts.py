"""Render matplotlib charts used in the weekly operations email."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from weekly_report.metrics import WeeklyMetrics, format_week_date

# Neutral operations palette: slate text, teal bars, amber backlog.
SLATE = "#1f2933"
TEAL = "#0f6c6c"
TEAL_LIGHT = "#4c9a9a"
AMBER = "#c47b17"
GRID = "#d9e2ec"
BACKGROUND = "#ffffff"


def render_charts(metrics: WeeklyMetrics, output_dir: str | Path) -> dict[str, Path]:
    """Write the four report charts as PNG files and return their paths."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    charts = {
        "completions_trend": output_dir / "completions_trend.png",
        "backlog_trend": output_dir / "backlog_trend.png",
        "turnaround_trend": output_dir / "turnaround_trend.png",
        "issues_by_site": output_dir / "issues_by_site.png",
    }
    _plot_completions(metrics, charts["completions_trend"])
    _plot_backlog(metrics, charts["backlog_trend"])
    _plot_turnaround(metrics, charts["turnaround_trend"])
    _plot_issues(metrics, charts["issues_by_site"])
    return charts


def _style_axes(ax: plt.Axes, title: str, ylabel: str) -> None:
    ax.set_title(title, loc="left", color=SLATE, fontsize=12, pad=10)
    ax.set_ylabel(ylabel, color=SLATE)
    ax.tick_params(colors=SLATE, labelsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_facecolor(BACKGROUND)


def _week_labels(metrics: WeeklyMetrics) -> list[str]:
    return [snapshot.week_ending.strftime("%d %b") for snapshot in metrics.history]


def _save(fig: plt.Figure, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=140, bbox_inches="tight", facecolor=BACKGROUND)
    plt.close(fig)


def _plot_completions(metrics: WeeklyMetrics, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    values = [snapshot.jobs_completed for snapshot in metrics.history]
    ax.bar(_week_labels(metrics), values, color=TEAL, width=0.7)
    _style_axes(ax, "Jobs completed by week", "Jobs")
    _save(fig, path)


def _plot_backlog(metrics: WeeklyMetrics, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    values = [snapshot.open_backlog for snapshot in metrics.history]
    labels = _week_labels(metrics)
    ax.plot(labels, values, color=AMBER, marker="o", linewidth=2)
    ax.fill_between(labels, values, color=AMBER, alpha=0.15)
    _style_axes(ax, "Open backlog at week end", "Open jobs")
    _save(fig, path)


def _plot_turnaround(metrics: WeeklyMetrics, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    values = [
        snapshot.avg_turnaround_hours if snapshot.avg_turnaround_hours is not None else 0
        for snapshot in metrics.history
    ]
    ax.plot(_week_labels(metrics), values, color=TEAL_LIGHT, marker="o", linewidth=2)
    _style_axes(ax, "Average turnaround for jobs completed", "Hours")
    _save(fig, path)


def _plot_issues(metrics: WeeklyMetrics, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    rows = metrics.top_issues_by_site[:8]
    if not rows:
        ax.text(0.5, 0.5, "No work orders opened this week", ha="center", va="center")
        ax.set_axis_off()
        _save(fig, path)
        return

    labels = [f"{row.site} · {row.issue_category}" for row in reversed(rows)]
    values = [row.count for row in reversed(rows)]
    ax.barh(labels, values, color=TEAL, height=0.65)
    _style_axes(
        ax,
        f"Top issues opened {format_week_date(metrics.week_start)} – "
        f"{format_week_date(metrics.week_ending)}",
        "",
    )
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.yaxis.grid(False)
    _save(fig, path)
