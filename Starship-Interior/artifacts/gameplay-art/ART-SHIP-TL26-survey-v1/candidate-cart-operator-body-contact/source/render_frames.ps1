# Renders the launches of data/render-plan.json in their order: one budgeted background Blender launch per pose (door and near views share it); done frames are skipped; a failed launch is tried once more. Windows PowerShell 5.1.
# Main development goes first: no launch while an Unreal editor, UnrealPak or a Wayfarer Shipping client is running (re-checked every 30 s, before every launch).
param([int]$First = 0, [int]$Count = 999)
$art = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$out = Join-Path $art 'candidate-cart-operator-body-contact'
$lab = [IO.Path]::GetFullPath((Join-Path $art '..\..\..\..\Starship-Unreal-Lab'))
$py = 'C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
$plan = Get-Content (Join-Path $out 'data\render-plan.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$jobs = @($plan.launches) | Select-Object -Skip $First -First $Count
foreach ($j in $jobs) {
  $missing = @($j.shots | Where-Object { -not (Test-Path (Join-Path $out ($(if ($_[0] -eq 'd') { 'door' } else { 'near' }) + "\$_.png"))) })
  $tag = "f:$($j.variant):$($j.frame)"; $nm = "$($j.variant){0:d3}" -f [int]$j.frame
  if ($missing.Count -eq 0) { "skip $tag"; continue }
  foreach ($try in 1, 2) {
    $waited = 0
    while (@(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match '^Wayfarer.*Shipping|^UnrealEditor|^UE4Editor|^UnrealPak' }).Count -gt 0) { if ($waited -eq 0) { "waiting for Unreal / Shipping before $tag" }; Start-Sleep -Seconds 30; $waited += 30 }
    $t0 = Get-Date
    & $py -B -X utf8 (Join-Path $lab 'Tools\blender_budget.py') --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $out 'source\body_contact.py') -- $art $out (Join-Path $out 'work\engineer_dump.npz') $tag > (Join-Path $out "logs\$nm.try$try.log") 2> (Join-Path $out "logs\$nm.try$try.err.log")
    "$tag try $try exit $LASTEXITCODE waited $waited took $([int]((Get-Date) - $t0).TotalSeconds) s at $((Get-Date).ToString('HH:mm:ss'))"
    if ($LASTEXITCODE -eq 0) { break }
  }
}
