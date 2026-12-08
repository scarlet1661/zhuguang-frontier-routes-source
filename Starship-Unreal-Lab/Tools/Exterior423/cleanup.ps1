param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$labRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $labRoot 'Tools/Workflow/CleanupScope.ps1')
$assetHost=Join-Path $labRoot 'Automation/Work/Exterior423Assets'
$receiptRoot=Join-Path $labRoot 'Automation/Evidence/Exterior423'
$planFile=Join-Path $receiptRoot 'cleanup-plan.json'
Assert-WfHostIdle @($assetHost)
$rows=@()
foreach($name in @('Intermediate','DerivedDataCache')){
    $target=Join-Path $assetHost $name
    if(Test-Path -LiteralPath $target){
        $resolved=Assert-WfGeneratedPath $target $assetHost -Tree
        $files=@(Get-ChildItem -LiteralPath $resolved -Recurse -File -Force)
        $rows+=@{path=$resolved;files=$files.Count;bytes=($files|Measure-Object Length -Sum).Sum}
    }
}
if($Action -eq 'Plan'){
    if(Test-Path -LiteralPath $planFile){throw 'Existing cleanup plan retained'}
    @{task='MAIN423';targets=$rows;preserve='native assets, cooked evidence, test executable, source, logs and hot shared build cache'}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $planFile -Encoding utf8
    Get-Content -LiteralPath $planFile
}else{
    $prior=Get-Content -LiteralPath $planFile -Raw|ConvertFrom-Json
    if($prior.targets.Count -ne $rows.Count){throw 'Cleanup inventory changed'}
    foreach($row in $rows){
        $p=@($prior.targets|Where-Object path -eq $row.path)
        if($p.Count -ne 1 -or $p[0].files -ne $row.files -or $p[0].bytes -ne $row.bytes){throw 'Cleanup target changed'}
        $resolved=Assert-WfGeneratedPath $row.path $assetHost -Tree
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
    @{task='MAIN423';deleted=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;personalSaveAccessed=$false}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $receiptRoot 'cleanup.json') -Encoding utf8
    Get-Content -LiteralPath (Join-Path $receiptRoot 'cleanup.json')
}
