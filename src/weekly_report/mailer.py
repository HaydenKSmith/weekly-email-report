"""Send the weekly report over SMTP."""

from __future__ import annotations

import smtplib
from email.message import EmailMessage
from pathlib import Path

from weekly_report.config import Settings


def send_email(
    settings: Settings,
    subject: str,
    html_body: str,
    text_body: str,
    inline_images: dict[str, Path],
    attachments: list[Path],
) -> None:
    """Send a multipart email with inline charts and file attachments.

    Credentials come from ``settings``, which is populated from the environment.
    """
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.email_from
    message["To"] = ", ".join(settings.email_to)
    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")

    html_part = message.get_payload()[-1]
    for chart_id, image_path in inline_images.items():
        html_part.add_related(
            image_path.read_bytes(),
            maintype="image",
            subtype="png",
            cid=chart_id,
            filename=image_path.name,
        )

    for attachment in attachments:
        message.add_attachment(
            attachment.read_bytes(),
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=attachment.name,
        )

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(message)
