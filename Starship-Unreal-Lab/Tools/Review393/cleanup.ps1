param([switch]$Execute)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$ev=Join-Path $lab 'Automation/Evidence/Review393'
$desktop=Get-Content -LiteralPath (Join-Path $ev 'desktop-installation.json') -Raw | ConvertFrom-Json
$editor=Get-Content -LiteralPath (Join-Path $ev 'editor-installation.json') -Raw | ConvertFrom-Json
if(!$desktop.programUpdated -or $desktop.version -ne 393 -or !$editor.verified){throw 'Verified MAIN393 desktop and editor required'}
if((Get-FileHash -LiteralPath $desktop.executable -Algorithm SHA256).Hash.ToLowerInvariant() -ne $desktop.executableSha256){throw 'Desktop identity changed'}
$old=Get-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/Review390/normal/static.json') -Raw | ConvertFrom-Json
$oldRoot=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/Wayfarer-Playable-390/Windows'))
if([IO.Path]::GetFullPath($old.root) -ne $oldRoot -or $old.version -ne 390){throw 'Unexpected obsolete program'}
$failed=Get-Content -LiteralPath (Join-Path $ev 'normal-r1/static.json') -Raw | ConvertFrom-Json
$failedRoot=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/Wayfarer-Playable-393-audit-r1/Windows'))
if($failed.version -ne 393 -or [IO.Path]::GetFullPath($failed.root) -ne [IO.Path]::GetFullPath((Join-Path $lab 'Builds/Wayfarer-Playable-393/Windows'))){throw 'Unexpected archived attempt'}
$manifests=@{};$manifests[$oldRoot]=$old.hashes;$manifests[$failedRoot]=$failed.hashes
$status=Get-Content -LiteralPath $editor.build.path -Raw | ConvertFrom-Json
if($status.task -ne 'BuildRuntime' -or $status.state -ne 'completed' -or $status.exitCode -ne 0){throw 'Editor build incomplete'}
$hostRoot=[IO.Path]::GetFullPath($status.package)
$tempScope=[IO.Path]::GetFullPath((Join-Path ([IO.Path]::GetTempPath()) 'WayfarerRuntimeBuild'))
if(!$hostRoot.StartsWith($tempScope+[IO.Path]::DirectorySeparatorChar)){throw 'Unexpected editor host'}
$roots=@()
foreach($name in @('Intermediate','Plugins/WayfarerRuntime/Intermediate')){
 $p=Join-Path $hostRoot $name
 if(Test-Path -LiteralPath $p){$roots+=Assert-WfGeneratedPath $p $hostRoot -Tree}
}
Assert-WfHostIdle @($oldRoot,$failedRoot,$hostRoot)
$planPath=Join-Path $ev 'cleanup-plan.json'
if(!$Execute){
 $files=@(foreach($root in @($oldRoot,$failedRoot)){foreach($entry in $manifests[$root].PSObject.Properties){
  if($entry.Name -match '(?i)(^|[\\/])(PlayerData|Saved|Automation|Verification|Source)([\\/]|$)'){throw 'Protected path'}
  $p=Assert-WfGeneratedPath (Join-Path $root $entry.Name) $root
  $f=Get-Item -LiteralPath $p;$h=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()
  if($h -ne $entry.Value){throw 'Old program modified'}
  @{path=$p;bytes=$f.Length;sha256=$h;root=$root}
 }})
 $caches=@(foreach($root in $roots){foreach($f in Get-ChildItem -LiteralPath $root -Recurse -File){
  @{path=$f.FullName;bytes=$f.Length;sha256=(Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant();root=$root}
 }})
 @{files=$files;caches=$caches;roots=$roots;bytes=(@($files)+@($caches)|Measure-Object bytes -Sum).Sum;reason='Only obsolete MAIN390 and failed MAIN393 first-attempt standalone program whitelists, plus this completed one-off editor build cache. Preserve desktop rollback, reusable native/package caches, sources, screenshots, logs and independent profiles.'} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $planPath -Encoding utf8
 Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json | Select-Object bytes,reason | ConvertTo-Json
 exit
}
$plan=Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json
if($plan.files.Count -ne (@($old.hashes.PSObject.Properties).Count+@($failed.hashes.PSObject.Properties).Count) -or (Compare-Object @($plan.roots) $roots)){throw 'Cleanup scope changed'}
foreach($r in @($plan.files)+@($plan.caches)){
 $p=Assert-WfGeneratedPath $r.path $r.root
 if((Get-Item -LiteralPath $p).Length -ne $r.bytes -or (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() -ne $r.sha256){throw 'File changed after plan'}
 if($manifests.ContainsKey($r.root)){
  $rel=[IO.Path]::GetRelativePath($r.root,$p).Replace('\','/')
  if(!$manifests[$r.root].PSObject.Properties[$rel] -or $manifests[$r.root].$rel -ne $r.sha256){throw 'Not whitelisted'}
 }
}
Assert-WfHostIdle @($oldRoot,$failedRoot,$hostRoot)
foreach($r in $plan.files){Remove-Item -LiteralPath $r.path}
foreach($root in $roots){Remove-Item -LiteralPath $root -Recurse -Force}
@{completed=$true;bytesRemoved=$plan.bytes;personalSaveAccessed=$false;evidenceAndRollbackPreserved=$true;plan=$planPath} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $ev 'cleanup-review.json') -Encoding utf8
