"""Shared fixtures for weekly operations report tests."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pandas as pd
import pytest

# Week under test: Monday 21 Dec 2026 through Sunday 27 Dec 2026.
WEEK_ENDING = date(2026, 12, 27)
PREVIOUS_WEEK_ENDING = date(2026, 12, 20)


def _ts(value: str) -> datetime:
    return datetime.fromisoformat(value)


@pytest.fixture
def operations_frame() -> pd.DataFrame:
    """Hand-built work orders with known weekly totals.

    Completed this week (4): WO-001, WO-002, WO-003, WO-004
    Completed previous week (2): WO-005, WO-006
    Open at week ending 27 Dec (3): WO-007, WO-008, WO-009
    Open at previous week ending (2): WO-004, WO-008
    """
    rows = [
        # Completed during the report week.
        {
            "work_order_id": "WO-001",
            "site": "Harbor Yard",
            "opened_at": _ts("2026-12-21T08:00:00"),
            "completed_at": _ts("2026-12-22T08:00:00"),
            "status": "completed",
            "issue_category": "Equipment",
            "priority": "medium",
        },
        {
            "work_order_id": "WO-002",
            "site": "Harbor Yard",
            "opened_at": _ts("2026-12-22T09:00:00"),
            "completed_at": _ts("2026-12-24T09:00:00"),
            "status": "completed",
            "issue_category": "Parts delay",
            "priority": "high",
        },
        {
            "work_order_id": "WO-003",
            "site": "Ridge Plant",
            "opened_at": _ts("2026-12-21T10:00:00"),
            "completed_at": _ts("2026-12-23T10:00:00"),
            "status": "completed",
            "issue_category": "Safety",
            "priority": "high",
        },
        {
            "work_order_id": "WO-004",
            "site": "East Campus",
            "opened_at": _ts("2026-12-20T08:00:00"),
            "completed_at": _ts("2026-12-21T08:00:00"),
            "status": "completed",
            "issue_category": "Access",
            "priority": "low",
        },
        # Completed during the previous week.
        {
            "work_order_id": "WO-005",
            "site": "Harbor Yard",
            "opened_at": _ts("2026-12-14T08:00:00"),
            "completed_at": _ts("2026-12-15T08:00:00"),
            "status": "completed",
            "issue_category": "Equipment",
            "priority": "medium",
        },
        {
            "work_order_id": "WO-006",
            "site": "Ridge Plant",
            "opened_at": _ts("2026-12-15T08:00:00"),
            "completed_at": _ts("2026-12-18T08:00:00"),
            "status": "completed",
            "issue_category": "Equipment",
            "priority": "medium",
        },
        # Still open at the report week ending.
        {
            "work_order_id": "WO-007",
            "site": "West Hub",
            "opened_at": _ts("2026-12-25T11:00:00"),
            "completed_at": pd.NaT,
            "status": "open",
            "issue_category": "Documentation",
            "priority": "low",
        },
        {
            "work_order_id": "WO-008",
            "site": "North Depot",
            "opened_at": _ts("2026-12-10T08:00:00"),
            "completed_at": pd.NaT,
            "status": "open",
            "issue_category": "Parts delay",
            "priority": "high",
        },
        # Completed after the report week, so it still counts as backlog on 27 Dec.
        {
            "work_order_id": "WO-009",
            "site": "Harbor Yard",
            "opened_at": _ts("2026-12-26T14:00:00"),
            "completed_at": _ts("2026-12-29T14:00:00"),
            "status": "completed",
            "issue_category": "Equipment",
            "priority": "medium",
        },
    ]
    return pd.DataFrame(rows)


@pytest.fixture
def operations_csv(tmp_path: Path, operations_frame: pd.DataFrame) -> Path:
    path = tmp_path / "operations.csv"
    operations_frame.to_csv(path, index=False)
    return path


@pytest.fixture
def operations_xlsx(tmp_path: Path, operations_frame: pd.DataFrame) -> Path:
    path = tmp_path / "operations.xlsx"
    operations_frame.to_excel(path, index=False)
    return path
