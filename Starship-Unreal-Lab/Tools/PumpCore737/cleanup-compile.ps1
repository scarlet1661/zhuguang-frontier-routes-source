param([switch]$Apply,[switch]$LockerDisplay)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$evidence=Join-Path $lab 'Automation/Evidence/PumpCore737'
$privateA=Join-Path $lab 'Automation/Work/Pump737Native'
$privateB=Join-Path ([IO.Path]::GetTempPath()) 'WayfarerC02Verify737'
$verifyName='native-737/result.json'
$hosts=@($privateA,$privateB)
if($LockerDisplay){
    $evidence=Join-Path $lab 'Automation/Evidence/LockerDisplay746'
    $verifyName='native-746/result.json'
    $hosts=@((Join-Path ([IO.Path]::GetTempPath()) 'WayfarerC02Verify746'))
}
$planFile=Join-Path $evidence 'compile-cleanup-plan.json'
$receipt=Join-Path $evidence 'compile-cleanup.json'
if(Test-Path -LiteralPath $receipt){return}
if(!(Get-Content -LiteralPath (Join-Path $evidence $verifyName) -Raw | ConvertFrom-Json).passed){throw 'Keep the build for investigation'}
Assert-WfHostIdle $hosts
$rows=@(foreach($dir in $hosts){
    foreach($sub in @('Intermediate','Plugins/WayfarerRuntime/Intermediate')){
        $path=Assert-WfGeneratedPath -Path (Join-Path $dir $sub) -Root $dir -Tree
        $measure=Get-ChildItem -LiteralPath $path -Recurse -Force -File | Measure-Object -Property Length -Sum
        [ordered]@{path=$path;files=$measure.Count;bytes=[long]$measure.Sum}
    }
})
$serial=ConvertTo-Json -InputObject $rows -Depth 3
if(!$Apply){
    [IO.File]::WriteAllText($planFile,$serial)
    Write-Output $serial
    return
}
if([IO.File]::ReadAllText($planFile) -cne $serial){throw 'Build debris differs from the reviewed inventory'}
foreach($row in $rows){Remove-Item -LiteralPath $row.path -Recurse -Force}
$total=($rows | ForEach-Object {$_.bytes} | Measure-Object -Sum).Sum
if(@($rows|Where-Object {Test-Path -LiteralPath $_.path}).Count){throw 'Incomplete cleanup'}
@{completed=$true;bytes=$total;onlyPrivateIntermediates=$true;plan=$planFile}|ConvertTo-Json|Set-Content -LiteralPath $receipt -Encoding utf8NoBOM
Write-Output "$total bytes of private intermediate products removed"
