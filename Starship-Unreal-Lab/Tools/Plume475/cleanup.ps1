param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Plume475'
$keepBase=Join-Path $lab 'Automation/Evidence/Cold473/native/20261111-231012-667348'
$keepRoot=Assert-WfGeneratedPath (Join-Path $keepBase 'host-rollback') $keepBase -Tree
$rows=@()
foreach($run in @('20261111-234651-066127','20261111-234955-119417')){
 $folder=Assert-WfGeneratedPath (Join-Path $e "native/$run") $e -Tree
 $restored=Get-Content -LiteralPath (Join-Path $folder 'host-restored.json') -Raw|ConvertFrom-Json
 $journal=Get-Content -LiteralPath (Join-Path $folder 'restore-journal.json') -Raw|ConvertFrom-Json
 if(!$restored.passed){throw 'Unrestored native host'}
 Assert-WfHostIdle @($journal.host)
 $backup=Assert-WfGeneratedPath (Join-Path $folder 'host-rollback') $e -Tree
 foreach($property in $restored.binaries.PSObject.Properties){
  $p=Assert-WfGeneratedPath (Join-Path $backup ([IO.Path]::GetFileName($property.Name))) $backup
  $keep=Assert-WfGeneratedPath (Join-Path $keepRoot ([IO.Path]::GetFileName($property.Name))) $keepRoot
  $hash=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()
  if($hash -ne $property.Value){throw 'Rollback changed'}
  if($hash -ne (Get-FileHash -LiteralPath $keep).Hash.ToLowerInvariant()){continue}
  if($hash -ne (Get-FileHash -LiteralPath $property.Name).Hash.ToLowerInvariant()){throw 'Host changed'}
  $rows+=@{path=$p;retained=$keep;sha256=$hash;bytes=(Get-Item -LiteralPath $p).Length}
 }
}
$record=@{task='MAIN475';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;personalSaveAccessed=$false}
$plan=Join-Path $e 'cleanup-plan.json'
if($Action -eq 'Plan'){
 if(Test-Path -LiteralPath $plan){throw 'Inspect existing plan'}
 $record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
 $saved=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
 if($saved.files.Count -ne $rows.Count -or $saved.bytes -ne $record.bytes){throw 'Inventory changed'}
 $index=@{};foreach($r in $saved.files){$index[$r.path]=$r}
 foreach($r in $rows){$s=$index[$r.path];if(!$s -or $s.sha256 -ne $r.sha256 -or $s.retained -ne $r.retained -or $s.bytes -ne $r.bytes){throw 'Plan changed'}}
 foreach($r in $rows){Remove-Item -LiteralPath $r.path -Force}
 $record.completed=$true;$record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $e 'cleanup.json') -Encoding utf8NoBOM
}
$record|Select-Object task,bytes,completed,@{n='count';e={$rows.Count}}|ConvertTo-Json
