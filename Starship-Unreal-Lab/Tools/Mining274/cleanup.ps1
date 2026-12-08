#requires -Version 7.0
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$evidence=Join-Path $lab 'Automation/Evidence/MiningMaterials274-20261031'
$tempRoot=[IO.Path]::GetFullPath((Join-Path ([IO.Path]::GetTempPath()) 'WayfarerRuntimeBuild'))
$active=@(Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('UnrealEditor.exe','UnrealEditor-Cmd.exe','dotnet.exe','WayfarerCandidate-Win64-Shipping.exe')} | ForEach-Object { [string]$_.CommandLine })
function Assert-NoLinks([string]$target) {
    $item=Get-Item -LiteralPath $target
    for($parent=$item;$null -ne $parent;$parent=$parent.Parent) {
        if($parent.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Linked target: $target"}
    }
    foreach($entry in Get-ChildItem -LiteralPath $target -Recurse -Force) {
        if($entry.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Linked child: $($entry.FullName)"}
    }
}
function Assert-Unused([string]$target) {
    foreach($line in $active){if($line.Replace('\','/').ToLowerInvariant().Contains($target.Replace('\','/').ToLowerInvariant())){throw 'Task path still referenced by running process'}}
}
$removed=@();$archived=@()
foreach($dir in Get-ChildItem -LiteralPath $evidence -Directory -Filter 'native-*') {
    $state=Get-Content -LiteralPath (Join-Path $dir.FullName 'status.json') -Raw | ConvertFrom-Json
    if($null -ne $state.pid){throw 'Native process not complete'}
    # Keep current successful host/cache for pending material GPU work.
    if($state.state -ne 'failed'){continue}
    $hostPath=[IO.Path]::GetFullPath($state.host)
    if((Split-Path -Parent $hostPath) -ne $tempRoot){throw 'Host outside task temp root'}
    $marker=Get-Content -LiteralPath (Join-Path $hostPath 'mining274-marker.json') -Raw | ConvertFrom-Json
    if($marker.task -ne 'MAIN274'){throw 'Wrong owner marker'}
    Assert-Unused $hostPath
    foreach($name in @('Intermediate','DerivedDataCache')) {
        $target=[IO.Path]::GetFullPath((Join-Path $hostPath $name))
        if((Split-Path -Parent $target) -ne $hostPath){throw 'Invalid cache path'}
        if(-not(Test-Path -LiteralPath $target)){continue}
        Assert-NoLinks $target
        $files=@(Get-ChildItem -LiteralPath $target -Recurse -File -Force)
        $rows=@($files | ForEach-Object {@{path=$_.FullName;length=$_.Length;lastWriteUtc=$_.LastWriteTimeUtc.ToString('o')}})
        $bytes=($files | Measure-Object Length -Sum).Sum
        $record=@{path=$target;bytes=$bytes;files=$rows}
        $removed+=$record
        @{task='MAIN274';planned=$removed} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $evidence 'cleanup-plan.json') -Encoding utf8NoBOM
        foreach($r in $rows){$now=Get-Item -LiteralPath $r.path;if($now.Length -ne $r.length -or $now.LastWriteTimeUtc.ToString('o') -ne $r.lastWriteUtc){throw 'Cache changed before removal'}}
        Remove-Item -LiteralPath $target -Recurse -Force
    }
}
$fixtureRoot=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/Wayfarer-Playable-273/Windows/WayfarerCandidate/Automation/Verification'))
$archiveRoot=Join-Path $evidence 'TestProfiles'
New-Item -ItemType Directory -Path $archiveRoot -Force | Out-Null
foreach($mode in @('1080','720')) {
    $state=Get-Content -LiteralPath (Join-Path $evidence ('flight'+$mode+'.json')) -Raw | ConvertFrom-Json
    if(-not $state.passed -or $null -ne $state.pid){throw 'Flight test incomplete'}
    $target=[IO.Path]::GetFullPath($state.fixture)
    if((Split-Path -Parent $target) -ne $fixtureRoot -or (Split-Path -Leaf $target) -notmatch '^save_package_[0-9a-f]{32}$'){throw 'Invalid test fixture'}
    Assert-Unused $target;Assert-NoLinks $target
    $destination=[IO.Path]::GetFullPath((Join-Path $archiveRoot (Split-Path -Leaf $target)))
    if((Split-Path -Parent $destination) -ne [IO.Path]::GetFullPath($archiveRoot) -or (Test-Path -LiteralPath $destination)){throw 'Invalid archive destination'}
    # Screenshots are already copied to immutable evidence. Retain one copy.
    $fileRows=@(Get-ChildItem -LiteralPath $target -Recurse -File -Force | ForEach-Object {
        $rel=[IO.Path]::GetRelativePath($target,$_.FullName)
        @{relative=$rel;sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash;length=$_.Length}
    })
    Copy-Item -LiteralPath $target -Destination $destination -Recurse
    foreach($r in $fileRows){if((Get-FileHash -LiteralPath (Join-Path $destination $r.relative) -Algorithm SHA256).Hash -ne $r.sha256){throw 'Archive differs'}}
    @{task='MAIN274';source=$target;destination=$destination;files=$fileRows} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $evidence ('fixture-'+$mode+'-archive.json')) -Encoding utf8NoBOM
    Assert-Unused $target
    foreach($r in $fileRows){if((Get-FileHash -LiteralPath (Join-Path $target $r.relative) -Algorithm SHA256).Hash -ne $r.sha256){throw 'Fixture changed'}}
    Remove-Item -LiteralPath $target -Recurse -Force
    foreach($r in $fileRows | Where-Object {([IO.Path]::GetExtension($_.relative) -eq '.png') -and $_.relative -notmatch '[/\\]'}) {
        $copy=Join-Path $state.output $r.relative
        if((Get-FileHash -LiteralPath $copy -Algorithm SHA256).Hash -ne $r.sha256){throw 'Screenshot evidence differs'}
        Remove-Item -LiteralPath (Join-Path $destination $r.relative)
    }
    $archived+=@{source=$target;destination=$destination;files=$fileRows.Count;imagesRetainedAt=$state.output}
}
$result=@{task='MAIN274';removedBytes=($removed | Measure-Object bytes -Sum).Sum;targets=@($removed | ForEach-Object {@{path=$_.path;bytes=$_.bytes;files=$_.files.Count}});testProfiles=$archived;personalSaveAccessed=$false;currentGpuHostRetained=$true}
$result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $evidence 'cleanup.json') -Encoding utf8NoBOM
$result | ConvertTo-Json -Depth 5
