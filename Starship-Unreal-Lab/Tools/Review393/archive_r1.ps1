$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Review393'
$status=Get-Content -LiteralPath (Join-Path $e 'terminal/shipping/720/status.json') -Raw | ConvertFrom-Json
if($status.passed -or $status.pid -or $status.sha256 -ne 'a1ec3692d47b33d5770a615bec0e14e1e088b3a137d046bc09098c81cc93a209'){throw 'Expected stopped failed first candidate'}
$pairs=@(@{from='Builds/Wayfarer-Playable-393';to='Builds/Wayfarer-Playable-393-audit-r1'},@{from='Automation/Evidence/Review393/normal';to='Automation/Evidence/Review393/normal-r1'},@{from='Automation/Evidence/Review393/terminal';to='Automation/Evidence/Review393/terminal-r1'})
foreach($p in $pairs){
 $p.from=Assert-WfGeneratedPath (Join-Path $lab $p.from) $lab -Tree
 $p.to=[IO.Path]::GetFullPath((Join-Path $lab $p.to))
 if(!$p.to.StartsWith($lab+[IO.Path]::DirectorySeparatorChar) -or (Test-Path -LiteralPath $p.to)){throw 'Unexpected archive destination'}
}
Assert-WfHostIdle @($pairs | ForEach-Object {$_.from})
$pairs | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $e 'r1-archive-plan.json') -Encoding utf8
foreach($p in $pairs){Move-Item -LiteralPath $p.from -Destination $p.to}
@{completed=$true;reason='Preserve failed graphical evidence: phase114 passed; legacy phase112 audit still used pre-compact running-menu entry. Update audit to open pause menu; not a new gameplay defect.';paths=$pairs;desktopChanged=$false;personalSaveAccessed=$false} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $e 'r1-archive.json') -Encoding utf8
