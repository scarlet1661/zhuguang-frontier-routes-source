param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$scope=Join-Path $lab 'Automation/Evidence'
$e=Join-Path $scope 'Cold470'
$current=Get-Content -LiteralPath (Join-Path $e 'native-current.json') -Raw|ConvertFrom-Json
$prior=Get-Content -LiteralPath (Join-Path $scope 'Manufacturing446/native-current.json') -Raw|ConvertFrom-Json
if(!$current.passed -or !$current.hostRestored -or !$prior.passed -or !$prior.hostRestored){throw 'Need complete restoration receipts'}
Assert-WfHostIdle @((Join-Path $env:TEMP 'WayfarerRuntimeBuild/20261029-200714-340daa6c'))
$rows=@();$unique=@()
foreach($folder in Get-ChildItem -LiteralPath (Join-Path $e 'native') -Directory){
$proof=Get-Content -LiteralPath (Join-Path $folder.FullName 'host-restored.json') -Raw|ConvertFrom-Json
if(!$proof.passed){throw 'Host not restored'}
foreach($prop in $proof.binaries.PSObject.Properties){
 $name=[IO.Path]::GetFileName($prop.Name)
 $p=Assert-WfGeneratedPath (Join-Path $folder.FullName ('host-rollback/'+$name)) $e
 $hash=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()
 if($hash -ne $prop.Value -or $hash -ne (Get-FileHash -LiteralPath $prop.Name).Hash.ToLowerInvariant()){throw 'Restored host differs'}
 $keep=Join-Path $prior.folder ('host-rollback/'+$name)
 if((Test-Path -LiteralPath $keep) -and $hash -eq (Get-FileHash -LiteralPath $keep).Hash.ToLowerInvariant()){
  $keep=Assert-WfGeneratedPath $keep $scope
  $rows+=@{path=$p;retained=$keep;sha256=$hash;bytes=(Get-Item -LiteralPath $p).Length}
 }else{$unique+=$p}
}
}
$plan=Join-Path $e 'cleanup-plan.json'
$record=@{task='MAIN470';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;retainedUnique=$unique;personalSaveAccessed=$false}
if($Action -eq 'Plan'){
 if(Test-Path -LiteralPath $plan){throw 'Review the existing plan'}
 $record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
 $record|Select-Object task,bytes,@{n='files';e={$rows.Count}}
}else{
 $saved=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
 if($saved.files.Count -ne $rows.Count -or $saved.bytes -ne $record.bytes){throw 'Plan inventory changed'}
 foreach($r in $rows){if(@($saved.files|Where-Object {$_.path -eq $r.path -and $_.retained -eq $r.retained -and $_.sha256 -eq $r.sha256 -and $_.bytes -eq $r.bytes}).Count -ne 1){throw 'Plan changed'}}
 foreach($r in $rows){Remove-Item -LiteralPath $r.path -Force}
 $record.completed=$true
 $record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $e 'cleanup.json') -Encoding utf8NoBOM
 $record|Select-Object task,bytes,completed
}
