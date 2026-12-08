param(
 [Parameter(Mandatory)][string]$Target,
 [string]$Pack='build/desktop-candidate/Wayfarer.pck',
 [string[]]$Tests=@('workbay:workbay_finish_verify.gd'),
 [switch]$Desktop,[switch]$Baseline,[switch]$CheckOnly,[switch]$LogicOnly,[switch]$BrandingOnly,[switch]$FrontierOnly,[switch]$HelmOnly,[switch]$BoardingPreview,[switch]$BoardingOnly,[switch]$CargoOnly,[switch]$HullOnly,[switch]$IntegrityOnly,[switch]$ThresholdOnly,
 [switch]$StairsOnly,[switch]$SeamsOnly,[switch]$DiagnosticsOnly,[switch]$ExportEditableShip,[switch]$EditableShipOnly,[switch]$UnityLabExport,[switch]$UnityWorldExport,
 [int]$TimeoutSeconds=240
)
$ErrorActionPreference='Stop'
# Hidden/off-screen native windows can still disturb Windows mouse capture at startup.
# Windowed render tests stay disabled after the user's repeated focus report (v38).
# Do not bypass this gate with a historical runner or assume --no-focus is supported.
if(-not $CheckOnly -and -not $LogicOnly){throw 'Windowed client tests disabled: they can release the user mouse capture. Only -LogicOnly with smoke:headless_smoke_verify.gd is available; no native test window may be created.'}
$Tests=@($Tests | ForEach-Object {$_ -split ','})
if($LogicOnly -and @($Tests | Where-Object {$_ -ne 'smoke:headless_smoke_verify.gd'}).Count){throw 'This script has not been validated for true headless use. Do not fall back to a hidden window.'}
$project=Split-Path -Parent $PSScriptRoot
$artifactRoot=[IO.Path]::GetFullPath((Join-Path $project 'artifacts'))+[IO.Path]::DirectorySeparatorChar
$targetPath=[IO.Path]::GetFullPath((Join-Path $project $Target))
if(-not $targetPath.StartsWith($artifactRoot,[StringComparison]::OrdinalIgnoreCase)){throw 'Test target must stay within project artifacts'}
$owned=[Collections.Generic.List[object]]::new()
function Blocking-Clients {
 $ids=@($owned | ForEach-Object {$_.process.Id})
 @(Get-CimInstance Win32_Process -Filter "name='Wayfarer.exe' OR name LIKE '%Godot%'" | Where-Object {
   $_.ProcessId -notin $ids -and (-not $_.ExecutablePath -or
   $_.ExecutablePath.StartsWith($project+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase) -or
   ($_.CommandLine -and $_.CommandLine.Replace('/','\').IndexOf($project,[StringComparison]::OrdinalIgnoreCase) -ge 0)) -and
   $_.CommandLine -notmatch '(?:^|\s)--headless(?:\s|$)'
 })
}
if(@(Blocking-Clients).Count){throw 'Normal game/editor or another render client is active. No test started; preserve user focus.'}
if($CheckOnly){'No project client active; read-only launch guard passed';return}
if(Test-Path -LiteralPath $targetPath){throw 'Use a fresh artifact folder; never overwrite an existing test save'}
New-Item -ItemType Directory -Path (Join-Path $targetPath 'scripts'),(Join-Path $targetPath 'artifacts') -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $project $Pack) -Destination (Join-Path $targetPath 'Wayfarer.pck')
Copy-Item -Path (Join-Path $project 'scripts/*.gd') -Destination (Join-Path $targetPath 'scripts')
# meadow_verify builds a documented synthetic v7 campaign inside this fresh test
# directory. Normal runs must not depend on, read or copy a historical player save.
if($BrandingOnly){
 if(-not $LogicOnly -or $Tests.Count -ne 1 -or $Tests[0] -ne 'smoke:headless_smoke_verify.gd'){throw 'Branding checks require the true headless smoke entry'}
 Copy-Item -LiteralPath (Join-Path $env:APPDATA 'Godot/app_userdata/逐光 · 舰内漫游/border_relief.json') -Destination (Join-Path $targetPath 'artifacts/smoke-save.json')
}
if($Tests -contains 'save:desktop_save_verify.gd'){
 Copy-Item -LiteralPath (Join-Path $env:APPDATA 'Godot/app_userdata/逐光 · 舰内漫游/border_relief.json') -Destination (Join-Path $targetPath 'artifacts/save-save.json')
}
$pending=[Collections.Generic.Queue[string]]::new()
foreach($test in $Tests){if($test -notmatch '^[a-z]+:[a-z_]+_verify\.gd$'){throw 'Invalid test specification'};$pending.Enqueue($test)}
$completed=@();$failure=$null
try {
 while($pending.Count -or $owned.Count){
  # Never activate or pause the normal client. If it starts, stop only this runner's children.
  if(@(Blocking-Clients).Count){throw 'User client started; isolated render checks interrupted to preserve play session.'}
  for($i=$owned.Count-1;$i -ge 0;$i--){
   $job=$owned[$i]
   if($job.process.HasExited){
    $exitCode=$job.process.ExitCode
    $completed+=@{name=$job.name;pid=$job.process.Id;exitCode=$exitCode}
    $job.process.Dispose();$owned.RemoveAt($i)
    if($exitCode -ne 0){throw ('Render test failed: '+$job.name)}
    $engineLog=Join-Path $targetPath ('artifacts/'+$job.name+'.log')
    if(Test-Path -LiteralPath $engineLog){
     if(Select-String -LiteralPath $engineLog -Pattern 'SCRIPT ERROR:|^ERROR:|^FAIL |Broken external resource' -Quiet){throw ('Engine errors in headless check: '+$job.name)}
    }
   }elseif(((Get-Date)-$job.started).TotalSeconds -gt $TimeoutSeconds){throw ('Render test timed out: '+$job.name)}
  }
  while($pending.Count -and $owned.Count -lt 2){
   $parts=$pending.Dequeue().Split(':');$name=$parts[0]
   $info=[Diagnostics.ProcessStartInfo]::new()
   $info.FileName=Join-Path $project 'build/port-blockout/Wayfarer.exe';$info.WorkingDirectory=$targetPath
   $info.UseShellExecute=$false;$info.CreateNoWindow=$true;$info.WindowStyle=[Diagnostics.ProcessWindowStyle]::Hidden
   foreach($arg in @('--headless','--path',$targetPath,'--main-pack',(Join-Path $targetPath 'Wayfarer.pck'),'--script',('scripts/'+$parts[1]),'--log-file',('artifacts/'+$name+'.log'),'--','--logic-only',('--mission-save=res://artifacts/'+$name+'-save.json'),('--capture-output=res://artifacts/'+$name))){$info.ArgumentList.Add($arg)}
   if($Desktop){$info.ArgumentList.Add('--desktop-release')};if($Baseline){$info.ArgumentList.Add('--baseline')}
   if($BrandingOnly){$info.ArgumentList.Add('--branding-only')}
   if($FrontierOnly){$info.ArgumentList.Add('--frontier-only')}
   if($HelmOnly){$info.ArgumentList.Add('--helm-only')}
   if($BoardingOnly){$info.ArgumentList.Add('--boarding-only')}
   if($BoardingPreview){$info.ArgumentList.Add('--boarding-preview')}
   if($CargoOnly){$info.ArgumentList.Add('--cargo-only')}
   if($HullOnly){$info.ArgumentList.Add('--hull-only')}
   if($IntegrityOnly){$info.ArgumentList.Add('--integrity-only')}
   if($ThresholdOnly){$info.ArgumentList.Add('--threshold-only')}
   if($StairsOnly){$info.ArgumentList.Add('--stairs-only')}
   if($SeamsOnly){$info.ArgumentList.Add('--seams-only')}
   if($DiagnosticsOnly){$info.ArgumentList.Add('--diagnostics-only')}
   if($ExportEditableShip){$info.ArgumentList.Add('--export-editable-ship')}
   if($EditableShipOnly){$info.ArgumentList.Add('--editable-ship-only')}
   if($UnityLabExport){$info.ArgumentList.Add('--unity-lab-export')}
   if($UnityWorldExport){$info.ArgumentList.Add('--unity-world-export')}
   $process=[Diagnostics.Process]::Start($info)
   $owned.Add(@{name=$name;process=$process;started=(Get-Date)})
  }
  if($owned.Count){Start-Sleep -Milliseconds 1000}
 }
}catch{$failure=$_.Exception.Message;throw}
finally{
 foreach($job in $owned){if(-not $job.process.HasExited){$job.process.Kill();$job.process.WaitForExit(5000) | Out-Null};$job.process.Dispose()}
 @{completed=$completed;failure=$failure;childrenCleaned=$true;visualValidation=$false;focusPolicy='Headless display backend only; no native window; explicit logic-only whitelist; no project game overlap; own children only; timeout'} | ConvertTo-Json -Depth 6 | Set-Content (Join-Path $targetPath 'runner-status.json')
}
$completed | ConvertTo-Json
