$ErrorActionPreference = 'Stop'
$lab = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$ev = Join-Path $lab 'Automation/Evidence/StationViews270-20261031'
$plan = Get-Content -Raw -LiteralPath (Join-Path $ev 'plan.json') | ConvertFrom-Json
$static = Get-Content -Raw -LiteralPath (Join-Path $ev 'static.json') | ConvertFrom-Json
$parent = [IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerPackaging'))
$pack = [IO.Path]::GetFullPath($plan.host)
if ([IO.Path]::GetDirectoryName($pack) -ne $parent -or ([IO.Path]::GetFileName($pack) -notmatch '^\d{8}-\d{6}-[0-9a-f]{8}$')) {throw 'Unexpected host'}
$marker = Get-Content -Raw -LiteralPath (Join-Path $pack 'world270-marker.json') | ConvertFrom-Json
if ($marker.task -ne 'MAIN270' -or $marker.host -ne $pack -or !$marker.testOnly -or !$static.passed) {throw 'Test marker mismatch'}
function Assert-IdleHost {
    $users = @(Get-CimInstance Win32_Process | Where-Object {
        ($_.CommandLine -and $_.CommandLine.IndexOf($pack,[StringComparison]::OrdinalIgnoreCase) -ge 0) -or
        ($_.ExecutablePath -and $_.ExecutablePath.StartsWith($plan.candidate+'\',[StringComparison]::OrdinalIgnoreCase))})
    if ($users.Count) {throw 'Test host or client is active'}
}
Assert-IdleHost
$targets = @()
foreach ($rel in @('Intermediate','DerivedDataCache','Plugins/WayfarerRuntime/Intermediate','Saved/Cooked','Saved/StagedBuilds','Saved/Shaders')) {
    $path = [IO.Path]::GetFullPath((Join-Path $pack $rel))
    if (!$path.StartsWith($pack+'\',[StringComparison]::OrdinalIgnoreCase)) {throw 'Cache outside fixed host'}
    if (!(Test-Path -LiteralPath $path)) {continue}
    $ancestor = $path
    while ($ancestor) {
        if ((Get-Item -LiteralPath $ancestor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Linked cache ancestor'}
        $ancestor = [IO.Path]::GetDirectoryName($ancestor)
    }
    $items = @(Get-ChildItem -Recurse -Force -LiteralPath $path)
    if (@($items | Where-Object {$_.Attributes -band [IO.FileAttributes]::ReparsePoint}).Count) {throw 'Linked cache child'}
    $targets += @{path=$path; entries=$items.Count; bytes=[long](($items|Where-Object {!$_.PSIsContainer}|Measure-Object Length -Sum).Sum)}
}
Assert-IdleHost
foreach ($item in $targets) {
    $items = @(Get-ChildItem -Recurse -Force -LiteralPath $item.path)
    if ($items.Count -ne $item.entries -or @($items|Where-Object {$_.Attributes -band [IO.FileAttributes]::ReparsePoint}).Count) {throw 'Cache changed'}
    Remove-Item -LiteralPath $item.path -Recurse -Force
}
$bytes = [long](($targets|ForEach-Object {$_.bytes}|Measure-Object -Sum).Sum)
@{host=$pack;targets=$targets;bytes=$bytes;GiB=[math]::Round($bytes/1GB,3);candidate=$plan.candidate}|
    ConvertTo-Json -Depth 4|Set-Content -LiteralPath (Join-Path $ev 'cleanup.json') -Encoding utf8NoBOM
Write-Output ('Removed {0:N3} GiB of checked test caches' -f ($bytes/1GB))
