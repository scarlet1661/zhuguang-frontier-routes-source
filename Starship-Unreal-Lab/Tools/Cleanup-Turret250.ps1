$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$evidence=Join-Path $lab 'Automation/Evidence/Turret250-20261030'
$root=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerRuntimeBuild'))
$hosts=@('20261030-201956-4e38c994','20261030-202120-0fbe4a12')
$processes=@(Get-CimInstance Win32_Process -ErrorAction Stop)
$removed=@(); $skipped=@(); [long]$bytes=0
foreach($id in $hosts){
    $hostPath=[IO.Path]::GetFullPath((Join-Path $root $id))
    if([IO.Path]::GetDirectoryName($hostPath) -ne $root){throw 'Outside fixed workspace'}
    $marker=Get-Content -LiteralPath (Join-Path $hostPath 'turret250-marker.json') -Raw|ConvertFrom-Json
    if($marker.task -ne 'MAIN250'){throw 'Wrong task marker'}
    $active=@($processes | Where-Object {($_.CommandLine -and $_.CommandLine.IndexOf($hostPath,[StringComparison]::OrdinalIgnoreCase) -ge 0) -or ($_.ExecutablePath -and $_.ExecutablePath.StartsWith($hostPath,[StringComparison]::OrdinalIgnoreCase))})
    if($active.Count){$skipped+=@{host=$hostPath;reason='owned path still referenced';pids=@($active.ProcessId)};continue}
    foreach($rel in @('Intermediate','DerivedDataCache','Plugins/Turret250Preview/Intermediate')){
        $target=[IO.Path]::GetFullPath((Join-Path $hostPath $rel))
        if(-not $target.StartsWith($hostPath+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Cache path escaped host'}
        if(-not(Test-Path -LiteralPath $target)){continue}
        $item=Get-Item -LiteralPath $target -Force
        if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'No link deletion'}
        $resolved=(Resolve-Path -LiteralPath $target).Path
        if([IO.Path]::GetFullPath($resolved) -ne $target){throw 'Unexpected resolved path'}
        $items=@(Get-ChildItem -LiteralPath $target -Force -Recurse)
        if(@($items|Where-Object{$_.Attributes -band [IO.FileAttributes]::ReparsePoint}).Count){throw 'Linked entry in cache'}
        [long]$size=($items|Where-Object{-not $_.PSIsContainer}|Measure-Object Length -Sum).Sum
        Remove-Item -LiteralPath $target -Recurse -Force -ErrorAction Stop
        $bytes+=$size;$removed+=@{path=$target;bytes=$size}
    }
}
@{task='MAIN250';removed=$removed;bytes=$bytes;skipped=$skipped;preserved='Content, Binaries, source, inputs, evidence and all author files';gpuDeferred='Player active; no continuing test';installed=$false;desktopUpdated=$false}|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $evidence 'completion.json') -Encoding utf8NoBOM
Write-Output ('Removed ended-host caches: '+$bytes+' bytes; skipped hosts: '+$skipped.Count)
