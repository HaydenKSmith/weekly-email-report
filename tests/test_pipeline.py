"""End-to-end pipeline tests, including dry-run and mocked send."""

from datetime import date
from pathlib import Path
from unittest.mock import patch

from weekly_report.pipeline import run_report


def test_dry_run_writes_html_charts_and_excel_without_smtp(
    operations_csv: Path, tmp_path: Path
) -> None:
    output_dir = tmp_path / "out"

    with patch("weekly_report.pipeline.send_email") as send_mock:
        result = run_report(
            data_path=operations_csv,
            week_ending=date(2026, 12, 27),
            output_dir=output_dir,
            dry_run=True,
        )

    send_mock.assert_not_called()
    assert result.html_path.exists()
    assert result.excel_path.exists()
    assert result.html_path.read_text(encoding="utf-8").count("<img") >= 4
    assert result.sent is False


def test_send_path_calls_mailer_with_rendered_bodies(
    operations_xlsx: Path, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "reporter")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    monkeypatch.setenv("EMAIL_FROM", "reports@example.com")
    monkeypatch.setenv("EMAIL_TO", "ops@example.com")

    with patch("weekly_report.pipeline.send_email") as send_mock:
        result = run_report(
            data_path=operations_xlsx,
            week_ending=date(2026, 12, 27),
            output_dir=tmp_path / "out",
            dry_run=False,
        )

    send_mock.assert_called_once()
    kwargs = send_mock.call_args.kwargs
    assert "Weekly operations report" in kwargs["subject"]
    assert "Jobs completed" in kwargs["html_body"]
    assert result.sent is True
