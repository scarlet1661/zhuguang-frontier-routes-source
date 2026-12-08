param([switch]$Execute)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$ev=Join-Path $lab 'Automation/Evidence/Review390'
$oldRoot=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/Wayfarer-Playable-389/Windows'))
$planPath=Join-Path $ev 'cleanup-plan.json'
$installed=Get-Content -LiteralPath (Join-Path $ev 'desktop-installation.json') -Raw | ConvertFrom-Json
if(!$installed.programUpdated -or $installed.version -ne 390){throw 'Verified desktop390 required'}
if((Get-FileHash -LiteralPath $installed.executable -Algorithm SHA256).Hash.ToLowerInvariant() -ne $installed.executableSha256){throw 'Desktop program changed'}
$old=Get-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/Review389/normal/static.json') -Raw | ConvertFrom-Json
if([IO.Path]::GetFullPath($old.root) -ne $oldRoot -or $old.version -ne 389){throw 'Unexpected superseded program'}
Assert-WfHostIdle @($oldRoot)
if(!$Execute){
 $rows=@(foreach($entry in $old.hashes.PSObject.Properties){
  if($entry.Name -match '(?i)(^|[\\/])(PlayerData|Saved|Automation|Verification|Source)([\\/]|$)'){throw 'Non-program path in static manifest'}
  $path=Assert-WfGeneratedPath (Join-Path $oldRoot $entry.Name) $oldRoot
  $file=Get-Item -LiteralPath $path
  $hash=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
  if($hash -ne $entry.Value){throw 'Superseded file changed'}
  @{path=$path;bytes=$file.Length;sha256=$hash}
 })
 @{files=$rows;bytes=($rows | Measure-Object bytes -Sum).Sum;reason='Remove only whitelisted obsolete uninstalled MAIN389 program files after MAIN390 publication. Retain screenshots, failed/passed logs, synthetic profiles, source snapshots, current390 and desktop389 rollback.'} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $planPath -Encoding utf8
 Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json | Select-Object bytes,reason | ConvertTo-Json
 exit
}
$plan=Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json
if($plan.files.Count -ne @($old.hashes.PSObject.Properties).Count){throw 'Manifest count changed'}
foreach($row in $plan.files){
 $path=Assert-WfGeneratedPath $row.path $oldRoot
 $relative=[IO.Path]::GetRelativePath($oldRoot,$path).Replace('\','/')
 if($relative -match '(?i)(^|/)(PlayerData|Saved|Automation|Verification|Source)(/|$)' -or !$old.hashes.PSObject.Properties[$relative]){throw 'Not a whitelisted program file'}
 $file=Get-Item -LiteralPath $path
 if($file.Length -ne $row.bytes -or (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $row.sha256 -or $old.hashes.$relative -ne $row.sha256){throw 'Changed after cleanup plan'}
}
Assert-WfHostIdle @($oldRoot)
foreach($row in $plan.files){Remove-Item -LiteralPath $row.path}
@{completed=$true;bytesRemoved=$plan.bytes;fileCount=$plan.files.Count;personalSaveAccessed=$false;originalsPreserved=$true;sourceAndProfilesPreserved=$true;retiredProgram=389;currentProgram=390;plan=$planPath} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $ev 'cleanup-review.json') -Encoding utf8
