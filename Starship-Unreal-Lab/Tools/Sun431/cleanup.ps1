param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$labRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $labRoot 'Tools/Workflow/CleanupScope.ps1')
$evidenceRoot=Join-Path $labRoot 'Automation/Evidence/Sun431'
$run=Join-Path $evidenceRoot 'native/20261110-165158-226311'
$retainedRoot=Join-Path $labRoot 'Automation/Evidence/Planet428/native/20261110-143649-969076/host-rollback'
$cpuHost=Join-Path $env:LOCALAPPDATA 'Temp/WayfarerRuntimeBuild/20261029-200714-340daa6c'
Assert-WfHostIdle @($cpuHost)
$proof=Get-Content -LiteralPath (Join-Path $run 'host-restored.json') -Raw|ConvertFrom-Json
if(!$proof.passed){throw 'CPU host not restored'}
$rows=@()
$backup=Assert-WfGeneratedPath (Join-Path $run 'host-rollback') $evidenceRoot -Tree
foreach($file in Get-ChildItem -LiteralPath $backup -File){
    $keep=Join-Path $retainedRoot $file.Name
    if(!(Test-Path -LiteralPath $keep)){continue}
    $digest=(Get-FileHash -LiteralPath $file.FullName).Hash.ToLowerInvariant()
    if($digest -ne (Get-FileHash -LiteralPath $keep).Hash.ToLowerInvariant()){continue}
    $entries=@($proof.files.PSObject.Properties|Where-Object {([IO.Path]::GetFileName($_.Name)) -eq $file.Name -and $_.Value -eq $digest})
    if($entries.Count -ne 1 -or !$entries[0].Name.StartsWith($cpuHost+'\',[StringComparison]::OrdinalIgnoreCase) -or (Get-FileHash -LiteralPath $entries[0].Name).Hash.ToLowerInvariant() -ne $digest){throw 'Restored binary differs'}
    $rows+=@{path=$file.FullName;bytes=$file.Length;sha256=$digest;retained=$keep}
}
$planFile=Join-Path $evidenceRoot 'cleanup-plan.json'
if($Action -eq 'Plan'){
    if(Test-Path -LiteralPath $planFile){throw 'Existing plan retained'}
    @{task='MAIN431';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;preserve='complete rollback, ordinary candidate, installed version, sources, frozen art, logs, evidence, hot caches'}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $planFile -Encoding utf8
}else{
    $plan=Get-Content -LiteralPath $planFile -Raw|ConvertFrom-Json
    if($rows.Count -ne $plan.files.Count){throw 'Inventory changed'}
    foreach($row in $rows){
        $old=@($plan.files|Where-Object path -eq $row.path)
        if($old.Count -ne 1 -or $old[0].sha256 -ne $row.sha256 -or $old[0].bytes -ne $row.bytes){throw 'Plan changed'}
        $checked=Assert-WfGeneratedPath $row.path $evidenceRoot
        Remove-Item -LiteralPath $checked -Force
    }
    @{task='MAIN431';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;personalSaveAccessed=$false}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $evidenceRoot 'cleanup.json') -Encoding utf8
}
@{action=$Action;files=$rows.Count;bytes=($rows|Measure-Object bytes -Sum).Sum}|ConvertTo-Json -Compress
