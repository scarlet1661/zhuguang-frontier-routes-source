#requires -Version 7.0
# Fixed A/B experiment on the existing no-native-window preview host only.
param([ValidateSet('Coarse','Diagnose')][string]$Mode='Coarse')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$planPath=Join-Path $lab 'Automation/Evidence/lighting-preview-host.json'
$plan=Get-Content -LiteralPath $planPath -Raw|ConvertFrom-Json
$qa=[IO.Path]::GetFullPath($plan.host)
$allowed=[IO.Path]::GetFullPath((Join-Path ([IO.Path]::GetTempPath()) 'WayfarerStartupQA'))+[IO.Path]::DirectorySeparatorChar
if(-not $qa.StartsWith($allowed)){throw 'Isolated preview host required'}
$busy=Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe' OR Name='UnrealEditor-Cmd.exe'"|Where-Object {$_.CommandLine -and $_.CommandLine.Replace('\','/').Contains($qa.Replace('\','/'))}
if($busy){throw 'QA host busy'}
$config=Join-Path $qa 'Config/DefaultEngine.ini'
$entry=@($plan.files|Where-Object {$_.path -eq 'Config/DefaultEngine.ini'})
if($entry.Count -ne 1 -or (Get-FileHash -LiteralPath $config).Hash -ne $entry[0].sha256){throw 'QA config changed'}
$backup=Join-Path $lab ('Automation/Backups/main131-coarse-test-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $backup|Out-Null
Copy-Item -LiteralPath $config -Destination (Join-Path $backup 'DefaultEngine.ini')
Copy-Item -LiteralPath $planPath -Destination (Join-Path $backup 'lighting-preview-host.json')
$beforeConfig=(Get-FileHash -LiteralPath $config).Hash
$beforePlan=(Get-FileHash -LiteralPath $planPath).Hash
$afterConfig=$null;$afterPlan=$null
try {
    $text=[IO.File]::ReadAllText($config)
    if($text.Contains('[SystemSettings]') -or $text.Contains('r.Shadow.Virtual.NonNanite.IncludeInCoarsePages')){throw 'Unexpected existing override'}
    $override=if($Mode -eq 'Coarse'){"r.Shadow.Virtual.NonNanite.IncludeInCoarsePages=0`n"}else{"r.Shadow.Virtual.NonNanite.NumPageAreaDiagSlots=32`nr.Shadow.Virtual.NonNanite.LargeInstancePageAreaThreshold=512`n"}
    [IO.File]::WriteAllText($config,$text+"`n[SystemSettings]`n"+$override,[Text.UTF8Encoding]::new($false))
    $afterConfig=(Get-FileHash -LiteralPath $config).Hash
    $entry[0].sha256=$afterConfig
    $plan|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $planPath -Encoding utf8NoBOM
    $afterPlan=(Get-FileHash -LiteralPath $planPath).Hash
    & (Join-Path $PSScriptRoot 'Render-LightingPreview.ps1') -Profile Current
    if(-not $?){throw 'Fixed preview failed'}
} finally {
    if($afterConfig -and (Get-FileHash -LiteralPath $config).Hash -eq $afterConfig){Copy-Item -LiteralPath (Join-Path $backup 'DefaultEngine.ini') -Destination $config -Force}
    if($afterPlan -and (Get-FileHash -LiteralPath $planPath).Hash -eq $afterPlan){Copy-Item -LiteralPath (Join-Path $backup 'lighting-preview-host.json') -Destination $planPath -Force}
    if((Get-FileHash -LiteralPath $config).Hash -ne $beforeConfig -or (Get-FileHash -LiteralPath $planPath).Hash -ne $beforePlan){throw 'QA restoration needs inspection; never overwrite later edits'}
    Write-Output ('Exact QA config and manifest restored; backup '+$backup)
}
