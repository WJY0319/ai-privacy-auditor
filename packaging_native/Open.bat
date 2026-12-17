@echo off
setlocal
cd /d "%~dp0" || exit /b 1
"runtime\Auditor.exe" %*
if not errorlevel 1 exit /b 0
if "%~1"=="" (
  powershell.exe -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.MessageBox]::Show('Startup failed. Extract the whole ZIP and keep runtime beside Open.bat. See the console for details.', 'AI Privacy Auditor')"
  pause
)
exit /b 1
