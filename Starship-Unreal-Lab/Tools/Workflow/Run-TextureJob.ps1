#requires -Version 7.0
param([Parameter(Mandatory)][string]$Script,[Parameter(ValueFromRemainingArguments)][string[]]$ScriptArgs)
$ErrorActionPreference='Stop'
$python=Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& $python -B (Join-Path $PSScriptRoot 'resource_budget.py') run texture $python -B -X utf8 (Resolve-Path -LiteralPath $Script).Path @ScriptArgs
exit $LASTEXITCODE
