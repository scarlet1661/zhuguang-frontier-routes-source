param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Specialization444'
$current=Get-Content -LiteralPath (Join-Path $e 'native-current.json') -Raw | ConvertFrom-Json
if(!$current.passed -or !$current.hostRestored){throw 'Successful restored native run required'}
$keep=Join-Path $current.folder 'host-rollback'
$hostRoot=Join-Path $env:TEMP 'WayfarerRuntimeBuild/20261029-200714-340daa6c'
Assert-WfHostIdle @($hostRoot)
$rows=@()
foreach($run in @('20261110-225456-660025','20261110-225755-692626')){
    $dir=Join-Path $e ('native/'+$run)
    $proof=Get-Content -LiteralPath (Join-Path $dir 'host-restored.json') -Raw | ConvertFrom-Json
    if(!$proof.passed){throw 'Prior native host restoration missing'}
    foreach($prop in $proof.binaries.PSObject.Properties){
        $name=[IO.Path]::GetFileName($prop.Name)
        $p=Assert-WfGeneratedPath (Join-Path $dir ('host-rollback/'+$name)) $e
        $retained=Assert-WfGeneratedPath (Join-Path $keep $name) $e
        $hash=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()
        if($hash -ne $prop.Value -or $hash -ne (Get-FileHash -LiteralPath $retained).Hash.ToLowerInvariant()){throw 'Backup identity differs'}
        $rows+=@{path=$p;retained=$retained;sha256=$hash;bytes=(Get-Item -LiteralPath $p).Length}
    }
}
$plan=Join-Path $e 'cleanup-plan.json'
if($Action -eq 'Plan'){
    if(Test-Path -LiteralPath $plan){throw 'Existing cleanup plan must be inspected'}
    @{task='MAIN444';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;preserve='One identical rollback, all unique evidence, synthetic campaign states, hot build cache, r4 candidate, desktop437, personal saves, Unity and author packages'} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
    $saved=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
    if($saved.files.Count -ne $rows.Count){throw 'Plan inventory changed'}
    foreach($row in $rows){
        if(@($saved.files|Where-Object {$_.path -eq $row.path -and $_.retained -eq $row.retained -and $_.sha256 -eq $row.sha256 -and $_.bytes -eq $row.bytes}).Count -ne 1){throw 'Cleanup plan changed'}
    }
    foreach($row in $rows){$p=Assert-WfGeneratedPath $row.path $e;Remove-Item -LiteralPath $p -Force}
    @{task='MAIN444';files=$rows;bytes=$saved.bytes;personalSaveAccessed=$false} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $e 'cleanup.json') -Encoding utf8NoBOM
}
@{action=$Action;files=$rows.Count;bytes=($rows|Measure-Object bytes -Sum).Sum}|ConvertTo-Json -Compress
