$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$out=Join-Path $lab 'Automation/Evidence/Flight275-20261031'
$run=Get-Content -LiteralPath (Join-Path $out 'run.json') -Raw | ConvertFrom-Json
if(-not $run.passed -or -not $run.productionUnchanged -or $run.state -ne 'completed' -or $run.pid){throw 'Run incomplete'}
$root=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerRuntimeBuild'))
$targetHost=[IO.Path]::GetFullPath((Join-Path $root '20261029-200714-340daa6c'))
if([IO.Path]::GetDirectoryName($targetHost) -ne $root -or $run.host -ne $targetHost){throw 'Host mismatch'}
$marker=Get-Content -LiteralPath (Join-Path $targetHost 'flight275-marker.json') -Raw | ConvertFrom-Json
if($marker.task -ne 'MAIN275' -or $marker.evidence -ne $run.evidence){throw 'Marker mismatch'}
$processes=@(Get-CimInstance Win32_Process -ErrorAction Stop)
if(@($processes|Where-Object{($_.CommandLine -and $_.CommandLine.IndexOf($targetHost,[StringComparison]::OrdinalIgnoreCase)-ge 0) -or ($_.ExecutablePath -and $_.ExecutablePath.StartsWith($targetHost,[StringComparison]::OrdinalIgnoreCase))}).Count){throw 'Host occupied'}
$removed=@();[long]$bytes=0
foreach($rel in @('Intermediate','DerivedDataCache','Plugins/WayfarerRuntime/Intermediate')){
    $path=[IO.Path]::GetFullPath((Join-Path $targetHost $rel))
    if(-not $path.StartsWith($targetHost+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Outside host'}
    if(-not(Test-Path -LiteralPath $path)){continue}
    $ancestor=$path
    while($ancestor -ne $root){
        if((Get-Item -LiteralPath $ancestor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Linked ancestor'}
        $ancestor=[IO.Path]::GetDirectoryName($ancestor)
    }
    $items=@(Get-ChildItem -LiteralPath $path -Recurse -Force)
    if(@($items|Where-Object{$_.Attributes -band [IO.FileAttributes]::ReparsePoint}).Count){throw 'Linked child'}
    $files=@($items|Where-Object{-not $_.PSIsContainer}|ForEach-Object{@{path=$_.FullName;bytes=$_.Length;time=$_.LastWriteTimeUtc.ToString('o')}})
    $size=[long](($files|Measure-Object bytes -Sum).Sum)
    @{task='MAIN275';path=$path;files=$files}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $out ('cleanup-'+($rel.Replace('/','-'))+'-plan.json')) -Encoding utf8
    foreach($f in $files){$now=Get-Item -LiteralPath $f.path;if($now.Length -ne $f.bytes -or $now.LastWriteTimeUtc.ToString('o') -ne $f.time){throw 'Cache changed'}}
    Remove-Item -LiteralPath $path -Recurse -Force
    $removed+=@{path=$path;bytes=$size};$bytes+=$size
}
$record=@{task='MAIN275';host=$targetHost;removed=$removed;bytes=$bytes;GiB=[math]::Round($bytes/1GB,3);preserved=@('Content','Source','Binaries','Saved','Verification','evidence','candidates','rollback','author files','player saves','Unity')}
$record|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $out 'cleanup.json') -Encoding utf8
$record|ConvertTo-Json -Depth 4
