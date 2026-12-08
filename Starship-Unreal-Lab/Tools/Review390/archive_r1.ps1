$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Review390'
$status=Get-Content -LiteralPath (Join-Path $e 'terminal/shipping/720/status.json') -Raw | ConvertFrom-Json
if($status.passed -or $status.pid -or $status.sha256 -ne '2ee4c872a1a24a127c1ebf28719c9fdc8048c487032a281ad2851461e4a4e56a'){throw 'Expected stopped failed first candidate'}
$pairs=@(@{from='Builds/Wayfarer-Playable-390';to='Builds/Wayfarer-Playable-390-audit-r1'},@{from='Automation/Evidence/Review390/normal';to='Automation/Evidence/Review390/normal-r1'},@{from='Automation/Evidence/Review390/terminal';to='Automation/Evidence/Review390/terminal-r1'})
foreach($p in $pairs){
 $p.from=Assert-WfGeneratedPath (Join-Path $lab $p.from) $lab -Tree
 $p.to=[IO.Path]::GetFullPath((Join-Path $lab $p.to))
 if(!$p.to.StartsWith($lab+[IO.Path]::DirectorySeparatorChar) -or (Test-Path -LiteralPath $p.to)){throw 'Unexpected archive destination'}
}
Assert-WfHostIdle @($pairs | ForEach-Object {$_.from})
$pairs | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $e 'r1-archive-plan.json') -Encoding utf8
foreach($p in $pairs){Move-Item -LiteralPath $p.from -Destination $p.to}
@{completed=$true;reason='Preserve failed graphical evidence: static Enabled did not refresh on focus loss / automatic completion';paths=$pairs;desktopChanged=$false;personalSaveAccessed=$false} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $e 'r1-archive.json') -Encoding utf8
