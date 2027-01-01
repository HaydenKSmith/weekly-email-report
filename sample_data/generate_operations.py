#!/usr/bin/env python3
"""Generate a realistic operations extract for the weekly reporter.

The rows describe work orders across several sites: when each job opened,
when it closed, the issue category, and the priority. The generator is
deterministic for a given seed so the committed CSV and Excel files stay
stable.
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SITES = ("Harbor Yard", "Ridge Plant", "East Campus", "West Hub", "North Depot")
ISSUE_CATEGORIES = (
    "Equipment",
    "Safety",
    "Access",
    "Parts delay",
    "Documentation",
)
PRIORITIES = ("low", "medium", "high")
PRIORITY_WEIGHTS = (0.35, 0.45, 0.20)

# Relative volume by site so the weekly charts are not perfectly even.
SITE_WEIGHTS = (0.28, 0.22, 0.18, 0.17, 0.15)
ISSUE_WEIGHTS = (0.30, 0.16, 0.18, 0.22, 0.14)

# One extra week after the example report Sunday so jobs opened late in that
# week can still close, matching how earlier weeks appear in the history.
DEFAULT_END_DATE = date(2027, 1, 3)
DEFAULT_WEEKS = 10
DEFAULT_SEED = 42


def generate_operations(
    end_date: date = DEFAULT_END_DATE,
    weeks: int = DEFAULT_WEEKS,
    seed: int = DEFAULT_SEED,
) -> pd.DataFrame:
    """Return a work-order table covering ``weeks`` weeks ending on ``end_date``."""
    if end_date.weekday() != 6:
        raise ValueError("end_date must be a Sunday so it can close a report week.")

    rng = np.random.default_rng(seed)
    start_date = end_date - timedelta(days=weeks * 7 - 1)
    rows: list[dict] = []
    sequence = 1

    day = start_date
    while day <= end_date:
        # Weekdays carry most of the intake; weekends stay quieter.
        daily_volume = int(rng.integers(6, 11) if day.weekday() < 5 else rng.integers(1, 4))
        for _ in range(daily_volume):
            opened_at = datetime(
                day.year,
                day.month,
                day.day,
                int(rng.integers(7, 17)),
                int(rng.choice([0, 15, 30, 45])),
            )
            site = str(rng.choice(SITES, p=SITE_WEIGHTS))
            issue = str(rng.choice(ISSUE_CATEGORIES, p=ISSUE_WEIGHTS))
            priority = str(rng.choice(PRIORITIES, p=PRIORITY_WEIGHTS))

            # Higher-priority jobs tend to close sooner. A small share of jobs
            # stay open for several days, which keeps a realistic backlog.
            base_hours = {"high": 18, "medium": 36, "low": 60}[priority]
            turnaround_hours = float(max(4.0, rng.normal(base_hours, base_hours * 0.35)))
            if rng.random() < 0.08:
                turnaround_hours += float(rng.integers(72, 160))
            completed_at = opened_at + timedelta(hours=turnaround_hours)

            # A job is still open only if it had not finished by the extract date.
            if completed_at.date() > end_date:
                completed_value = pd.NaT
                status = "open"
            else:
                completed_value = completed_at.replace(microsecond=0)
                status = "completed"

            rows.append(
                {
                    "work_order_id": f"WO-{sequence:04d}",
                    "site": site,
                    "opened_at": opened_at,
                    "completed_at": completed_value,
                    "status": status,
                    "issue_category": issue,
                    "priority": priority,
                }
            )
            sequence += 1
        day += timedelta(days=1)

    frame = pd.DataFrame(rows)
    frame["opened_at"] = pd.to_datetime(frame["opened_at"])
    frame["completed_at"] = pd.to_datetime(frame["completed_at"])
    return frame


def write_operations(
    csv_path: str | Path,
    xlsx_path: str | Path,
    end_date: date = DEFAULT_END_DATE,
    weeks: int = DEFAULT_WEEKS,
    seed: int = DEFAULT_SEED,
) -> pd.DataFrame:
    """Generate operations data and write both CSV and Excel copies."""
    frame = generate_operations(end_date=end_date, weeks=weeks, seed=seed)
    csv_path = Path(csv_path)
    xlsx_path = Path(xlsx_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    xlsx_path.parent.mkdir(parents=True, exist_ok=True)

    export = frame.copy()
    export["opened_at"] = export["opened_at"].dt.strftime("%Y-%m-%d %H:%M:%S")
    export["completed_at"] = export["completed_at"].dt.strftime("%Y-%m-%d %H:%M:%S")
    export.to_csv(csv_path, index=False)
    export.to_excel(xlsx_path, index=False)
    return frame


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate operations CSV and Excel files for the weekly reporter."
    )
    parser.add_argument(
        "--end-date",
        default=DEFAULT_END_DATE.isoformat(),
        help="Sunday that closes the generated history (YYYY-MM-DD).",
    )
    parser.add_argument("--weeks", type=int, default=DEFAULT_WEEKS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--csv",
        type=Path,
        default=Path(__file__).resolve().parent / "operations.csv",
    )
    parser.add_argument(
        "--xlsx",
        type=Path,
        default=Path(__file__).resolve().parent / "operations.xlsx",
    )
    args = parser.parse_args()
    end_date = date.fromisoformat(args.end_date)
    frame = write_operations(
        args.csv, args.xlsx, end_date=end_date, weeks=args.weeks, seed=args.seed
    )
    print(f"Wrote {len(frame)} work orders to {args.csv} and {args.xlsx}")


if __name__ == "__main__":
    main()
