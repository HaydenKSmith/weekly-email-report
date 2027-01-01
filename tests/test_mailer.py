"""Tests for SMTP delivery. The SMTP connection is mocked; nothing is sent."""

from email.message import EmailMessage
from pathlib import Path
from unittest.mock import MagicMock, patch

from weekly_report.config import Settings
from weekly_report.mailer import send_email


def _settings() -> Settings:
    return Settings(
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_user="reporter",
        smtp_password="secret",
        smtp_use_tls=True,
        email_from="reports@example.com",
        email_to=["ops@example.com"],
        data_path=Path("operations.xlsx"),
        output_dir=Path("output"),
    )


def test_send_email_logs_in_and_sends_multipart_message(tmp_path: Path) -> None:
    image = tmp_path / "completions_trend.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\n" + b"fake-png")
    attachment = tmp_path / "weekly_summary.xlsx"
    attachment.write_bytes(b"xlsx-bytes")

    smtp_instance = MagicMock()
    smtp_cm = MagicMock()
    smtp_cm.__enter__.return_value = smtp_instance
    smtp_cm.__exit__.return_value = False

    with patch("weekly_report.mailer.smtplib.SMTP", return_value=smtp_cm) as smtp_cls:
        send_email(
            settings=_settings(),
            subject="Weekly operations report",
            html_body="<p>Hello</p>",
            text_body="Hello",
            inline_images={"completions_trend": image},
            attachments=[attachment],
        )

    smtp_cls.assert_called_once_with("smtp.example.com", 587, timeout=30)
    smtp_instance.starttls.assert_called_once()
    smtp_instance.login.assert_called_once_with("reporter", "secret")
    smtp_instance.send_message.assert_called_once()

    message = smtp_instance.send_message.call_args.args[0]
    assert isinstance(message, EmailMessage)
    assert message["Subject"] == "Weekly operations report"
    assert message["From"] == "reports@example.com"
    assert message["To"] == "ops@example.com"
    assert message.is_multipart()


def test_send_email_skips_login_when_user_is_blank(tmp_path: Path) -> None:
    settings = _settings()
    settings = Settings(**{**settings.__dict__, "smtp_user": "", "smtp_password": ""})

    smtp_instance = MagicMock()
    smtp_cm = MagicMock()
    smtp_cm.__enter__.return_value = smtp_instance
    smtp_cm.__exit__.return_value = False

    with patch("weekly_report.mailer.smtplib.SMTP", return_value=smtp_cm):
        send_email(
            settings=settings,
            subject="Weekly operations report",
            html_body="<p>Hello</p>",
            text_body="Hello",
            inline_images={},
            attachments=[],
        )

    smtp_instance.login.assert_not_called()
    smtp_instance.send_message.assert_called_once()
