param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Build516'
$first=Get-Content -LiteralPath (Join-Path $e 'prime/result.json') -Raw|ConvertFrom-Json
if(!$first.passed){throw 'Prime build incomplete'}
$journal=Get-Content -LiteralPath (Join-Path $e 'prime/host-restore-journal.json') -Raw|ConvertFrom-Json
Assert-WfHostIdle @($journal.host)
$keepRoot=Assert-WfGeneratedPath (Join-Path $e 'prime/host-before') $e -Tree
$rows=@()
foreach($run in @('noop','assets','local','restore')){
 $result=Get-Content -LiteralPath (Join-Path $e ($run+'/result.json')) -Raw|ConvertFrom-Json
 if(!$result.passed -or !$result.sourceUnchanged -or !$result.testOnly){throw 'Incomplete build probe'}
 $j=Get-Content -LiteralPath (Join-Path $e ($run+'/host-restore-journal.json')) -Raw|ConvertFrom-Json
 $root=Assert-WfGeneratedPath (Join-Path $e ($run+'/host-before')) $e -Tree
 foreach($f in $j.files){
  if(!$f.backup){continue}
  $p=[IO.Path]::GetFullPath($f.backup)
  if(!$p.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Backup escaped'}
  $keep=Join-Path $keepRoot ([IO.Path]::GetRelativePath($root,$p))
  if(!(Test-Path -LiteralPath $keep -PathType Leaf)){continue}
  $hash=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()
  if($hash -ne $f.sha256){throw 'Backup no longer matches journal'}
  if($hash -ne (Get-FileHash -LiteralPath $keep).Hash.ToLowerInvariant()){continue}
  if($hash -ne (Get-FileHash -LiteralPath $f.path).Hash.ToLowerInvariant()){throw 'Host not restored'}
  $rows+=@{path=$p;retained=$keep;sha256=$hash;bytes=(Get-Item -LiteralPath $p).Length}
 }
}
$packageProof=Get-Content -LiteralPath (Join-Path $e 'asset-package-check.json') -Raw|ConvertFrom-Json
if(!$packageProof.passed -or !$packageProof.testOnly){throw 'Package not verified'}
$work=Join-Path $lab 'Automation/Work/Build516'
$package=Assert-WfGeneratedPath (Join-Path $work 'assets') $work -Tree
Assert-WfHostIdle @($package)
$program=@(Get-ChildItem -LiteralPath $package -Recurse -File|ForEach-Object{
 @{path=$_.FullName;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant();bytes=$_.Length}
})
$record=@{task='MAIN516';duplicates=$rows;testPackage=$package;packageFiles=$program;personalSaveAccessed=$false;
 bytes=(($rows|Measure-Object bytes -Sum).Sum+($program|Measure-Object bytes -Sum).Sum)}
$plan=Join-Path $e 'cleanup-plan.json'
if($Action -eq 'Plan'){
 if(Test-Path -LiteralPath $plan){throw 'Review existing cleanup plan first'}
 $record|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
 $old=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
 if($old.testPackage -ne $package -or $old.bytes -ne $record.bytes -or $old.duplicates.Count -ne $rows.Count -or $old.packageFiles.Count -ne $program.Count){throw 'Cleanup inventory changed'}
 $index=@{};foreach($r in @($old.duplicates)+@($old.packageFiles)){$index[$r.path]=$r}
 foreach($r in @($rows)+@($program)){if(!$index[$r.path] -or $index[$r.path].sha256 -ne $r.sha256 -or $index[$r.path].bytes -ne $r.bytes){throw 'Cleanup identity changed'}}
 foreach($r in $rows){if($index[$r.path].retained -ne $r.retained){throw 'Retained reference changed'}}
 foreach($r in $rows){Remove-Item -LiteralPath $r.path -Force}
 Remove-Item -LiteralPath $package -Recurse -Force
 $record.completed=$true
 $record|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $e 'cleanup.json') -Encoding utf8NoBOM
}
$record|Select-Object task,bytes,completed,@{n='duplicateCount';e={$rows.Count}},@{n='packageFileCount';e={$program.Count}}|ConvertTo-Json
