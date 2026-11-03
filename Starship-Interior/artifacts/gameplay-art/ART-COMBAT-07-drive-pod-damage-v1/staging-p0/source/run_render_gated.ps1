#requires -Version 7.0
# ART-GP-010-P0 (Claude): stricter gate for CPU Cycles renders. Waits while any Unreal / Wayfarer Shipping process runs or while any
# Automation/Evidence/*Shipping* run folder (ShippingAcceptance, RobotShipping...) has been written in the last 3 minutes, then hands over to
# freight-art-v132/run_bl.ps1 (which applies its own process / acceptance-run gate and starts Blender at BelowNormal priority).
param([string]$Blend='',[Parameter(Mandatory)][string]$Script,[string]$ScriptArgs='',[Parameter(Mandatory)][string]$Log)
$root = Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..\..')
$ev = Join-Path $root 'Starship-Unreal-Lab\Automation\Evidence'
$runbl = Join-Path $root 'Starship-Interior\artifacts\freight-art-v132\run_bl.ps1'
function Busy {
  $p = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match '^Wayfarer.*Shipping|^UnrealEditor|^UE4Editor|^UnrealPak' })
  if ($p.Count -gt 0) { return "process $($p[0].ProcessName)" }
  foreach ($d in Get-ChildItem $ev -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match 'Shipping' }) {
    $f = Get-ChildItem $d.FullName -File -Recurse -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($f -and $f.LastWriteTime -gt (Get-Date).AddMinutes(-3)) { return "evidence $($d.Name) active" }
  }
  return $null
}
$waited = 0
while ($b = Busy) { if ($waited % 300 -eq 0) { Write-Host "waiting: $b" }; Start-Sleep -Seconds 30; $waited += 30 }
& $runbl -Blend $Blend -Script $Script -ScriptArgs $ScriptArgs -Log $Log
