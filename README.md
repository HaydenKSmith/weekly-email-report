# Weekly operations email report

A scheduled Python job that reads a team's operations spreadsheet, calculates weekly KPIs, and emails a consistent Monday summary with charts and an Excel workbook.

![Weekly operations report for 21–27 December 2026](docs/weekly_operations_report.png)

## Quick start on Windows

Python 3.10 or later is required ([python.org](https://www.python.org/downloads/)).

Double-click `run.bat` in the repository folder. It creates a virtual environment in `.venv`, installs the package, and builds the report for the sample data without sending any email.

When it finishes, open `output\weekly_operations_report.html`.

The rest of this README describes the project in detail, including manual setup for Windows, Linux and macOS.

The figures in this repository describe work orders across several sites: jobs completed, open backlog, turnaround time, and the most common issues at each site. The same pattern fits any operations extract that records when work opened, when it closed, where it happened, and what kind of issue it was.

## The problem

Each Monday, someone on the operations team opens last week's spreadsheet and rebuilds the same report by hand:

1. Filter the rows that belong to the week that just ended.
2. Count completed jobs and the jobs still open.
3. Work out average and median turnaround.
4. Compare those numbers with the previous week.
5. Break down new issues by site.
6. Build charts, paste them into an email, attach a summary workbook, and send it.

That routine is slow, easy to get slightly wrong, and hard to keep consistent when the usual person is away. Column filters drift, chart styles change, and week-over-week comparisons get skipped when time is short.

## The approach

This project turns that Monday routine into one command.

1. **Read** a CSV or Excel extract of work orders.
2. **Compute** KPIs for a Monday–Sunday week, plus the same figures for the week before.
3. **Render** matplotlib charts and a Jinja2 HTML email, with a plain-text fallback.
4. **Write** an Excel workbook with the KPI table, issues by site, and the full work-order list.
5. **Send** the message over SMTP, using settings from environment variables or a `.env` file.
6. **Preview** the same output with `--dry-run`, which writes the HTML email to disk and does not send.

Credentials are never stored in the source. SMTP host, username, password, and recipient addresses come from the environment.

## Before and after

| | Manual Monday report | This reporter |
| --- | --- | --- |
| Data prep | Filter and pivot the spreadsheet by hand | Load the CSV or Excel file and apply the same week rules every time |
| KPIs | Recalculate completions, backlog, and turnaround | Computed from open and completion timestamps |
| Comparison | Often skipped, or done with a calculator | Week-over-week change is part of every run |
| Charts | Rebuilt in a spreadsheet or slide | Four charts rendered with matplotlib |
| Email | Written and formatted from scratch | HTML template plus a plain-text fallback |
| Attachment | Optional, and easy to forget | Excel summary attached on every send |
| Delivery | Depends on who is in that morning | Cron, Task Scheduler, or GitHub Actions can send it |
| Review | Hard to check before sending | `--dry-run` writes the email as an HTML file |

## What the weekly email includes

For the selected week the report shows:

- **Jobs completed**, with the previous week's count and the percentage change
- **Open backlog** at Sunday close: work orders opened on or before that Sunday that were still unfinished at the end of the day
- **Average and median turnaround** in hours for jobs completed during the week
- **Work orders opened** during the week, and how many high-priority jobs remain open
- **Top issues by site**, counted from work orders opened that week
- **Completions by site**
- Trend charts for the last eight weeks

Turnaround is `completed_at - opened_at`. A rise in completions is treated as favourable. A rise in backlog or turnaround is treated as unfavourable.

## Example rendered report

The files in [`examples/`](examples/) were produced from the generated operations extract for the week of 21–27 December 2026:

- [`examples/weekly_operations_report.html`](examples/weekly_operations_report.html) — the email body, with charts beside it
- [`examples/weekly_operations_summary.xlsx`](examples/weekly_operations_summary.xlsx) — the workbook that would be attached
- [`docs/weekly_operations_report.png`](docs/weekly_operations_report.png) — a screenshot of the HTML report

![Weekly operations report for 21–27 December 2026](docs/weekly_operations_report.png)

To rebuild that preview:

```bash
python -m weekly_report \
  --data sample_data/operations.xlsx \
  --week-ending 2026-12-27 \
  --output-dir output \
  --dry-run
```

Open `output/weekly_operations_report.html` in a browser. The charts sit next to the HTML file, so keep the folder together.

## Project layout

```text
.
├── src/weekly_report/          Application package
│   ├── cli.py                  Command-line interface
│   ├── config.py               Environment and .env settings
│   ├── loader.py               CSV and Excel reader
│   ├── metrics.py              Weekly KPIs and week-over-week changes
│   ├── charts.py               Matplotlib charts
│   ├── renderer.py             HTML and plain-text email bodies
│   ├── excel_export.py         Attached summary workbook
│   ├── mailer.py               SMTP delivery
│   ├── pipeline.py             End-to-end report run
│   └── templates/
│       └── weekly_email.html   Jinja2 email template
├── sample_data/
│   ├── generate_operations.py  Builds the operations extract
│   ├── operations.csv          Generated work orders
│   └── operations.xlsx         Same rows in Excel form
├── examples/                   Rendered report for 21–27 December 2026
├── docs/
│   ├── weekly_operations_report.png
│   └── github-actions-schedule.yml
├── tests/                      pytest suite; SMTP is mocked
├── .env.example                SMTP and path settings
├── .github/workflows/tests.yml Test workflow
├── pyproject.toml
├── requirements.txt
└── LICENSE
```

## Requirements

- Python 3.10 or newer
- An SMTP server, only when sending mail. Dry-run needs no mail settings.

## Install

Clone the repository and create a virtual environment:

```bash
git clone https://github.com/HaydenKSmith/weekly-email-report.git
cd weekly-email-report
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

`pip install -r requirements.txt` also installs the runtime libraries. The editable install above is what makes the `weekly-report` command available.

## Configure

Copy the example environment file and edit it:

```bash
cp .env.example .env
```

| Variable | Purpose |
| --- | --- |
| `SMTP_HOST` | Mail server hostname |
| `SMTP_PORT` | Usually `587` for STARTTLS |
| `SMTP_USER` | SMTP username; leave blank if the server does not require login |
| `SMTP_PASSWORD` | SMTP password or app password |
| `SMTP_USE_TLS` | `true` to call STARTTLS before login |
| `EMAIL_FROM` | From address |
| `EMAIL_TO` | One address, or several separated by commas |
| `REPORT_DATA_PATH` | Default CSV or Excel path |
| `REPORT_OUTPUT_DIR` | Folder for charts, HTML preview, and the Excel summary |

`.env` is listed in `.gitignore`. Do not commit it. Command-line flags override the path variables when you pass them.

## Operations data

The reporter expects one row per work order and these columns:

| Column | Meaning |
| --- | --- |
| `work_order_id` | Stable identifier |
| `site` | Location that owns the job |
| `opened_at` | When the job was opened |
| `completed_at` | When the job was closed; empty if it is still open |
| `status` | `open` or `completed` |
| `issue_category` | Equipment, Safety, Access, Parts delay, Documentation, or another label used by the team |
| `priority` | `low`, `medium`, or `high` |

CSV and Excel (`.xlsx`, `.xls`) files are both accepted.

The committed files in `sample_data/` were produced by the generator. Rebuild them with:

```bash
python sample_data/generate_operations.py
```

The generator writes a deterministic extract covering several weeks of work orders across Harbor Yard, Ridge Plant, East Campus, West Hub, and North Depot. Point `--data` at a real export with the same columns when you are ready to use live numbers.

A report week always runs Monday through Sunday. If you omit `--week-ending`, the job uses the most recently completed week. A Monday-morning run therefore covers the week that ended yesterday.

## Run

Preview the email without sending it:

```bash
python -m weekly_report --data sample_data/operations.xlsx --dry-run
```

That writes `output/weekly_operations_report.html`, the four chart PNGs, and `output/weekly_operations_summary.xlsx`.

Send the report for the latest completed week:

```bash
python -m weekly_report --data sample_data/operations.xlsx
```

Useful flags:

```text
--data PATH           CSV or Excel extract
--week-ending DATE    Sunday that closes the report week (YYYY-MM-DD)
--output-dir PATH     Where to write charts, HTML, and Excel
--dry-run             Write files only; do not contact SMTP
--env-file PATH       Alternate dotenv file (default: .env)
```

The same entry points work after install:

```bash
weekly-report --dry-run
python -m weekly_report --help
```

## Test

```bash
pytest
```

The suite covers spreadsheet loading, KPI and week-over-week calculations, chart files, HTML rendering, the Excel workbook, configuration, the command line, and the generator. SMTP is mocked, so tests never send mail.

GitHub Actions runs the same tests on Python 3.10 and 3.12 for every push and pull request. See [`.github/workflows/tests.yml`](.github/workflows/tests.yml).

## Schedule

Run the reporter after the week has closed. Monday morning is the usual slot. Use `--dry-run` once on the machine that will send the mail, confirm the HTML preview, then remove the flag.

### cron

Open the user crontab with `crontab -e` and add a Monday 07:00 job. Use absolute paths so the job does not depend on the current directory:

```cron
0 7 * * 1 cd /opt/weekly-email-report && /opt/weekly-email-report/.venv/bin/weekly-report --data /opt/weekly-email-report/sample_data/operations.xlsx >> /var/log/weekly-report.log 2>&1
```

Replace `/opt/weekly-email-report` with the install path. Keep `.env` in that directory, or export the SMTP variables in the crontab.

### Windows Task Scheduler

1. Open Task Scheduler and choose **Create Basic Task**.
2. Name it `Weekly operations report` and set the trigger to **Weekly**, Monday, at the time the team expects the email.
3. Choose **Start a program**.
4. Program: `C:\weekly-email-report\.venv\Scripts\weekly-report.exe`
5. Arguments: `--data C:\weekly-email-report\sample_data\operations.xlsx`
6. Start in: `C:\weekly-email-report`

The start-in folder matters: the reporter loads `.env` from the working directory. You can also set the SMTP variables as system or user environment variables.

To confirm the task without sending mail, run the same program with `--dry-run` from Command Prompt first.

### GitHub Actions

[`docs/github-actions-schedule.yml`](docs/github-actions-schedule.yml) is a workflow that runs at 07:00 UTC every Monday and can also be started by hand. Copy it to `.github/workflows/weekly-report.yml` after adding these repository secrets:

- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_USER`
- `SMTP_PASSWORD`
- `EMAIL_FROM`
- `EMAIL_TO`

The example reads `sample_data/operations.xlsx` from the repository. For a live extract, store the file in a private location the workflow can download, or run the job on a machine that already has the spreadsheet.

The schedule file lives in `docs/` so a public clone does not attempt to send mail until you opt in.

## Related projects

- [outlook-calendar-to-excel](https://github.com/HaydenKSmith/outlook-calendar-to-excel): Refresh an Excel planning workbook from a shared Outlook calendar.
- [excel-report-automation](https://github.com/HaydenKSmith/excel-report-automation): Consolidate weekly site timesheets from several Excel workbooks into one validated master workbook.
- [excel-to-powerbi](https://github.com/HaydenKSmith/excel-to-powerbi): Clean a messy Excel operations workbook with Power Query and build a star-schema Power BI dashboard.

## License

MIT. See [LICENSE](LICENSE).
