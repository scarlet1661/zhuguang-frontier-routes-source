param([switch]$Apply)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$evidence=Join-Path $lab 'Automation/Evidence/Orders359'
$planPath=Join-Path $evidence 'cleanup-plan.json'
$plan=Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json
if($plan.task -ne 'MAIN359' -or $plan.scope -ne $lab -or $plan.role -ne 'redundant-successful-test-captures'){throw 'Unexpected cleanup plan'}
$candidate=Join-Path $lab 'Builds/Wayfarer-Playable-359-r2'
$fixtureRoot=Join-Path $candidate 'Windows/WayfarerCandidate/Automation/Verification'
foreach($a in $plan.actions){
    $p=Assert-WfGeneratedPath $a.path $fixtureRoot
    $copy=Assert-WfGeneratedPath $a.canonical (Join-Path $evidence 'shipping-r2')
    if([IO.Path]::GetExtension($p) -ne '.png' -or [IO.Path]::GetFileName($p) -ne [IO.Path]::GetFileName($copy)){throw 'Only matching capture copies allowed'}
    if((Get-Item -LiteralPath $p).Length -ne $a.bytes -or (Get-FileHash -LiteralPath $p).Hash -ne $a.sha256 -or (Get-FileHash -LiteralPath $copy).Hash -ne $a.sha256){throw 'Capture changed'}
}
$result=[pscustomobject]@{task='MAIN359';planSHA256=(Get-FileHash -LiteralPath $planPath).Hash;files=$plan.actions.Count;bytes=($plan.actions | Measure-Object bytes -Sum).Sum;completed=$false;personalSaveAccessed=$false}
if($Apply){
    Assert-WfHostIdle @($candidate)
    foreach($a in $plan.actions){Remove-Item -LiteralPath $a.path}
    $result.completed=$true
    $result | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'cleanup-result.json') -Encoding utf8
}
$result | ConvertTo-Json
