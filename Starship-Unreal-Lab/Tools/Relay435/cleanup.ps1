param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Relay435'
$run=Join-Path $e 'native/20261110-191502-381825'
$keep=Join-Path $e 'native/20261110-190919-990478/host-rollback'
$proof=Get-Content -LiteralPath (Join-Path $run 'host-restored.json') -Raw|ConvertFrom-Json
if(!$proof.passed){throw 'Host restoration required'}
$cpuHost=Join-Path $env:LOCALAPPDATA 'Temp/WayfarerRuntimeBuild/20261029-200714-340daa6c'
Assert-WfHostIdle @($cpuHost)
$root=Assert-WfGeneratedPath (Join-Path $run 'host-rollback') $e -Tree
$rows=@()
foreach($file in Get-ChildItem -LiteralPath $root -File){
    $retained=Join-Path $keep $file.Name
    if(!(Test-Path -LiteralPath $retained)){continue}
    $hash=(Get-FileHash -LiteralPath $file.FullName).Hash.ToLowerInvariant()
    if($hash -ne (Get-FileHash -LiteralPath $retained).Hash.ToLowerInvariant()){continue}
    $source=@($proof.binaries.PSObject.Properties|Where-Object {([IO.Path]::GetFileName($_.Name)) -eq $file.Name -and $_.Value -eq $hash})
    if($source.Count -ne 1 -or !$source[0].Name.StartsWith($cpuHost+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Unexpected restored source'}
    if((Get-FileHash -LiteralPath $source[0].Name).Hash.ToLowerInvariant() -ne $hash){throw 'Restored source changed'}
    $rows+=@{path=$file.FullName;bytes=$file.Length;sha256=$hash;retained=$retained}
}
$plan=Join-Path $e 'cleanup-plan.json'
if($Action -eq 'Plan'){
    if(Test-Path -LiteralPath $plan){throw 'Plan exists; inspect before applying'}
    @{task='MAIN435';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;preserve='Complete original rollback, all failure evidence, source, assets, hot cache, Unity and personal saves'}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
    $p=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
    if($p.files.Count -ne $rows.Count){throw 'Inventory changed'}
    foreach($row in $rows){
        $match=@($p.files|Where-Object {$_.path -eq $row.path -and $_.sha256 -eq $row.sha256 -and $_.bytes -eq $row.bytes})
        if($match.Count -ne 1){throw 'Plan changed'}
        $safe=Assert-WfGeneratedPath $row.path $e;Remove-Item -LiteralPath $safe -Force
    }
    @{task='MAIN435';files=$rows;bytes=$p.bytes;personalSaveAccessed=$false}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $e 'cleanup.json') -Encoding utf8NoBOM
}
@{action=$Action;files=$rows.Count;bytes=($rows|Measure-Object bytes -Sum).Sum}|ConvertTo-Json -Compress
