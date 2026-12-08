@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>nul
if not errorlevel 1 (
  py -3 server\host.py
) else (
  python server\host.py
)
if errorlevel 1 pause
