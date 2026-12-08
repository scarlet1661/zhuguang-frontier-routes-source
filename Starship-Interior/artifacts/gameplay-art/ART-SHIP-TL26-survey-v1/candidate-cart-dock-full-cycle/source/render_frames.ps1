# One budgeted background Blender launch per frame; frames that already exist are skipped. Windows PowerShell 5.1.
param([Parameter(Mandatory)][string]$Names, [int]$Samples = 64)
$art = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$out = Join-Path $art 'candidate-cart-dock-full-cycle'
$lab = [IO.Path]::GetFullPath((Join-Path $art '..\..\..\..\Starship-Unreal-Lab'))
$py = 'C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
$rf = Join-Path $lab 'Automation\Evidence\TL26CartTransit996\wheel-roll\motion\roll_frames.json'
foreach ($n in $Names -split ',') {
  $dir = 'close'; if ($n -match '^p\d') { $dir = 'preview' }
  if (Test-Path (Join-Path $out "$dir\$n.png")) { "skip $n"; continue }
  & $py -B -X utf8 (Join-Path $lab 'Tools\blender_budget.py') --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $out 'source\cycle.py') -- $art $out $rf $n $Samples > (Join-Path $out "logs\$n.log") 2> (Join-Path $out "logs\$n.err.log")
  "$n exit $LASTEXITCODE"
  if ($LASTEXITCODE -ne 0) { break }
}
