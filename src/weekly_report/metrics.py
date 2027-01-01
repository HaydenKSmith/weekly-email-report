"""Compute weekly operations KPIs and week-over-week changes."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

import pandas as pd


@dataclass(frozen=True)
class WeekSnapshot:
    """Headline figures for a single Monday–Sunday week."""

    week_ending: date
    jobs_completed: int
    open_backlog: int
    avg_turnaround_hours: float | None
    median_turnaround_hours: float | None


@dataclass(frozen=True)
class IssueCount:
    """How often one issue category appeared at one site."""

    site: str
    issue_category: str
    count: int


@dataclass(frozen=True)
class SiteCompletions:
    """Jobs completed at one site during the report week."""

    site: str
    jobs_completed: int


@dataclass
class WeeklyMetrics:
    """All figures needed to render the Monday operations email."""

    week_start: date
    week_ending: date
    previous_week_ending: date
    jobs_completed: int
    jobs_completed_previous: int
    jobs_completed_change_pct: float | None
    jobs_opened: int
    open_backlog: int
    open_backlog_previous: int
    open_backlog_change_pct: float | None
    high_priority_open: int
    avg_turnaround_hours: float | None
    median_turnaround_hours: float | None
    avg_turnaround_hours_previous: float | None
    avg_turnaround_change_pct: float | None
    top_issues_by_site: list[IssueCount] = field(default_factory=list)
    completions_by_site: list[SiteCompletions] = field(default_factory=list)
    history: list[WeekSnapshot] = field(default_factory=list)


def week_bounds(week_ending: date) -> tuple[date, date]:
    """Return the Monday start and Sunday end for a report week.

    The report always covers a complete Monday–Sunday week, so ``week_ending``
    must fall on a Sunday.
    """
    if week_ending.weekday() != 6:
        raise ValueError(
            f"week_ending must be a Sunday, got {week_ending.isoformat()} "
            f"({week_ending.strftime('%A')})."
        )
    return week_ending - timedelta(days=6), week_ending


def last_completed_week_ending(today: date) -> date:
    """Return the Sunday of the most recently completed Monday–Sunday week.

    A Monday-morning run reports the week that ended yesterday. A Sunday run
    treats that Sunday as the close of the week.
    """
    days_since_sunday = (today.weekday() + 1) % 7
    if days_since_sunday == 0:
        return today
    return today - timedelta(days=days_since_sunday)


def percent_change(current: float, previous: float) -> float | None:
    """Return the percentage change from ``previous`` to ``current``.

    ``None`` means the previous value was zero and the current value is not,
    so a percentage would be undefined. Two zeros count as no change.
    """
    if previous == 0:
        if current == 0:
            return 0.0
        return None
    return ((current - previous) / previous) * 100.0


def compute_weekly_metrics(
    frame: pd.DataFrame,
    week_ending: date,
    history_weeks: int = 8,
) -> WeeklyMetrics:
    """Calculate KPIs for ``week_ending`` and the weeks leading up to it."""
    week_start, week_end = week_bounds(week_ending)
    previous_ending = week_ending - timedelta(days=7)

    current = _snapshot(frame, week_ending)
    previous = _snapshot(frame, previous_ending)

    opened_mask = _opened_in_week(frame, week_start, week_end)
    completed_mask = _completed_in_week(frame, week_start, week_end)
    backlog_mask = _open_at_week_end(frame, week_end)

    history = [
        _snapshot(frame, week_ending - timedelta(days=7 * offset))
        for offset in range(history_weeks - 1, -1, -1)
    ]

    return WeeklyMetrics(
        week_start=week_start,
        week_ending=week_end,
        previous_week_ending=previous_ending,
        jobs_completed=current.jobs_completed,
        jobs_completed_previous=previous.jobs_completed,
        jobs_completed_change_pct=percent_change(
            current.jobs_completed, previous.jobs_completed
        ),
        jobs_opened=int(opened_mask.sum()),
        open_backlog=current.open_backlog,
        open_backlog_previous=previous.open_backlog,
        open_backlog_change_pct=percent_change(
            current.open_backlog, previous.open_backlog
        ),
        high_priority_open=int(
            (backlog_mask & (frame["priority"] == "high")).sum()
        ),
        avg_turnaround_hours=current.avg_turnaround_hours,
        median_turnaround_hours=current.median_turnaround_hours,
        avg_turnaround_hours_previous=previous.avg_turnaround_hours,
        avg_turnaround_change_pct=_optional_percent_change(
            current.avg_turnaround_hours, previous.avg_turnaround_hours
        ),
        top_issues_by_site=_top_issues_by_site(frame.loc[opened_mask]),
        completions_by_site=_completions_by_site(frame.loc[completed_mask]),
        history=history,
    )


def _snapshot(frame: pd.DataFrame, week_ending: date) -> WeekSnapshot:
    week_start, week_end = week_bounds(week_ending)
    completed = frame.loc[_completed_in_week(frame, week_start, week_end)]
    turnaround = _turnaround_hours(completed)
    return WeekSnapshot(
        week_ending=week_ending,
        jobs_completed=int(len(completed)),
        open_backlog=int(_open_at_week_end(frame, week_end).sum()),
        avg_turnaround_hours=_mean_or_none(turnaround),
        median_turnaround_hours=_median_or_none(turnaround),
    )


def _as_date_series(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series).dt.date


def _completed_in_week(frame: pd.DataFrame, week_start: date, week_end: date) -> pd.Series:
    completed_dates = _as_date_series(frame["completed_at"])
    return completed_dates.notna() & (completed_dates >= week_start) & (
        completed_dates <= week_end
    )


def _opened_in_week(frame: pd.DataFrame, week_start: date, week_end: date) -> pd.Series:
    opened_dates = _as_date_series(frame["opened_at"])
    return (opened_dates >= week_start) & (opened_dates <= week_end)


def _open_at_week_end(frame: pd.DataFrame, week_end: date) -> pd.Series:
    """Jobs that had been opened by Sunday and were not yet completed that day."""
    opened_dates = _as_date_series(frame["opened_at"])
    completed_dates = _as_date_series(frame["completed_at"])
    opened_by_end = opened_dates <= week_end
    still_open = completed_dates.isna() | (completed_dates > week_end)
    return opened_by_end & still_open


def _turnaround_hours(completed: pd.DataFrame) -> pd.Series:
    if completed.empty:
        return pd.Series(dtype="float64")
    delta = completed["completed_at"] - completed["opened_at"]
    return delta.dt.total_seconds() / 3600.0


def _mean_or_none(values: pd.Series) -> float | None:
    if values.empty:
        return None
    return float(values.mean())


def _median_or_none(values: pd.Series) -> float | None:
    if values.empty:
        return None
    return float(values.median())


def _optional_percent_change(
    current: float | None, previous: float | None
) -> float | None:
    if current is None or previous is None:
        return None
    return percent_change(current, previous)


def _top_issues_by_site(opened: pd.DataFrame) -> list[IssueCount]:
    if opened.empty:
        return []
    grouped = (
        opened.groupby(["site", "issue_category"], dropna=False)
        .size()
        .reset_index(name="count")
        .sort_values(["count", "site", "issue_category"], ascending=[False, True, True])
    )
    return [
        IssueCount(
            site=str(row.site),
            issue_category=str(row.issue_category),
            count=int(row.count),
        )
        for row in grouped.itertuples(index=False)
    ]


def _completions_by_site(completed: pd.DataFrame) -> list[SiteCompletions]:
    if completed.empty:
        return []
    grouped = (
        completed.groupby("site")
        .size()
        .reset_index(name="jobs_completed")
        .sort_values(["jobs_completed", "site"], ascending=[False, True])
    )
    return [
        SiteCompletions(site=str(row.site), jobs_completed=int(row.jobs_completed))
        for row in grouped.itertuples(index=False)
    ]


def format_week_date(value: date | datetime) -> str:
    """Format a date as ``21 Dec 2026`` for the email and CLI output."""
    if isinstance(value, datetime):
        value = value.date()
    return f"{value.day} {value.strftime('%b %Y')}"
