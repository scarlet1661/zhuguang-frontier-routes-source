param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$scope=Join-Path $lab 'Automation/Evidence'
$e=Join-Path $scope 'Shipbuilding450'
$run=Get-Content -LiteralPath (Join-Path $e 'native-current.json') -Raw|ConvertFrom-Json
$prior=Get-Content -LiteralPath (Join-Path $scope 'Manufacturing446/native-current.json') -Raw|ConvertFrom-Json
if(!$run.passed -or !$run.hostRestored -or !$prior.passed -or !$prior.hostRestored){throw 'Restored evidence required'}
Assert-WfHostIdle @((Join-Path $env:TEMP 'WayfarerRuntimeBuild/20261029-200714-340daa6c'))
$rows=@();$retainedUnique=@()
foreach($folder in Get-ChildItem -LiteralPath (Join-Path $e 'native') -Directory){
    $proofPath=Join-Path $folder.FullName 'host-restored.json'
    if(!(Test-Path -LiteralPath $proofPath)){continue}
    $proof=Get-Content -LiteralPath $proofPath -Raw|ConvertFrom-Json
    if(!$proof.passed){throw 'Host not restored'}
    foreach($prop in $proof.binaries.PSObject.Properties){
        $name=[IO.Path]::GetFileName($prop.Name)
        $p=Assert-WfGeneratedPath (Join-Path $folder.FullName ('host-rollback/'+$name)) $e
        $hash=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()
        if($hash -ne $prop.Value){throw 'Backup changed'}
        $keep=Join-Path $prior.folder ('host-rollback/'+$name)
        if((Test-Path -LiteralPath $keep) -and $hash -eq (Get-FileHash -LiteralPath $keep).Hash.ToLowerInvariant()){
            $keep=Assert-WfGeneratedPath $keep $scope
            $rows+=@{path=$p;retained=$keep;sha256=$hash;bytes=(Get-Item -LiteralPath $p).Length}
        }else{$retainedUnique+=$p}
    }
}
$plan=Join-Path $e 'cleanup-plan.json'
if($Action -eq 'Plan'){
    if(Test-Path -LiteralPath $plan){throw 'Review existing plan instead'}
    @{task='MAIN450';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;retainedUnique=$retainedUnique;preserve='Identical MAIN446 rollback, unique source/evidence, independent test saves, caches, personal saves, Unity and author assets'}|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
    $saved=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
    if($saved.files.Count -ne $rows.Count){throw 'Plan inventory changed'}
    foreach($row in $rows){if(@($saved.files|Where-Object {$_.path -eq $row.path -and $_.retained -eq $row.retained -and $_.sha256 -eq $row.sha256 -and $_.bytes -eq $row.bytes}).Count -ne 1){throw 'Plan changed'}}
    foreach($row in $rows){$p=Assert-WfGeneratedPath $row.path $e;Remove-Item -LiteralPath $p -Force}
    @{task='MAIN450';files=$rows;bytes=$saved.bytes;retainedUnique=$retainedUnique;personalSaveAccessed=$false}|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $e 'cleanup.json') -Encoding utf8NoBOM
}
