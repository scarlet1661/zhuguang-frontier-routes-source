param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$scope=Join-Path $lab 'Automation/Evidence'
$e=Join-Path $scope 'Manufacturing447'
$run=Get-Content -LiteralPath (Join-Path $e 'native-current.json') -Raw|ConvertFrom-Json
$prior=Get-Content -LiteralPath (Join-Path $scope 'Manufacturing446/native-current.json') -Raw|ConvertFrom-Json
if(!$run.passed -or !$run.hostRestored -or !$prior.passed -or !$prior.hostRestored){throw 'Restored evidence required'}
Assert-WfHostIdle @((Join-Path $env:TEMP 'WayfarerRuntimeBuild/20261029-200714-340daa6c'))
$proof=Get-Content -LiteralPath (Join-Path $run.folder 'host-restored.json') -Raw|ConvertFrom-Json
$rows=@()
foreach($prop in $proof.binaries.PSObject.Properties){
    $name=[IO.Path]::GetFileName($prop.Name)
    $p=Assert-WfGeneratedPath (Join-Path $run.folder ('host-rollback/'+$name)) $e
    $keep=Assert-WfGeneratedPath (Join-Path $prior.folder ('host-rollback/'+$name)) $scope
    $hash=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()
    if($hash -ne $prop.Value -or $hash -ne (Get-FileHash -LiteralPath $keep).Hash.ToLowerInvariant()){throw 'Not an identical backup'}
    $rows+=@{path=$p;retained=$keep;sha256=$hash;bytes=(Get-Item -LiteralPath $p).Length}
}
$plan=Join-Path $e 'cleanup-plan.json'
if($Action -eq 'Plan'){
    if(Test-Path -LiteralPath $plan){throw 'Review existing plan instead'}
    @{task='MAIN447';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;preserve='One identical MAIN446 rollback; all source recovery, unique evidence, hot caches, synthetic profiles, personal saves, Unity and author assets'}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
    $saved=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
    if($saved.files.Count -ne $rows.Count){throw 'Plan inventory changed'}
    foreach($row in $rows){if(@($saved.files|Where-Object {$_.path -eq $row.path -and $_.retained -eq $row.retained -and $_.sha256 -eq $row.sha256 -and $_.bytes -eq $row.bytes}).Count -ne 1){throw 'Plan changed'}}
    foreach($row in $rows){$p=Assert-WfGeneratedPath $row.path $e;Remove-Item -LiteralPath $p -Force}
    @{task='MAIN447';files=$rows;bytes=$saved.bytes;personalSaveAccessed=$false}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $e 'cleanup.json') -Encoding utf8NoBOM
}
