param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Cabin482/runtime'
$runs=@('20261112-131416-831842','20261112-131515-639780')
$keepRoot=Join-Path $lab 'Automation/Evidence/Cabin481'
$keep=Assert-WfGeneratedPath (Join-Path $keepRoot 'native/20261112-124723-261724/host-rollback') $keepRoot -Tree
$rows=@()
foreach($run in $runs){
 $folder=Assert-WfGeneratedPath (Join-Path $e ('native/'+$run)) $e -Tree
 $status=Get-Content -LiteralPath (Join-Path $folder 'host-restored.json') -Raw|ConvertFrom-Json
 if(!$status.passed){throw 'Host not restored'}
 $journal=Get-Content -LiteralPath (Join-Path $folder 'restore-journal.json') -Raw|ConvertFrom-Json
 Assert-WfHostIdle @($journal.host)
 $dups=Assert-WfGeneratedPath (Join-Path $folder 'host-rollback') $e -Tree
 foreach($property in $status.binaries.PSObject.Properties){
  $target=Assert-WfGeneratedPath (Join-Path $dups ([IO.Path]::GetFileName($property.Name))) $e
  $retained=Assert-WfGeneratedPath (Join-Path $keep ([IO.Path]::GetFileName($property.Name))) $keepRoot
  $hash=(Get-FileHash -LiteralPath $target).Hash.ToLowerInvariant()
  if($hash -ne $property.Value -or $hash -ne (Get-FileHash -LiteralPath $property.Name).Hash.ToLowerInvariant()){throw 'Rollback differs from restored host'}
  if($hash -ne (Get-FileHash -LiteralPath $retained).Hash.ToLowerInvariant()){continue}
  $rows+=@{path=$target;retained=$retained;sha256=$hash;bytes=(Get-Item -LiteralPath $target).Length}
 }
}
$record=@{task='MAIN483';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;personalSaveAccessed=$false}
$plan=Join-Path $e 'cleanup-plan.json'
if($Action -eq 'Plan'){
 if(Test-Path -LiteralPath $plan){throw 'Inspect existing plan'}
 $record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
 $saved=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
 if($saved.files.Count -ne $rows.Count -or $saved.bytes -ne $record.bytes){throw 'Inventory changed'}
 foreach($r in $rows){$s=@($saved.files|Where-Object path -EQ $r.path);if($s.Count -ne 1 -or $s[0].sha256 -ne $r.sha256 -or $s[0].retained -ne $r.retained){throw 'Plan changed'}}
 foreach($r in $rows){Remove-Item -LiteralPath $r.path -Force}
 $record.completed=$true;$record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $e 'cleanup.json') -Encoding utf8NoBOM
}
$record|Select-Object task,bytes,completed,@{n='count';e={$rows.Count}}|ConvertTo-Json
