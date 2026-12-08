$ErrorActionPreference='Stop'
$tools=Split-Path $PSScriptRoot -Parent
$lab=Split-Path $tools -Parent
$e=Join-Path $lab 'Automation/Evidence/Workflow290'
$root=[IO.Path]::GetFullPath((Join-Path ([IO.Path]::GetTempPath()) 'WayfarerRuntimeBuild'))
$tag=(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+[guid]::NewGuid().ToString('N').Substring(0,8)
$dir=[IO.Path]::GetFullPath((Join-Path $root $tag))
if([IO.Path]::GetDirectoryName($dir) -ne $root -or (Test-Path -LiteralPath $dir)){throw 'fixture conflict'}
$cache=Join-Path $dir 'Intermediate'
$null=New-Item -ItemType Directory -Path $cache
$marker=Join-Path $dir 'HostProject.uproject';[IO.File]::WriteAllText($marker,'{}')
$file=Join-Path $cache 'probe.obj';[IO.File]::WriteAllBytes($file,[byte[]]::new(4096))
$receipt=Join-Path $e "cache-probe-$tag.json"
@{task='Synthetic cache fixture';host=$dir;state='completed';productionUnchanged=$true}|ConvertTo-Json|Set-Content -LiteralPath $receipt
$clean=Join-Path $tools 'Clear-CompletedRuntimeCaches.ps1'
$warm=(& $clean -Mode Plan -RunReceipts $receipt)|ConvertFrom-Json
if($warm.directories -ne 0 -or !(Test-Path -LiteralPath $file)){throw 'hot cache not retained'}
$cold=(& $clean -Mode Plan -RunReceipts $receipt -CloseHost)|ConvertFrom-Json
if($cold.directories -ne 1){throw 'closed cache not planned'}
$done=(& $clean -Mode Apply -PlanFile $cold.plan)|ConvertFrom-Json
if($done.state -ne 'completed' -or (Test-Path -LiteralPath $cache) -or !(Test-Path -LiteralPath $marker)){throw 'scope mismatch'}
. (Join-Path $PSScriptRoot 'cache-policy.ps1')
if((Get-WfCacheDisposition $cache 1 ([datetime]::UtcNow.AddDays(-2)) 64GB) -ne 'cold' -or (Get-WfCacheDisposition $cache 1 ([datetime]::UtcNow) 1GB) -ne 'disk-pressure'){throw 'policy cases failed'}
@{hot=$warm.plan;closed=$cold.plan;removedBytes=4096;passed=$true}|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $e 'cache-check.json')
Remove-Item -LiteralPath $marker
[IO.Directory]::Delete($dir,$false)
'cache lifecycle passed'
