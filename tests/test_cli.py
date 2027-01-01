"""Tests for the command-line interface."""

from pathlib import Path
from unittest.mock import patch

from weekly_report.cli import main


def test_cli_dry_run_exits_zero_and_writes_html(
    operations_csv: Path, tmp_path: Path, capsys
) -> None:
    output_dir = tmp_path / "cli-out"
    code = main(
        [
            "--data",
            str(operations_csv),
            "--week-ending",
            "2026-12-27",
            "--output-dir",
            str(output_dir),
            "--dry-run",
        ]
    )

    captured = capsys.readouterr()
    assert code == 0
    assert (output_dir / "weekly_operations_report.html").exists()
    assert "Dry run" in captured.out


def test_cli_missing_data_file_exits_nonzero(tmp_path: Path, capsys) -> None:
    code = main(
        [
            "--data",
            str(tmp_path / "missing.csv"),
            "--dry-run",
            "--output-dir",
            str(tmp_path / "out"),
        ]
    )
    captured = capsys.readouterr()
    assert code == 1
    assert "missing.csv" in captured.err


def test_cli_send_uses_pipeline(
    operations_csv: Path, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("EMAIL_FROM", "reports@example.com")
    monkeypatch.setenv("EMAIL_TO", "ops@example.com")

    with patch("weekly_report.cli.run_report") as run_mock:
        run_mock.return_value.sent = True
        run_mock.return_value.html_path = tmp_path / "report.html"
        run_mock.return_value.excel_path = tmp_path / "summary.xlsx"
        code = main(
            [
                "--data",
                str(operations_csv),
                "--week-ending",
                "2026-12-27",
                "--output-dir",
                str(tmp_path),
            ]
        )

    assert code == 0
    run_mock.assert_called_once()
    assert run_mock.call_args.kwargs["dry_run"] is False
