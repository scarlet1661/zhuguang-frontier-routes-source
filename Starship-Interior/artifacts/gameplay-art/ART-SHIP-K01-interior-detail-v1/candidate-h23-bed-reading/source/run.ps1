# Budgeted background Blender for this package. Refuses to start while a client or Unreal build runs.
param([string]$Blend = '', [Parameter(Mandatory)][string]$Script, [Parameter(Mandatory)][string]$Log,
      [string[]]$Rest = @())
$package = Split-Path $PSScriptRoot -Parent
$lab = Join-Path (Split-Path (Split-Path (Split-Path (Split-Path (Split-Path $package -Parent) -Parent) -Parent) -Parent) -Parent) 'Starship-Unreal-Lab'
if (Get-Process | Where-Object { $_.ProcessName -match '^Wayfarer.*Shipping|^UnrealEditor|^UE4Editor|^UnrealPak' }) {
    Write-Output 'BUSY: client or Unreal process running'; exit 3
}
$py = 'C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe'
$env:PYTHONDONTWRITEBYTECODE = '1'
$arguments = @('-B', (Join-Path $lab 'Tools\blender_budget.py'), '--background', '--factory-startup', '--disable-autoexec')
if ($Blend) { $arguments += $Blend }
$arguments += @('--python', $Script)
if ($Rest.Count) { $arguments += '--'; $arguments += $Rest }
$out = Join-Path $package "logs\$Log.log"
& $py @arguments > $out 2> (Join-Path $package "logs\$Log.err")
Write-Output "exit $LASTEXITCODE -> $out"
