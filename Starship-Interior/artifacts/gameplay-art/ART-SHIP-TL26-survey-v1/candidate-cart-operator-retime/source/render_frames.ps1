# One budgeted background Blender launch per frame; existing frames are skipped; a failed frame is tried once more. Windows PowerShell 5.1.
# Main development goes first: no launch while an Unreal editor, UnrealPak or a Wayfarer Shipping client is running (re-checked every 30 s).
param([Parameter(Mandatory)][string]$Names, [int]$Samples = 24)
$art = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$out = Join-Path $art 'candidate-cart-operator-retime'
$lab = [IO.Path]::GetFullPath((Join-Path $art '..\..\..\..\Starship-Unreal-Lab'))
$py = 'C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
foreach ($n in $Names -split ',') {
  if (Test-Path (Join-Path $out "side\$n.png")) { "skip $n"; continue }
  foreach ($try in 1, 2) {
    $waited = 0
    while (@(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match '^Wayfarer.*Shipping|^UnrealEditor|^UE4Editor|^UnrealPak' }).Count -gt 0) { if ($waited -eq 0) { "waiting for Unreal / Shipping before $n" }; Start-Sleep -Seconds 30; $waited += 30 }
    & $py -B -X utf8 (Join-Path $lab 'Tools\blender_budget.py') --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $out 'source\retime.py') -- $art $out (Join-Path $out 'work\engineer_dump.npz') $n $Samples > (Join-Path $out "logs\$n.try$try.log") 2> (Join-Path $out "logs\$n.try$try.err.log")
    "$n try $try exit $LASTEXITCODE waited $waited $((Get-Date).ToString('HH:mm:ss'))"
    if ($LASTEXITCODE -eq 0) { break }
  }
}
