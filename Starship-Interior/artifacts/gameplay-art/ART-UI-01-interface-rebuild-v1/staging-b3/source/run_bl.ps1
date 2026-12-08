#requires -Version 7.0
# MAIN-132 art (Claude): background Blender (no window, no autoexec, factory settings), optional .blend, script + args.
param([string]$Blend='',[Parameter(Mandatory)][string]$Script,[string]$ScriptArgs='',[Parameter(Mandatory)][string]$Log)
$extra=@($ScriptArgs -split '\|' | Where-Object {$_ -ne ''})
$ErrorActionPreference='Stop'
# Codex runs Shipping/editor acceptance with a low-GPU gate and frame timing: never start Blender (Cycles renders use the
# GPU) while an Unreal editor or Wayfarer Shipping client is running; wait and re-check every 30 s.
# Codex's Shipping acceptance starts one client per phase, so between phases no Shipping process may exist: also wait while
# the newest ShippingAcceptance run (written in the last 20 min) has no final status.json state yet.
$acc=Join-Path $PSScriptRoot '..\..\..\..\..\..\Starship-Unreal-Lab\Automation\Evidence\ShippingAcceptance'   # ART-UI-01 copy: kit/source/signs -> 游戏 root
if(-not (Test-Path $acc)){ throw "acceptance folder not found: $acc" }
$running={ $d=Get-ChildItem $acc -Directory -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if(-not $d -or $d.LastWriteTime -lt (Get-Date).AddMinutes(-20)){ return $false }
  $s=Join-Path $d.FullName 'status.json'; if(-not (Test-Path $s)){ return $true }
  try { $st=(Get-Content $s -Raw | ConvertFrom-Json).state } catch { return $true }; return $st -notin @('completed','failed','stopped','aborted') }
$busy={ @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match '^Wayfarer.*Shipping|^UnrealEditor|^UE4Editor|^UnrealPak' }) + @(if(& $running){'acceptance-run'}) }
$waited=0; while((& $busy).Count -gt 0){ if($waited -eq 0){ Write-Host "waiting: Unreal/Shipping process running" }; Start-Sleep -Seconds 30; $waited+=30 }
$start=[Diagnostics.ProcessStartInfo]::new()
$start.FileName='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$start.UseShellExecute=$false;$start.CreateNoWindow=$true;$start.WindowStyle='Hidden'
$start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
$a=@('--background','--factory-startup','--disable-autoexec','--python-exit-code','1')
if($Blend){$a+=$Blend}
foreach($x in $a+@('--python',$Script,'--')+$extra){$start.ArgumentList.Add($x)}
$p=[Diagnostics.Process]::Start($start)
try { $p.PriorityClass='BelowNormal' } catch {}
$o=$p.StandardOutput.ReadToEndAsync();$e=$p.StandardError.ReadToEndAsync();$p.WaitForExit()
[IO.File]::WriteAllText($Log,$o.GetAwaiter().GetResult()+"`n--- stderr ---`n"+$e.GetAwaiter().GetResult())
"exit $($p.ExitCode)"
