"""Tests for the operations data generator."""

from datetime import date
from pathlib import Path

from weekly_report.loader import REQUIRED_COLUMNS, load_operations
from sample_data.generate_operations import generate_operations, write_operations


def test_generator_produces_required_columns_and_multiple_weeks() -> None:
    frame = generate_operations(end_date=date(2027, 1, 3), weeks=8, seed=7)

    assert set(REQUIRED_COLUMNS).issubset(frame.columns)
    assert len(frame) > 50
    assert frame["opened_at"].min().date() <= date(2026, 11, 16)
    assert set(frame["status"]).issubset({"open", "completed"})
    assert frame["site"].nunique() >= 4


def test_write_operations_creates_csv_and_excel(tmp_path: Path) -> None:
    csv_path = tmp_path / "operations.csv"
    xlsx_path = tmp_path / "operations.xlsx"
    write_operations(csv_path, xlsx_path, end_date=date(2027, 1, 3), weeks=6, seed=3)

    csv_frame = load_operations(csv_path)
    xlsx_frame = load_operations(xlsx_path)
    assert len(csv_frame) == len(xlsx_frame)
    assert len(csv_frame) > 0
