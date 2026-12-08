param([switch]$Staged)
$ErrorActionPreference = 'Stop'
$lab = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$number = if ($Staged) { '285' } else { '284' }
$evidence = Join-Path $lab "Automation/Evidence/MineMaterial$number-20261101"
$candidate = Get-Content -Raw -LiteralPath (Join-Path $evidence 'candidate.json') | ConvertFrom-Json
$archive = [IO.Path]::GetFullPath($candidate.archive)
if ($candidate.task -ne "MAIN$number" -or !$candidate.testOnly -or
    (Split-Path -Parent $archive) -ne (Join-Path $lab 'Builds') -or
    (Split-Path -Leaf $archive) -notmatch ("^Mine$number"+'-test-(\d{6})$')) { throw 'Unexpected archive' }
$static = Get-Content -Raw -LiteralPath (Join-Path $evidence ('build-'+$Matches[1]+'/static.json')) | ConvertFrom-Json
$keep = Join-Path $archive 'Windows'
$hostPath = [IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerPackaging/20261031-182805-0c5b8b53'))
$stage = [IO.Path]::GetFullPath((Join-Path $hostPath 'Saved/StagedBuilds/Windows'))
if (!$static.testOnly -or !$static.passed -or $static.root -ne $keep) { throw 'Test package unverified' }
foreach ($proc in (Get-CimInstance Win32_Process | Where-Object { $_.Name -in @('UnrealEditor-Cmd.exe','UnrealEditor.exe','dotnet.exe','WayfarerCandidate-Win64-Shipping.exe') })) {
    if ($proc.CommandLine -and ($proc.CommandLine.Contains($hostPath) -or $proc.CommandLine.Contains($archive))) { throw 'Host in use' }
}
$files = foreach ($pair in $static.hashes.psobject.Properties) {
    if ($pair.Name -match '(^|[\\/])(\.\.|PlayerData|Saved|Automation)([\\/]|$)' -or [IO.Path]::IsPathRooted($pair.Name)) { throw 'Unexpected manifest path' }
    foreach ($base in @($keep,$stage)) {
        $file = [IO.Path]::GetFullPath((Join-Path $base $pair.Name))
        if (!$file.StartsWith($base+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Path outside expected root' }
        $item = Get-Item -LiteralPath $file
        if ($item.PSIsContainer -or $item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected file' }
        for ($dir = $item.Directory; $dir; $dir = $dir.Parent) { if ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked directory' } }
        if ((Get-FileHash -LiteralPath $file).Hash -ne $pair.Value) { throw 'Changed package file' }
        if ($base -eq $stage) { $item }
    }
}
if ($Staged) {
    $captures = foreach ($series in '284','285') {
        $set = Join-Path $lab "Automation/Evidence/MineMaterial$series-20261101"
        $definition = Get-Content -LiteralPath (Join-Path $set 'candidate.json') -Raw | ConvertFrom-Json
        foreach ($height in '1080','720') {
            $run = Get-Content -Raw -LiteralPath (Join-Path $set "shipping-$height.json") | ConvertFrom-Json
            if ($run.pid -or !$run.passed -or $run.task -ne "MAIN$series" -or $run.archive -ne (Join-Path $definition.archive 'Windows')) { throw 'Unverified capture' }
            $uid = Split-Path -Leaf $run.fixture
            $fixture = [IO.Path]::GetFullPath($run.fixture)
            if ($uid -notmatch '^save_package_[0-9a-f]{32}$' -or $fixture -ne (Join-Path $run.archive "WayfarerCandidate\Automation\Verification\$uid")) { throw 'Unexpected fixture' }
            $out = [IO.Path]::GetFullPath($run.out)
            if ((Split-Path -Parent $out) -ne (Join-Path $lab 'Automation\Evidence\ShippingAcceptance')) { throw 'Unexpected result directory' }
            $report = Get-Content -Raw -LiteralPath (Join-Path $out 'phase-37.json') | ConvertFrom-Json
            foreach ($shot in $report.presentationMetrics.images) {
                if ($shot.file -notmatch ("^mine$series"+'-(switch-)?\d{2}\.png$')) { throw 'Not an owned capture' }
                $copy = Get-Item -LiteralPath (Join-Path $fixture $shot.file)
                $retained = Get-Item -LiteralPath (Join-Path $out $shot.file)
                foreach ($item in @($copy,$retained)) {
                    if ($item.PSIsContainer -or $item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected capture type' }
                    for ($dir=$item.Directory; $dir; $dir=$dir.Parent) { if ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked capture path' } }
                }
                if ((Get-FileHash -LiteralPath $copy.FullName).Hash -ne (Get-FileHash -LiteralPath $retained.FullName).Hash) { throw 'Capture copies differ' }
                $copy
            }
        }
    }
    $files += $captures
}
if (($files.FullName | Sort-Object -Unique).Count -ne $files.Count) { throw 'Duplicate removal paths' }
$bytes = ($files | Measure-Object Length -Sum).Sum
foreach ($file in $files) { Remove-Item -LiteralPath $file.FullName -Force }
@{ bytes=$bytes; files=$files.Count; retained=$keep; source=$stage } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'cleanup.json') -Encoding utf8
Write-Output ("Recovered {0:N1} MiB ({1} duplicate files)." -f ($bytes/1MB),$files.Count)
