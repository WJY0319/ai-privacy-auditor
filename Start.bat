@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto ready
py -3.13 -m venv .venv
if not errorlevel 1 goto ready
python -c "import sys; sys.exit(sys.version_info < (3,13))"
if errorlevel 1 (
  echo Install Python 3.13 from python.org first.
  exit /b 1
)
python -m venv .venv
if errorlevel 1 exit /b 1
:ready
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import sys; sys.exit(sys.version_info < (3,13))"
if errorlevel 1 exit /b 1
fc /b requirements-lock.txt .venv\installed.txt >nul 2>&1
if not errorlevel 1 goto installed
"%PY%" -m pip install -r requirements-lock.txt
if errorlevel 1 exit /b 1
copy /y requirements-lock.txt .venv\installed.txt >nul
:installed
"%PY%" -m pip check
if errorlevel 1 exit /b 1
if "%~1"=="--check" (
  "%PY%" -c "from auditor.app import app; import pypdf; print(app.title, app.version)"
  exit /b
)
echo Open http://127.0.0.1:8769/ - Press Ctrl+C to stop.
"%PY%" -m uvicorn auditor.app:app --host 127.0.0.1 --port 8769 --no-access-log
exit /b %errorlevel%
