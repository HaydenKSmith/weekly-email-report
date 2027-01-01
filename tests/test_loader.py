"""Tests for reading operations spreadsheets."""

from pathlib import Path

import pandas as pd
import pytest

from weekly_report.loader import REQUIRED_COLUMNS, load_operations


def test_load_csv_parses_dates_and_required_columns(operations_csv: Path) -> None:
    frame = load_operations(operations_csv)

    assert list(frame.columns)[: len(REQUIRED_COLUMNS)] == list(REQUIRED_COLUMNS) or set(
        REQUIRED_COLUMNS
    ).issubset(frame.columns)
    assert len(frame) == 9
    assert pd.api.types.is_datetime64_any_dtype(frame["opened_at"])
    assert pd.api.types.is_datetime64_any_dtype(frame["completed_at"])
    assert frame.loc[frame["work_order_id"] == "WO-007", "completed_at"].isna().all()


def test_load_excel_matches_csv_row_count(operations_xlsx: Path) -> None:
    frame = load_operations(operations_xlsx)
    assert len(frame) == 9
    assert set(REQUIRED_COLUMNS).issubset(frame.columns)


def test_missing_file_raises_file_not_found(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist.csv"
    with pytest.raises(FileNotFoundError, match="does-not-exist.csv"):
        load_operations(missing)


def test_missing_required_column_raises_value_error(tmp_path: Path) -> None:
    path = tmp_path / "incomplete.csv"
    pd.DataFrame({"work_order_id": ["WO-1"], "site": ["Harbor Yard"]}).to_csv(
        path, index=False
    )
    with pytest.raises(ValueError, match="missing required columns"):
        load_operations(path)


def test_unsupported_extension_raises_value_error(tmp_path: Path) -> None:
    path = tmp_path / "operations.json"
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported file type"):
        load_operations(path)
