$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$evidence=Join-Path $lab 'Automation/Evidence/Arrival272-20261031'
$review=Get-Content -LiteralPath (Join-Path $evidence 'review.json') -Raw | ConvertFrom-Json
if(-not $review.gpuVerified){throw 'Arrival review incomplete'}
$run=Get-Content -LiteralPath (Join-Path $review.cpu 'status.json') -Raw | ConvertFrom-Json
if($run.task -ne 'MAIN272'){throw 'Wrong native run'}
if(-not $run.passed -or -not $run.productionUnchanged -or $run.state -ne 'completed' -or $run.pid){throw 'Native run incomplete'}
$root=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerRuntimeBuild'))
$targetHost=[IO.Path]::GetFullPath((Join-Path $root '20261029-200714-340daa6c'))
if([IO.Path]::GetDirectoryName($targetHost) -ne $root -or $run.host -ne $targetHost){throw 'Host mismatch'}
$marker=Get-Content -LiteralPath (Join-Path $targetHost 'world271-marker.json') -Raw | ConvertFrom-Json
if($marker.task -ne 'MAIN271'){throw 'Wrong fixed host marker'}
$processes=@(Get-CimInstance Win32_Process -ErrorAction Stop)
if(@($processes|Where-Object{($_.CommandLine -and $_.CommandLine.IndexOf($targetHost,[StringComparison]::OrdinalIgnoreCase)-ge 0) -or ($_.ExecutablePath -and $_.ExecutablePath.StartsWith($targetHost,[StringComparison]::OrdinalIgnoreCase))}).Count){throw 'Host still in use'}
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
 $size=[long](($items|Where-Object{-not $_.PSIsContainer}|Measure-Object Length -Sum).Sum)
 # These are the three resolved, allowlisted generated caches only.
 Remove-Item -LiteralPath $path -Recurse -Force
 if(Test-Path -LiteralPath $path){throw 'Removal incomplete'}
 $removed+=@{path=$path;bytes=$size};$bytes+=$size
}
$record=@{task='MAIN272';passed=$true;host=$targetHost;removed=$removed;bytes=$bytes;GiB=[math]::Round($bytes/1GB,3);preserved=@('Content','Source','Binaries','Saved','Verification','evidence','candidates','rollback','author files','player saves','Unity')}
$record|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $evidence 'cleanup.json') -Encoding utf8
$record|ConvertTo-Json -Depth 4

