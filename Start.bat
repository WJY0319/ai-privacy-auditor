@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto ready
py -3.13 -m venv .venv
if not errorlevel 1 goto ready
python -c "import sys; sys.exit(sys.version_info < (3,13))"
if errorlevel 1 (
  echo Install Python 3.13 from python.org first.
  goto failed
)
python -m venv .venv
if errorlevel 1 goto failed
:ready
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import sys; sys.exit(sys.version_info < (3,13))"
if errorlevel 1 goto failed
fc /b requirements-lock.txt .venv\installed.txt >nul 2>&1
if not errorlevel 1 goto installed
"%PY%" -m pip install -r requirements-lock.txt
if errorlevel 1 goto failed
copy /y requirements-lock.txt .venv\installed.txt >nul
:installed
"%PY%" -m pip check
if errorlevel 1 goto failed
"%PY%" -m auditor.launch %*
if errorlevel 1 goto failed
exit /b 0
:failed
echo Startup failed. Check Python 3.13 and the messages above.
if "%~1"=="" pause
exit /b 1
