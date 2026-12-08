$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$evidence=Join-Path $lab 'Automation/Evidence/Client266-20261031'
$review=Get-Content -LiteralPath (Join-Path $evidence 'retention-check.json') -Raw | ConvertFrom-Json
if(-not $review.passed -or -not $review.candidateUnchanged -or -not $review.productionUnchanged -or -not $review.pointersRestored){throw 'Retention check incomplete'}
$run=Get-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/ShippingAcceptance/20261031-155431-9516f991/status.json') -Raw | ConvertFrom-Json
if($run.pid -or -not $run.endedAt -or $run.error -ne 'User game appeared: stop only this audit and defer'){throw 'Unexpected acceptance state'}
$root=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerPackaging'))
$targetHost=[IO.Path]::GetFullPath((Join-Path $root '20261031-001700-ca683258'))
if([IO.Path]::GetDirectoryName($targetHost) -ne $root -or $review.host -ne $targetHost){throw 'Host mismatch'}
$marker=Get-Content -LiteralPath (Join-Path $targetHost 'client266-marker.json') -Raw | ConvertFrom-Json
if($marker.task -ne 'MAIN266'){throw 'Wrong fixed host marker'}
function Assert-Unoccupied {
 $processes=@(Get-CimInstance Win32_Process -ErrorAction Stop)
 if(@($processes|Where-Object{($_.CommandLine -and $_.CommandLine.IndexOf($targetHost,[StringComparison]::OrdinalIgnoreCase)-ge 0) -or ($_.ExecutablePath -and $_.ExecutablePath.StartsWith($targetHost,[StringComparison]::OrdinalIgnoreCase))}).Count){throw 'Host still in use'}
 if(@($processes|Where-Object{$_.ExecutablePath -and $_.ExecutablePath.StartsWith($review.candidate+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)}).Count){throw 'Candidate still running'}
}
Assert-Unoccupied
$targets=@();$inventory=@();[long]$bytes=0
foreach($rel in @('Intermediate','DerivedDataCache','Plugins/WayfarerRuntime/Intermediate','Saved/Cooked','Saved/StagedBuilds','Saved/Shaders')){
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
 $files=@($items|Where-Object{-not $_.PSIsContainer})
 $size=[long](($files|Measure-Object Length -Sum).Sum)
 foreach($file in $files){$inventory+=@{path=$file.FullName;bytes=$file.Length;lastWriteUtc=$file.LastWriteTimeUtc.Ticks}}
 $targets+=@{path=$path;bytes=$size;entries=$items.Count};$bytes+=$size
}
# Resolve and validate all six allowlisted cache targets before any removal.
@{task='MAIN266';host=$targetHost;targets=$targets;files=$inventory}|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $evidence 'cleanup-inventory.json') -Encoding utf8
Assert-Unoccupied
foreach($item in $inventory){
 $file=Get-Item -LiteralPath $item.path -Force
 if($file.Length -ne $item.bytes -or $file.LastWriteTimeUtc.Ticks -ne $item.lastWriteUtc -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Cache changed after inventory'}
}
foreach($item in $targets){
 $children=@(Get-ChildItem -LiteralPath $item.path -Recurse -Force)
 if($children.Count -ne $item.entries -or @($children|Where-Object{$_.Attributes -band [IO.FileAttributes]::ReparsePoint}).Count){throw 'Cache directory changed'}
 Remove-Item -LiteralPath $item.path -Recurse -Force
 if(Test-Path -LiteralPath $item.path){throw 'Removal incomplete'}
}
$record=@{task='MAIN266';passed=$true;host=$targetHost;removed=$targets;bytes=$bytes;GiB=[math]::Round($bytes/1GB,3);preserved=@('Content','Source','Binaries','Config','Saved other than three named generated directories','UATLogs','Verification','evidence','candidates','rollback','author files','player saves','Unity')}
$record|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $evidence 'cleanup.json') -Encoding utf8
$record|ConvertTo-Json -Depth 4
