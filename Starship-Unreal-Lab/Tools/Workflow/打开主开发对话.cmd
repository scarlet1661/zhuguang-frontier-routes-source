@echo off
setlocal
cd /d "%~dp0..\.." || exit /b 1
set "CLAUDE_CONFIG_DIR=%LOCALAPPDATA%\WayfarerRelay\ClaudeProfile"
set "ANTHROPIC_API_KEY="
set "ANTHROPIC_AUTH_TOKEN="
set "ANTHROPIC_BASE_URL="
set "CLAUDE_CODE_OAUTH_TOKEN="
"%USERPROFILE%\.local\bin\claude.exe" --desktop --resume ddc05744-9e06-4105-9b13-4ff6d34dcd4b
if errorlevel 1 pause
