@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>nul
if not errorlevel 1 (
  py -3 "server\local_pilots.py" %*
) else (
  python "server\local_pilots.py" %*
)
if errorlevel 1 (
  if "%~1"=="" pause
  exit /b 1
)
