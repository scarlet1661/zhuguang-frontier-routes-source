param([ValidateSet('Plan','Apply')][string]$Mode = 'Plan')
$ErrorActionPreference = 'Stop'
$lab = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$evidence = Join-Path $lab 'Automation/Evidence/Release-20261027'
$planFile = Join-Path $evidence 'cleanup-plan.json'
$resultFile = Join-Path $evidence 'cleanup-result.json'
$roots = @([IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerRuntimeBuild')), [IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerPackaging')))
$keep = @('20261027-132310-be1a97e9','20261027-131037-d9da3edd','20261027-124816-cd7448e5','20261027-132624-9ba354c5','20261024-175314-a2b614aa')
$suffixes = @('Intermediate','Plugins\WayfarerRuntime\Intermediate','DerivedDataCache','Saved\Cooked','Saved\StagedBuilds','Saved\Shaders')
function Write-Json($path,$value) { [IO.File]::WriteAllText($path,($value | ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false)) }
function Check-Path([string]$path) {
    $full = [IO.Path]::GetFullPath($path)
    $root = $roots | Where-Object { $full.StartsWith($_+'\',[StringComparison]::OrdinalIgnoreCase) }
    if (@($root).Count -ne 1) { throw "Outside fixed cache roots: $full" }
    $rel = $full.Substring($root.Length+1).Split('\',2)
    if ($rel.Count -ne 2 -or $rel[0] -notmatch '^20\d{6}-\d{6}(-\d{3})?-[0-9a-f]{8}$' -or $keep -contains $rel[0] -or $suffixes -notcontains $rel[1]) { throw "Not an approved old cache: $full" }
    $hostDir = Join-Path $root $rel[0]
    $marker = if ($root.EndsWith('WayfarerPackaging')) { 'package-source-manifest.json' } else { 'HostProject.uproject' }
    if (!(Test-Path -LiteralPath (Join-Path $hostDir $marker) -PathType Leaf)) { throw "Missing generated host marker: $hostDir" }
    $current = $full
    while ($current.Length -ge $root.Length) {
        $item = Get-Item -LiteralPath $current -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Link refused: $current" }
        if ($current -eq $root) { break }; $current = [IO.Path]::GetDirectoryName($current)
    }
    return $hostDir
}
function Snapshot([string]$path) {
    $null = Check-Path $path
    $all = @(Get-ChildItem -LiteralPath $path -Force -Recurse)
    if ($all | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }) { throw "Nested link refused: $path" }
    $files = @($all | Where-Object { !$_.PSIsContainer } | Sort-Object FullName)
    $rows = [Text.StringBuilder]::new(); [long]$bytes = 0
    foreach ($f in $files) { $bytes += $f.Length; $null=$rows.AppendLine($f.FullName.Substring($path.Length+1)+'|'+$f.Length+'|'+$f.LastWriteTimeUtc.Ticks) }
    $digest = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($rows.ToString())))
    return [ordered]@{path=$path; bytes=$bytes; files=$files.Count; metadataSha256=$digest}
}
function Check-Processes($targets) {
    # Read only. Never stop a user's processes or save their command lines.
    $processes = @(Get-CimInstance Win32_Process)
    foreach ($t in $targets) {
        $hostDir = Check-Path $t.path
        foreach ($p in $processes) {
            if (($p.ExecutablePath -and $p.ExecutablePath.StartsWith($hostDir+'\',[StringComparison]::OrdinalIgnoreCase)) -or ($p.CommandLine -and $p.CommandLine.Contains($hostDir,[StringComparison]::OrdinalIgnoreCase))) {
                throw "Host still referenced by PID $($p.ProcessId): $hostDir"
            }
        }
    }
}
if ($Mode -eq 'Plan') {
    $targets = @()
    foreach ($root in $roots) {
        foreach ($hostDir in Get-ChildItem -LiteralPath $root -Directory) {
            if ($keep -contains $hostDir.Name -or $hostDir.Name -notmatch '^20\d{6}-\d{6}(-\d{3})?-[0-9a-f]{8}$') { continue }
            foreach ($suffix in $suffixes) {
                $path = Join-Path $hostDir.FullName $suffix
                if (Test-Path -LiteralPath $path -PathType Container) { $targets += Snapshot $path }
            }
        }
    }
    Check-Processes $targets
    [long]$totalBytes=0; foreach($t in $targets){$totalBytes += $t.bytes}
    $plan = [ordered]@{task='MAIN-192'; createdAt=[DateTimeOffset]::Now.ToString('o'); roots=$roots; preservedHosts=$keep; scope='Generated compilation/cooking caches only; no source, Content, binaries, logs, backups, desktop builds or saves'; bytes=$totalBytes; targets=$targets}
    Write-Json $planFile $plan
    [pscustomobject]@{mode='plan'; targets=$targets.Count; GiB=[math]::Round($plan.bytes/1GB,2); file=$planFile} | ConvertTo-Json
    exit 0
}
$plan = Get-Content -LiteralPath $planFile -Raw | ConvertFrom-Json
if ($plan.task -ne 'MAIN-192' -or [DateTimeOffset]::Now-[DateTimeOffset]::Parse($plan.createdAt) -gt [TimeSpan]::FromHours(8)) { throw 'Stale or unrelated plan' }
if (Test-Path -LiteralPath $resultFile) { throw 'Existing result: inspect before any retry' }
Check-Processes $plan.targets
foreach ($t in $plan.targets) {
    $snap=Snapshot $t.path
    if ($snap.metadataSha256 -ne $t.metadataSha256 -or $snap.bytes -ne $t.bytes) { throw "Cache changed since inventory: $($t.path)" }
}
$drive=[IO.DriveInfo]::new([IO.Path]::GetPathRoot($roots[0]))
$result=[ordered]@{task='MAIN-192'; startedAt=[DateTimeOffset]::Now.ToString('o'); state='deleting'; planSha256=(Get-FileHash -LiteralPath $planFile -Algorithm SHA256).Hash; freeBefore=$drive.AvailableFreeSpace; bytesRemoved=0L; deleted=@(); error=$null}
Write-Json $resultFile $result
try {
    foreach ($t in $plan.targets) {
        # One shell, literal paths, canonical boundaries and link checks repeated immediately before deletion.
        $snap=Snapshot $t.path
        if ($snap.metadataSha256 -ne $t.metadataSha256) { throw "Concurrent change: $($t.path)" }
        $null=Check-Path $t.path
        Remove-Item -LiteralPath $t.path -Recurse -Force
        if (Test-Path -LiteralPath $t.path) { throw "Delete incomplete: $($t.path)" }
        $result.bytesRemoved += [long]$t.bytes
        $result.deleted += [ordered]@{path=$t.path; bytes=$t.bytes; files=$t.files}
        if ($result.deleted.Count%20 -eq 0) { Write-Json $resultFile $result; Write-Output ('Removed caches: '+$result.deleted.Count+'/'+$plan.targets.Count) }
    }
    $result.state='completed'
} catch { $result.state='failed'; $result.error=$_.Exception.Message; throw }
finally {
    $result.endedAt=[DateTimeOffset]::Now.ToString('o'); $result.freeAfter=$drive.AvailableFreeSpace
    $result.freeSpaceDelta=$result.freeAfter-$result.freeBefore
    Write-Json $resultFile $result
}
[pscustomobject]@{state=$result.state; directories=$result.deleted.Count; logicalGiB=[math]::Round($result.bytesRemoved/1GB,2); freeGiB=[math]::Round($result.freeSpaceDelta/1GB,2)} | ConvertTo-Json
