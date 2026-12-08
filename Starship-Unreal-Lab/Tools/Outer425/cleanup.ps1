param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$labRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $labRoot 'Tools/Workflow/CleanupScope.ps1')
$receiptRoot=Join-Path $labRoot 'Automation/Evidence/Outer425'
$nativeHost='C:\Users\A\AppData\Local\Temp\WayfarerRuntimeBuild\20261029-200714-340daa6c'
Assert-WfHostIdle @($nativeHost)
$rows=@()
foreach($name in @('20261110-125127-549130','20261110-125440-485097','20261110-125600-036252','20261110-125917-632043')){
    $run=Join-Path $receiptRoot ('native/'+$name)
    $proof=Get-Content -LiteralPath (Join-Path $run 'host-restored.json') -Raw|ConvertFrom-Json
    if(!$proof.passed){throw 'Host restoration not complete'}
    foreach($entry in $proof.files.PSObject.Properties){
        if(!$entry.Name.StartsWith($nativeHost+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Wrong host'}
        if((Get-FileHash -LiteralPath $entry.Name).Hash.ToLowerInvariant() -ne $entry.Value){throw 'Restored host changed'}
    }
    $target=Assert-WfGeneratedPath (Join-Path $run 'host-rollback') $run -Tree
    $files=@(Get-ChildItem -LiteralPath $target -File -Recurse -Force)
    $rows+=@{path=$target;files=$files.Count;bytes=($files|Measure-Object Length -Sum).Sum;role='restored host duplicate binaries'}
}
$planFile=Join-Path $receiptRoot 'cleanup-plan.json'
if($Action -eq 'Plan'){
    if(Test-Path -LiteralPath $planFile){throw 'Existing plan retained'}
    @{task='MAIN425';targets=$rows;preserve='source, evidence, user profiles, author packages, Unity, current desktop and MAIN424 rollback, hot caches'}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $planFile -Encoding utf8
}else{
    $plan=Get-Content -LiteralPath $planFile -Raw|ConvertFrom-Json
    if($plan.targets.Count -ne $rows.Count){throw 'Inventory changed'}
    foreach($row in $rows){
        $old=@($plan.targets|Where-Object path -eq $row.path)
        if($old.Count -ne 1 -or $old[0].files -ne $row.files -or $old[0].bytes -ne $row.bytes){throw 'Target changed'}
        $checked=Assert-WfGeneratedPath $row.path (Split-Path $row.path -Parent) -Tree
        Remove-Item -LiteralPath $checked -Recurse -Force
    }
    @{task='MAIN425';deleted=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;personalSaveAccessed=$false}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $receiptRoot 'cleanup.json') -Encoding utf8
}
Write-Output ($rows|Measure-Object bytes -Sum).Sum
