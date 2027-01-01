"""Load SMTP and report settings from environment variables or a .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_DATA_PATH = Path("sample_data/operations.xlsx")
DEFAULT_OUTPUT_DIR = Path("output")


@dataclass
class Settings:
    """Runtime configuration. Secrets stay in the environment, never in code."""

    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    smtp_use_tls: bool
    email_from: str
    email_to: list[str]
    data_path: Path
    output_dir: Path


def load_settings(
    env_file: str | Path | None = ".env",
    require_smtp: bool = True,
) -> Settings:
    """Read settings from the process environment.

    Args:
        env_file: Optional dotenv path. Pass ``None`` to skip file loading.
        require_smtp: When True, SMTP host and addresses must be present.
    """
    if env_file is not None:
        env_path = Path(env_file)
        if env_path.exists():
            load_dotenv(env_path, override=False)

    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    smtp_use_tls = _as_bool(os.getenv("SMTP_USE_TLS", "true"))
    email_from = os.getenv("EMAIL_FROM", "").strip()
    email_to = _split_addresses(os.getenv("EMAIL_TO", ""))
    data_path = Path(os.getenv("REPORT_DATA_PATH", str(DEFAULT_DATA_PATH)))
    output_dir = Path(os.getenv("REPORT_OUTPUT_DIR", str(DEFAULT_OUTPUT_DIR)))

    if require_smtp:
        missing = []
        if not smtp_host:
            missing.append("SMTP_HOST")
        if not email_from:
            missing.append("EMAIL_FROM")
        if not email_to:
            missing.append("EMAIL_TO")
        if missing:
            raise ValueError(
                "Missing required email settings: "
                + ", ".join(missing)
                + ". Copy .env.example to .env and fill in the values."
            )

    return Settings(
        smtp_host=smtp_host,
        smtp_port=smtp_port,
        smtp_user=smtp_user,
        smtp_password=smtp_password,
        smtp_use_tls=smtp_use_tls,
        email_from=email_from,
        email_to=email_to,
        data_path=data_path,
        output_dir=output_dir,
    )


def _split_addresses(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",") if part.strip()]


def _as_bool(raw: str) -> bool:
    return raw.strip().lower() in {"1", "true", "yes", "on"}
