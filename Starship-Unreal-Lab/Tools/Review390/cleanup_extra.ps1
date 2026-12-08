param([switch]$Execute)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$ev=Join-Path $lab 'Automation/Evidence/Review390'
$installed=Get-Content -LiteralPath (Join-Path $ev 'desktop-installation.json') -Raw | ConvertFrom-Json
$editor=Get-Content -LiteralPath (Join-Path $ev 'editor-installation.json') -Raw | ConvertFrom-Json
if(!$installed.programUpdated -or $installed.version -ne 390 -or !$editor.verified){throw 'Accepted desktop and editor required'}
$planPath=Join-Path $ev 'cleanup-extra-plan.json'
$old=Get-Content -LiteralPath (Join-Path $ev 'normal-r1/static.json') -Raw | ConvertFrom-Json
$failedRoot=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/Wayfarer-Playable-390-audit-r1/Windows'))
$cacheScope=[IO.Path]::GetFullPath((Join-Path ([IO.Path]::GetTempPath()) 'WayfarerRuntimeBuild'))
$statuses=@((Join-Path $lab 'Automation/Evidence/BuildRuntime-20261107-121933-040-status.json'),$editor.build.path)
$roots=@();$hostRoots=@()
foreach($receipt in $statuses){
 $s=Get-Content -LiteralPath $receipt -Raw | ConvertFrom-Json
 if($s.task -ne 'BuildRuntime' -or $s.state -ne 'completed' -or $s.exitCode -ne 0){throw 'Incomplete build host'}
 $hostPath=[IO.Path]::GetFullPath($s.package)
 if(!$hostPath.StartsWith($cacheScope+[IO.Path]::DirectorySeparatorChar)){throw 'Unexpected host'}
 $hostRoots+=$hostPath
 foreach($name in @('Intermediate','Plugins/WayfarerRuntime/Intermediate')){
  $p=Join-Path $hostPath $name
  if(Test-Path -LiteralPath $p){$roots+=Assert-WfGeneratedPath $p $hostPath -Tree}
 }
}
Assert-WfHostIdle @($failedRoot)
Assert-WfHostIdle $hostRoots
if(!$Execute){
 $files=@(foreach($entry in $old.hashes.PSObject.Properties){
  if($entry.Name -match '(?i)(^|[\\/])(PlayerData|Saved|Automation|Verification|Source)([\\/]|$)'){throw 'Non-program path'}
  $path=Assert-WfGeneratedPath (Join-Path $failedRoot $entry.Name) $failedRoot
  $f=Get-Item -LiteralPath $path;$hash=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
  if($hash -ne $entry.Value){throw 'Failed program changed'}
  @{path=$path;bytes=$f.Length;sha256=$hash}
 })
 $caches=@(foreach($root in $roots){foreach($f in Get-ChildItem -LiteralPath $root -Recurse -File){@{path=$f.FullName;bytes=$f.Length;sha256=(Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant();root=$root}}})
 @{files=$files;caches=$caches;roots=$roots;bytes=(@($files)+@($caches)|Measure-Object bytes -Sum).Sum;reason='Remove superseded failed program whitelist and two completed one-off editor build caches; retain sources, binaries, logs, screenshots, profiles and rollback.'} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $planPath -Encoding utf8
 Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json | Select-Object bytes,reason | ConvertTo-Json
 exit
}
$plan=Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json
if($plan.files.Count -ne @($old.hashes.PSObject.Properties).Count -or (Compare-Object @($plan.roots) $roots)){throw 'Scope changed'}
foreach($r in @($plan.files)+@($plan.caches)){
 $scope=if($r.root){$r.root}else{$failedRoot}
 $p=Assert-WfGeneratedPath $r.path $scope
 if((Get-Item -LiteralPath $p).Length -ne $r.bytes -or (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() -ne $r.sha256){throw 'File changed after plan'}
}
Assert-WfHostIdle (@($failedRoot)+$hostRoots)
foreach($r in $plan.files){Remove-Item -LiteralPath $r.path}
foreach($root in $roots){Remove-Item -LiteralPath $root -Recurse -Force}
@{completed=$true;bytesRemoved=$plan.bytes;personalSaveAccessed=$false;sourceAndEvidencePreserved=$true;roots=$roots} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $ev 'cleanup-extra-review.json') -Encoding utf8
