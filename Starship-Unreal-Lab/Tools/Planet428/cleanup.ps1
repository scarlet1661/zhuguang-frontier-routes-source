param([ValidateSet('Plan','Apply')][string]$Action='Plan',[ValidatePattern('^[a-z0-9-]{1,24}$')][string]$Batch='initial')
$ErrorActionPreference='Stop'
$labRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $labRoot 'Tools/Workflow/CleanupScope.ps1')
$evidenceRoot=Join-Path $labRoot 'Automation/Evidence/Planet428'
$nativeRoot=Join-Path $evidenceRoot 'native'
$retainedRoot=Join-Path $nativeRoot '20261110-143649-969076/host-rollback'
$cpuHost=Join-Path $env:LOCALAPPDATA 'Temp/WayfarerRuntimeBuild/20261029-200714-340daa6c'
Assert-WfHostIdle @($cpuHost)
$rows=@()
foreach($run in Get-ChildItem -LiteralPath $nativeRoot -Directory){
    $report=Join-Path $run.FullName 'host-restored.json'
    $backup=Join-Path $run.FullName 'host-rollback'
    if(!(Test-Path -LiteralPath $report) -or !(Test-Path -LiteralPath $backup) -or [IO.Path]::GetFullPath($backup) -eq [IO.Path]::GetFullPath($retainedRoot)){continue}
    $r=Get-Content -LiteralPath $report -Raw|ConvertFrom-Json
    if(!$r.passed){throw 'Host was not restored'}
    foreach($p in Get-ChildItem -LiteralPath (Assert-WfGeneratedPath $backup $evidenceRoot -Tree) -File){
        $keep=Join-Path $retainedRoot $p.Name
        if(!(Test-Path -LiteralPath $keep)){continue}
        $digest=(Get-FileHash -LiteralPath $p.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        if($digest -ne (Get-FileHash -LiteralPath $keep -Algorithm SHA256).Hash.ToLowerInvariant()){continue}
        $entries=@($r.files.PSObject.Properties|Where-Object {([IO.Path]::GetFileName($_.Name)) -eq $p.Name -and $_.Value -eq $digest})
        if($entries.Count -ne 1 -or (Get-FileHash -LiteralPath $entries[0].Name -Algorithm SHA256).Hash.ToLowerInvariant() -ne $digest){throw 'Restored host binary no longer matches rollback'}
        $rows+=@{path=$p.FullName;bytes=$p.Length;sha256=$digest;retained=$keep}
    }
}
$planName=if($Batch -eq 'initial'){'cleanup-plan.json'}else{"cleanup-$Batch-plan.json"}
$receiptName=if($Batch -eq 'initial'){'cleanup.json'}else{"cleanup-$Batch.json"}
$planFile=Join-Path $evidenceRoot $planName
if($Action -eq 'Plan'){
    if(Test-Path -LiteralPath $planFile){throw 'Existing plan retained'}
    @{task='MAIN428';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;preserve='one complete rollback, all failed/passed logs and reports, native assets, test binaries, hot caches, source and synthetic evidence'}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $planFile -Encoding utf8
}else{
    $plan=Get-Content -LiteralPath $planFile -Raw|ConvertFrom-Json
    if($plan.files.Count -ne $rows.Count){throw 'Cleanup inventory changed'}
    foreach($row in $rows){
        $old=@($plan.files|Where-Object path -eq $row.path)
        if($old.Count -ne 1 -or $old[0].sha256 -ne $row.sha256 -or $old[0].bytes -ne $row.bytes){throw 'Cleanup plan differs'}
        $resolved=Assert-WfGeneratedPath $row.path $evidenceRoot
        Remove-Item -LiteralPath $resolved -Force
    }
    @{task='MAIN428';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;personalSaveAccessed=$false}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $evidenceRoot $receiptName) -Encoding utf8
}
@{action=$Action;files=$rows.Count;bytes=($rows|Measure-Object bytes -Sum).Sum}|ConvertTo-Json -Compress
