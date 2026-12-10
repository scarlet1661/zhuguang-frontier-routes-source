# Renders the pictures of data/render-plan.json in bounded launches of one budgeted background Blender each (CPU, 4 threads, 20 % CPU). Finished pictures are skipped; a failed launch is tried once more. Windows PowerShell 5.1.
# Main development goes first: no launch while an Unreal editor, UnrealPak or a Wayfarer Shipping client is running (re-checked every 30 s, before every launch).
#   -Set keys : key frames (first person, three-quarter, door) and the R1 / R2 comparison pictures, 48 samples     -Set seq : every third frame of the performance (first person) or sixth frame (three-quarter) of the performance, 14 samples     -Set asb : the three pictures of the as-built blocker, 48 samples
param([string]$Set = 'keys', [int]$First = 0, [int]$Count = 9999)
$art = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$out = Join-Path $art 'candidate-cart-service-crew-performance-r2'
$lab = [IO.Path]::GetFullPath((Join-Path $art '..\..\..\..\Starship-Unreal-Lab'))
$py = 'C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
$order = @((Get-Content (Join-Path $out 'data\render-plan.json') -Raw -Encoding UTF8 | ConvertFrom-Json).order)
$nKeys = @($order | Where-Object { $_.StartsWith('key_') -or $_.StartsWith('cmp_') }).Count
if ($Set -eq 'seq') { $lo = $nKeys; $hi = $order.Count; $per = 49; $spp = 14 } elseif ($Set -eq 'asb') { $lo = 0; $hi = 3; $per = 3; $spp = 48 } else { $lo = 0; $hi = $nKeys; $per = 8; $spp = 48 }
$k = -1
for ($i = $lo; $i -lt $hi; $i += $per) {
  $k++; if ($k -lt $First -or $k -ge $First + $Count) { continue }
  $n = [Math]::Min($per, $hi - $i)
  foreach ($try in 1, 2) {
    $waited = 0
    while (@(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match '^Wayfarer.*Shipping|^UnrealEditor|^UE4Editor|^UnrealPak' }).Count -gt 0) { if ($waited -eq 0) { "waiting for Unreal / Shipping before $Set $k" }; Start-Sleep -Seconds 30; $waited += 30 }
    $t0 = Get-Date
    $extra = @(); if ($Set -eq 'asb') { $extra = @('asb') }
    & $py -B -X utf8 (Join-Path $lab 'Tools\blender_budget.py') --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $out 'source\cp_render.py') -- $art render $spp $i $n @extra > (Join-Path $out "logs\render_${Set}_$k.try$try.log") 2> (Join-Path $out "logs\render_${Set}_$k.try$try.err.log")
    "$Set $k (from $i, $n pictures) try $try exit $LASTEXITCODE waited $waited took $([int]((Get-Date) - $t0).TotalSeconds) s at $((Get-Date).ToString('HH:mm:ss'))"
    if ($LASTEXITCODE -eq 0) { break }
  }
}
