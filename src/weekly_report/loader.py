"""Load weekly operations work orders from CSV or Excel."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

# Columns every operations extract must provide. Dates may arrive as strings.
REQUIRED_COLUMNS = (
    "work_order_id",
    "site",
    "opened_at",
    "completed_at",
    "status",
    "issue_category",
    "priority",
)

SUPPORTED_SUFFIXES = {".csv", ".xlsx", ".xls"}


def load_operations(path: str | Path) -> pd.DataFrame:
    """Read a spreadsheet and return a cleaned operations table.

    Raises:
        FileNotFoundError: if ``path`` does not exist.
        ValueError: if the file type is unsupported or required columns are missing.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Operations data file not found: {path}")

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(
            f"Unsupported file type '{suffix}'. Use a .csv, .xlsx, or .xls file."
        )

    if suffix == ".csv":
        frame = pd.read_csv(path)
    else:
        frame = pd.read_excel(path)

    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(
            "Operations data is missing required columns: " + ", ".join(missing)
        )

    frame = frame.copy()
    frame["opened_at"] = pd.to_datetime(frame["opened_at"], errors="coerce")
    frame["completed_at"] = pd.to_datetime(frame["completed_at"], errors="coerce")
    frame["status"] = frame["status"].astype(str).str.strip().str.lower()
    frame["site"] = frame["site"].astype(str).str.strip()
    frame["issue_category"] = frame["issue_category"].astype(str).str.strip()
    frame["priority"] = frame["priority"].astype(str).str.strip().str.lower()
    frame["work_order_id"] = frame["work_order_id"].astype(str).str.strip()

    if frame["opened_at"].isna().any():
        raise ValueError("One or more rows have an invalid or empty opened_at value.")

    return frame
