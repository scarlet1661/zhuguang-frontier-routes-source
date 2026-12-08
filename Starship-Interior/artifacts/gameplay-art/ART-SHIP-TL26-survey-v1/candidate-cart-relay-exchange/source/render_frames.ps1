# Renders the shots of data/shots.json in bounded launches of one budgeted background Blender each (CPU, 4 threads). Finished pictures are skipped; a failed launch is tried once more. Windows PowerShell 5.1.
# Main development goes first: no launch while an Unreal editor, UnrealPak or a Wayfarer Shipping client is running (re-checked every 30 s, before every launch).
#   -Set keys : key frames with and without the dummy and the door picture, 48 samples      -Set seq : sub-sequence frames, 24 samples, 9 per launch
param([string]$Set = 'keys', [int]$First = 0, [int]$Count = 999)
$art = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$out = Join-Path $art 'candidate-cart-relay-exchange'
$lab = [IO.Path]::GetFullPath((Join-Path $art '..\..\..\..\Starship-Unreal-Lab'))
$py = 'C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
$shots = (Get-Content (Join-Path $out 'data\shots.json') -Raw -Encoding UTF8 | ConvertFrom-Json).shots | ForEach-Object { $_.name }
function Get-Dir([string]$n) { if ($n.StartsWith('seq_')) { 'seq' } elseif ($n.StartsWith('door')) { 'door' } else { 'keys' } }
if ($Set -eq 'seq') { $names = @($shots | Where-Object { $_.StartsWith('seq_') }); $per = 9; $spp = 24 } else { $names = @($shots | Where-Object { -not $_.StartsWith('seq_') }); $per = 7; $spp = 48 }
$groups = @(); for ($i = 0; $i -lt $names.Count; $i += $per) { $groups += , @($names[$i..([Math]::Min($i + $per, $names.Count) - 1)]) }
$k = -1
foreach ($g in $groups) {
  $k++; if ($k -lt $First -or $k -ge $First + $Count) { continue }
  $todo = @($g | Where-Object { -not (Test-Path (Join-Path $out ((Get-Dir $_) + "\$_.png"))) })
  if ($todo.Count -eq 0) { "skip $Set $k"; continue }
  foreach ($try in 1, 2) {
    $waited = 0
    while (@(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match '^Wayfarer.*Shipping|^UnrealEditor|^UE4Editor|^UnrealPak' }).Count -gt 0) { if ($waited -eq 0) { "waiting for Unreal / Shipping before $Set $k" }; Start-Sleep -Seconds 30; $waited += 30 }
    $t0 = Get-Date
    & $py -B -X utf8 (Join-Path $lab 'Tools\blender_budget.py') --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $out 'source\rx_build.py') -- $art $out render $spp ($todo -join ',') > (Join-Path $out "logs\render_${Set}_$k.try$try.log") 2> (Join-Path $out "logs\render_${Set}_$k.try$try.err.log")
    "$Set $k ($($todo.Count) pictures) try $try exit $LASTEXITCODE waited $waited took $([int]((Get-Date) - $t0).TotalSeconds) s at $((Get-Date).ToString('HH:mm:ss'))"
    if ($LASTEXITCODE -eq 0) { break }
  }
}
