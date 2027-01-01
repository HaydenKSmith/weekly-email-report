"""Tests for weekly KPI calculations and week-over-week changes."""

from datetime import date

import pandas as pd
import pytest

from weekly_report.metrics import (
    compute_weekly_metrics,
    last_completed_week_ending,
    percent_change,
    week_bounds,
)


def test_week_bounds_are_monday_through_sunday() -> None:
    start, end = week_bounds(date(2026, 12, 27))
    assert start == date(2026, 12, 21)
    assert end == date(2026, 12, 27)


def test_week_ending_must_be_a_sunday() -> None:
    with pytest.raises(ValueError, match="Sunday"):
        week_bounds(date(2026, 12, 25))


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        (date(2026, 12, 28), date(2026, 12, 27)),  # Monday morning report
        (date(2026, 12, 27), date(2026, 12, 27)),  # Sunday, week just closed
        (date(2026, 12, 30), date(2026, 12, 27)),  # Wednesday
        (date(2027, 1, 1), date(2026, 12, 27)),  # Friday
    ],
)
def test_last_completed_week_ending(today: date, expected: date) -> None:
    assert last_completed_week_ending(today) == expected


def test_percent_change_handles_zero_baseline() -> None:
    assert percent_change(10, 5) == 100.0
    assert percent_change(5, 10) == -50.0
    assert percent_change(0, 0) == 0.0
    assert percent_change(4, 0) is None


def test_completed_jobs_and_week_over_week(operations_frame: pd.DataFrame) -> None:
    metrics = compute_weekly_metrics(operations_frame, date(2026, 12, 27))

    assert metrics.jobs_completed == 4
    assert metrics.jobs_completed_previous == 2
    assert metrics.jobs_completed_change_pct == 100.0


def test_open_backlog_includes_jobs_finished_after_week_end(
    operations_frame: pd.DataFrame,
) -> None:
    metrics = compute_weekly_metrics(operations_frame, date(2026, 12, 27))

    # WO-007 and WO-008 are still open; WO-009 finished on 29 Dec.
    assert metrics.open_backlog == 3
    assert metrics.open_backlog_previous == 2
    assert metrics.open_backlog_change_pct == 50.0


def test_turnaround_hours_for_jobs_completed_in_week(
    operations_frame: pd.DataFrame,
) -> None:
    metrics = compute_weekly_metrics(operations_frame, date(2026, 12, 27))

    # 24h, 48h, 48h, 24h
    assert metrics.avg_turnaround_hours == pytest.approx(36.0)
    assert metrics.median_turnaround_hours == pytest.approx(36.0)
    assert metrics.avg_turnaround_hours_previous == pytest.approx(48.0)
    assert metrics.avg_turnaround_change_pct == pytest.approx(-25.0)


def test_top_issues_by_site_counts_orders_opened_in_week(
    operations_frame: pd.DataFrame,
) -> None:
    metrics = compute_weekly_metrics(operations_frame, date(2026, 12, 27))

    # Opened this week: WO-001, WO-002, WO-003, WO-007, WO-009
    by_site = {
        (row.site, row.issue_category): row.count for row in metrics.top_issues_by_site
    }
    assert by_site[("Harbor Yard", "Equipment")] == 2
    assert by_site[("Harbor Yard", "Parts delay")] == 1
    assert by_site[("Ridge Plant", "Safety")] == 1
    assert by_site[("West Hub", "Documentation")] == 1
    assert ("East Campus", "Access") not in by_site  # opened the previous Sunday


def test_high_priority_open_count(operations_frame: pd.DataFrame) -> None:
    metrics = compute_weekly_metrics(operations_frame, date(2026, 12, 27))
    # WO-008 is high priority and still open at week end. WO-002/WO-003 completed.
    assert metrics.high_priority_open == 1


def test_weekly_history_covers_recent_weeks(operations_frame: pd.DataFrame) -> None:
    metrics = compute_weekly_metrics(operations_frame, date(2026, 12, 27), history_weeks=4)
    assert len(metrics.history) == 4
    assert metrics.history[-1].week_ending == date(2026, 12, 27)
    assert metrics.history[-1].jobs_completed == 4
    assert metrics.history[-2].jobs_completed == 2
