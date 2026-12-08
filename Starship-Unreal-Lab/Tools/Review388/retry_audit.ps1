$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$ev=Join-Path $lab 'Automation/Evidence/Review388'
$pairs=@(
 @((Join-Path $lab 'Builds/Wayfarer-Playable-388'),(Join-Path $lab 'Builds/Wayfarer-Playable-388-attempt1')),
 @((Join-Path $ev 'normal'),(Join-Path $ev 'normal-attempt1')),
 @((Join-Path $ev 'terminal'),(Join-Path $ev 'terminal-attempt1'))
)
Assert-WfHostIdle @($pairs[0][0])
foreach($pair in $pairs){
 $src=Assert-WfGeneratedPath $pair[0] $lab -Tree
 $dst=[IO.Path]::GetFullPath($pair[1])
 if((Split-Path $src -Parent) -ne (Split-Path $dst -Parent) -or $dst -ne ($src+'-attempt1') -or (Test-Path -LiteralPath $dst)){throw 'Unexpected archival target'}
}
foreach($pair in $pairs){Move-Item -LiteralPath $pair[0] -Destination $pair[1]}
$cpu=Join-Path $ev 'cpu.json'
Copy-Item -LiteralPath $cpu -Destination (Join-Path $ev 'cpu-before-restart-audit-fix.json')
Write-Output 'Archived incomplete ordinary-client attempt; source/test receipts preserved.'
