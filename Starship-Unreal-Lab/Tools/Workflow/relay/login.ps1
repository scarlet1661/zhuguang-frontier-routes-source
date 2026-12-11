$ErrorActionPreference = 'Stop'
$project = (Resolve-Path (Join-Path $PSScriptRoot '../../../../Starship-Interior')).Path
$evidence = (Resolve-Path (Join-Path $PSScriptRoot '../../../Automation/WorkRelay')).Path
$env:CLAUDE_CONFIG_DIR = Join-Path $env:LOCALAPPDATA 'WayfarerRelay/ClaudeProfile'
$null = New-Item -ItemType Directory -Path $env:CLAUDE_CONFIG_DIR -Force
foreach ($name in 'ANTHROPIC_API_KEY','ANTHROPIC_AUTH_TOKEN','ANTHROPIC_BASE_URL','CLAUDE_CODE_OAUTH_TOKEN') {
    [Environment]::SetEnvironmentVariable($name, $null, 'Process')
}
$dir = Join-Path $env:LOCALAPPDATA 'Claude-Data/claude_pzs8sxrjxfjjc/claude-code'
$exe = Get-ChildItem -Path "$dir/*/*/claude.exe" -File | Sort-Object { [version]$_.Directory.Parent.Name } -Descending | Select-Object -First 1
Set-Location -LiteralPath $project
& $exe.FullName auth login --claudeai
if ($LASTEXITCODE -ne 0) { throw '登录未完成。' }
$account = & $exe.FullName auth status --json | ConvertFrom-Json
if (!$account.loggedIn -or $account.authMethod -ne 'claude.ai' -or $account.subscriptionType -ne 'max') {
    throw '请使用《逐光》绑定的 Claude 个人订阅账号登录。'
}
[IO.File]::WriteAllText((Join-Path $evidence 'claude-login.confirmed'), [DateTimeOffset]::UtcNow.ToString('o'))
Write-Output '逐光的专用 Claude 登录已确认，派工程序会自动继续。'
