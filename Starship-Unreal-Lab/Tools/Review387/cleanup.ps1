param([switch]$Execute)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$evidence=Join-Path $lab 'Automation/Evidence/Review387'
$target=Join-Path $lab 'Builds/Wayfarer-Playable-387-audit-r1'
$copy=Join-Path $evidence 'u12_checks_cpu.js'
$planPath=Join-Path $evidence 'cleanup-local-plan.json'
$installed=Get-Content -LiteralPath (Join-Path $evidence 'normal/installed.json') -Raw | ConvertFrom-Json
if(!$installed.installed -or $installed.version -ne 387){throw 'Accepted replacement must be installed before deleting failed program copy'}
if(!$Execute){
 $resolved=Assert-WfGeneratedPath $target (Join-Path $lab 'Builds') -Tree
 $null=Assert-WfGeneratedPath $copy $evidence
 $files=@(Get-ChildItem -LiteralPath $resolved -File -Recurse; Get-Item -LiteralPath $copy)
 $rows=@($files | ForEach-Object {[ordered]@{path=$_.FullName;bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash}})
 [ordered]@{target=$resolved;copy=$copy;files=$rows;bytes=($files|Measure-Object Length -Sum).Sum;reason='Superseded failed-capture program copy and disposable browser checker; preserve failure logs, screenshots, source and current/rollback clients'} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $planPath -Encoding utf8
 Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json | Select-Object target,copy,bytes,reason | ConvertTo-Json
 exit
}
$plan=Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json
$resolved=Assert-WfGeneratedPath $plan.target (Join-Path $lab 'Builds') -Tree
if($resolved -ne [IO.Path]::GetFullPath($target) -or $plan.copy -ne $copy){throw 'Unexpected cleanup scope'}
$null=Assert-WfGeneratedPath $copy $evidence
Assert-WfHostIdle @($resolved)
$actual=@(Get-ChildItem -LiteralPath $resolved -File -Recurse; Get-Item -LiteralPath $copy)
if($actual.Count -ne $plan.files.Count){throw 'Cleanup file set changed'}
foreach($item in $plan.files){if((Get-FileHash -LiteralPath $item.path -Algorithm SHA256).Hash -ne $item.sha256){throw 'Cleanup file changed'}}
if(!(Test-Path -LiteralPath (Join-Path $evidence 'terminal-audit-r1/shipping/720/phase-112.json')) -or !(Test-Path -LiteralPath (Join-Path $evidence 'browser.json'))){throw 'Evidence missing'}
Remove-Item -LiteralPath $resolved -Recurse -Force
Remove-Item -LiteralPath $copy -Force
[ordered]@{completed=$true;bytesRemoved=$plan.bytes;deleted=@($resolved,$copy);failureEvidencePreserved=$true;personalSaveAccessed=$false} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $evidence 'cleanup-local-result.json') -Encoding utf8
Get-Content -LiteralPath (Join-Path $evidence 'cleanup-local-result.json')
