@echo off
REM Double-click this file to set up Python and run the sample.
setlocal
cd /d "%~dp0"

set "PY="
where py >nul 2>&1 && set "PY=py -3"
if not defined PY (
    where python >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo Python 3.10 or later was not found. Install it from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH" during setup, then run this file again.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment in .venv ...
    %PY% -m venv .venv
    if errorlevel 1 goto :failed
)

echo Installing requirements ...
"%~dp0.venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check .
if errorlevel 1 goto :failed

echo.
"%~dp0.venv\Scripts\python.exe" -m weekly_report --data sample_data\operations.xlsx --dry-run

echo.
if errorlevel 1 goto :failed
echo Done. Open output\weekly_operations_report.html
pause
exit /b 0

:failed
echo.
echo Something went wrong. See the messages above.
pause
exit /b 1
