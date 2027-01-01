"""Command-line entry point for the weekly operations reporter."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

from weekly_report.config import load_settings
from weekly_report.pipeline import run_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="weekly-report",
        description=(
            "Build a weekly operations summary from a CSV or Excel extract "
            "and email it, or write the email to disk with --dry-run."
        ),
    )
    parser.add_argument(
        "--data",
        type=Path,
        help="Path to the operations CSV or Excel file. "
        "Defaults to REPORT_DATA_PATH or sample_data/operations.xlsx.",
    )
    parser.add_argument(
        "--week-ending",
        type=_parse_date,
        help="Sunday that closes the report week (YYYY-MM-DD). "
        "Defaults to the most recently completed week.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Folder for charts, the HTML preview, and the Excel summary. "
        "Defaults to REPORT_OUTPUT_DIR or ./output.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Write the HTML email, charts, and Excel file without sending.",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=Path(".env"),
        help="Path to a dotenv file with SMTP settings (default: .env).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        settings = load_settings(env_file=args.env_file, require_smtp=not args.dry_run)
        result = run_report(
            data_path=args.data or settings.data_path,
            week_ending=args.week_ending,
            output_dir=args.output_dir or settings.output_dir,
            dry_run=args.dry_run,
            settings=settings,
        )
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.dry_run:
        print("Dry run complete. No email was sent.")
    else:
        print("Weekly operations report sent.")
    print(f"HTML preview: {result.html_path}")
    print(f"Excel summary: {result.excel_path}")
    print(f"Week ending: {result.week_ending.isoformat()}")
    return 0


def _parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Invalid date '{value}'. Use YYYY-MM-DD."
        ) from exc


if __name__ == "__main__":
    raise SystemExit(main())
