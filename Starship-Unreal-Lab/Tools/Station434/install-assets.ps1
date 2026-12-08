#requires -Version 7.0
[CmdletBinding()]
param([switch]$Apply)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$e=Join-Path $lab 'Automation/Evidence/Station434/editor-r1'
$plan=Get-Content -LiteralPath (Join-Path $e 'installation-plan.json') -Raw | ConvertFrom-Json
function Hash([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function AssertNoEditor {
    $busy=@(Get-Process -ErrorAction Stop | Where-Object {$_.ProcessName -in @('UnrealEditor','UnrealEditor-Cmd')})
    if($busy.Count){throw 'An editor is running; preserve its loaded project.'}
}
if(-not (Get-Content -LiteralPath $plan.requiredReleaseAcceptance -Raw | ConvertFrom-Json).passed){throw 'Current ordinary release must pass first'}
$cfg=$plan.config
if((Hash $cfg.target) -ne $cfg.beforeSHA256 -or (Hash $cfg.after) -ne $cfg.afterSHA256){throw 'Configuration changed since the installation plan'}
foreach($row in $plan.files){
    $target=[IO.Path]::GetFullPath($row.target)
    if(-not $target.StartsWith((Join-Path $lab 'Content/Station434/'),[StringComparison]::OrdinalIgnoreCase)){throw 'Unexpected asset destination'}
    if($row.exists -or (Test-Path -LiteralPath $target)){throw ('Refuse to overwrite an unplanned asset: '+$target)}
    if((Hash $row.source) -ne $row.sha256){throw ('Candidate asset changed: '+$row.source)}
}
AssertNoEditor
if(-not $Apply){Write-Output ('Plan verified: '+$plan.files.Count+' additions and DefaultGame.ini only.');exit}
$lease=[IO.File]::Open((Join-Path $lab 'Automation/headless.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
$created=[Collections.Generic.List[string]]::new();$configWritten=$false
$backup=Join-Path $e 'DefaultGame-before.ini'
try{
    AssertNoEditor
    if((Hash $cfg.target) -ne $cfg.beforeSHA256){throw 'Configuration changed before installation'}
    if(Test-Path -LiteralPath $backup){if((Hash $backup) -ne $cfg.beforeSHA256){throw 'Unexpected configuration backup'}}
    else{Copy-Item -LiteralPath $cfg.target -Destination $backup}
    foreach($row in $plan.files){
        if(Test-Path -LiteralPath $row.target){throw 'Asset appeared during installation'}
        [IO.Directory]::CreateDirectory((Split-Path $row.target -Parent)) | Out-Null
        [IO.File]::Copy($row.source,$row.target,$false);$created.Add($row.target)
        if((Hash $row.target) -ne $row.sha256){throw 'Installed asset identity mismatch'}
    }
    Copy-Item -LiteralPath $cfg.after -Destination $cfg.target -Force;$configWritten=$true
    if((Hash $cfg.target) -ne $cfg.afterSHA256){throw 'Installed configuration identity mismatch'}
    @{task='MAIN434';installed=$true;assetCount=$created.Count;files=$plan.files;config=$cfg;backup=$backup;personalSaveAccessed=$false} |
        ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $e 'assets-installed.json') -Encoding utf8NoBOM
    Write-Output ('Installed '+$created.Count+' exact asset/data files and regional configuration.')
}catch{
    if($configWritten -and (Hash $cfg.target) -eq $cfg.afterSHA256){Copy-Item -LiteralPath $backup -Destination $cfg.target -Force}
    foreach($target in $created){
        $row=$plan.files | Where-Object {$_.target -eq $target}
        if((Test-Path -LiteralPath $target) -and (Hash $target) -eq $row.sha256){Remove-Item -LiteralPath $target}
    }
    throw
}finally{$lease.Dispose()}
