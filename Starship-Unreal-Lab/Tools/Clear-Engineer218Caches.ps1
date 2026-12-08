#requires -Version 7.0
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$ev=Join-Path $lab 'Automation/Evidence/EngineerCharacterR3-20261028'
$native=Get-Content -LiteralPath (Join-Path $ev 'native-run.json') -Raw|ConvertFrom-Json
$receipts=@((Join-Path $native.evidence 'status.json'),(Join-Path $ev 'warning-control/status.json'))
$root=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerRuntimeBuild'))
$processes=@(Get-CimInstance Win32_Process)
$targets=@();$keep=@();$hosts=@()
foreach($receipt in $receipts){
 $r=Get-Content -LiteralPath $receipt -Raw|ConvertFrom-Json
 if($r.task -ne 'MAIN218' -or $r.state -ne 'completed' -or !$r.passed -or !$r.productionUnchanged -or $r.pid){throw 'Run not terminal/protected'}
 $targetHost=[IO.Path]::GetFullPath($r.host)
 if([IO.Path]::GetDirectoryName($targetHost) -ne $root -or [IO.Path]::GetFileName($targetHost) -notmatch '^engineer218(-control)?-20261028-\d{6}-[0-9a-f]{6}$'){throw 'Unexpected host'}
 $g=Get-Content -LiteralPath (Join-Path $targetHost 'engineer218-marker.json') -Raw|ConvertFrom-Json
 if($g.task -ne 'MAIN218' -or $g.sourceManifest -notin @('8623baf2cf7caa3acdebdff06da8b842069bb7452468524ada6901b07a3c5364','98739bfbe7c6e3485c3604f408bf32494345d956b2b52adcd98ba91b8694ea4f')){throw 'Wrong marker'}
 foreach($p in $processes){if($p.CommandLine -and $p.CommandLine.Contains($targetHost,[StringComparison]::OrdinalIgnoreCase)){throw 'Active host'}}
 if((Get-Item -LiteralPath $targetHost).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Host link'}
 $hosts+=$targetHost
 foreach($suffix in @('Intermediate','DerivedDataCache')){
  $target=[IO.Path]::GetFullPath((Join-Path $targetHost $suffix))
  if([IO.Path]::GetDirectoryName($target) -ne $targetHost){throw 'Out-of-host target'}
  if(!(Test-Path -LiteralPath $target)){continue}
  if((Get-Item -LiteralPath $target).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Cache link'}
  $items=@(Get-ChildItem -LiteralPath $target -Recurse -Force)
  if($items|Where-Object {$_.Attributes -band [IO.FileAttributes]::ReparsePoint}){throw 'Nested link'}
  $files=@($items|Where-Object {!$_.PSIsContainer})
  $targets+=@{path=$target;files=@($files|ForEach-Object {@{path=$_.FullName;bytes=$_.Length;ticks=$_.LastWriteTimeUtc.Ticks}});bytes=($files|Measure-Object Length -Sum).Sum}
 }
 foreach($file in Get-ChildItem -LiteralPath $targetHost -Recurse -File){
  if($targets|Where-Object {$file.FullName.StartsWith($_.path+'\',[StringComparison]::OrdinalIgnoreCase)}){continue}
  $keep+=@{path=$file.FullName;sha256=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash}
 }
}
$plan=Join-Path $ev 'cleanup-plan.json';if(Test-Path -LiteralPath $plan){throw 'Existing plan retained'}
@{task='MAIN218';hosts=$hosts;targets=$targets;protected=$keep}|ConvertTo-Json -Depth 10|Set-Content -LiteralPath $plan -Encoding utf8
foreach($target in $targets){
 foreach($file in $target.files){$now=Get-Item -LiteralPath $file.path;if($now.Length -ne $file.bytes -or $now.LastWriteTimeUtc.Ticks -ne $file.ticks){throw 'Cache changed'}}
 Remove-Item -LiteralPath $target.path -Recurse -Force
}
foreach($file in $keep){if((Get-FileHash -LiteralPath $file.path -Algorithm SHA256).Hash -ne $file.sha256){throw 'Protected host file changed'}}
$result=@{task='MAIN218';deletedBytes=($targets|Measure-Object bytes -Sum).Sum;deletedDirectories=$targets.Count;protectedFiles=$keep.Count;protectedUnchanged=$true;remainingTargets=@($targets|Where-Object {Test-Path -LiteralPath $_.path}).Count}
$result|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $ev 'cleanup-result.json') -Encoding utf8
$result|ConvertTo-Json
