"""Tests for environment-based configuration."""

from pathlib import Path

import pytest

from weekly_report.config import load_settings


def test_load_settings_reads_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "reporter")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    monkeypatch.setenv("SMTP_USE_TLS", "true")
    monkeypatch.setenv("EMAIL_FROM", "reports@example.com")
    monkeypatch.setenv("EMAIL_TO", "ops@example.com, leads@example.com")
    monkeypatch.setenv("REPORT_DATA_PATH", str(tmp_path / "operations.xlsx"))

    settings = load_settings(env_file=None)

    assert settings.smtp_host == "smtp.example.com"
    assert settings.smtp_port == 587
    assert settings.smtp_use_tls is True
    assert settings.email_to == ["ops@example.com", "leads@example.com"]
    assert settings.data_path == tmp_path / "operations.xlsx"


def test_dry_run_does_not_require_smtp_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for key in (
        "SMTP_HOST",
        "SMTP_PORT",
        "SMTP_USER",
        "SMTP_PASSWORD",
        "EMAIL_FROM",
        "EMAIL_TO",
    ):
        monkeypatch.delenv(key, raising=False)

    settings = load_settings(env_file=None, require_smtp=False)
    assert settings.smtp_host == ""
    assert settings.email_to == []


def test_missing_smtp_settings_raise_when_sending(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for key in ("SMTP_HOST", "EMAIL_FROM", "EMAIL_TO"):
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(ValueError, match="SMTP_HOST"):
        load_settings(env_file=None, require_smtp=True)
