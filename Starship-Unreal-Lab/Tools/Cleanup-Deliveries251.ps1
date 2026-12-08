$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$evidence=Join-Path $lab 'Automation/Evidence/Deliveries251-20261030'
$run=Get-Content -LiteralPath (Join-Path $evidence 'native-run.json') -Raw|ConvertFrom-Json
if(-not $run.passed -or $null -ne $run.pid -or -not $run.productionUnchanged){throw 'Native acceptance not complete'}
$root=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerRuntimeBuild'))
$targetHost=[IO.Path]::GetFullPath((Join-Path $root '20261030-202120-0fbe4a12'))
if([IO.Path]::GetDirectoryName($targetHost) -ne $root -or $run.host -ne $targetHost){throw 'Not the fixed host'}
if((Get-Item -LiteralPath $targetHost).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Host link refused'}
$marker=Get-Content -LiteralPath (Join-Path $targetHost 'turret251-marker.json') -Raw|ConvertFrom-Json
if($marker.task -ne 'MAIN251'){throw 'Wrong marker'}
$processes=@(Get-CimInstance Win32_Process -ErrorAction Stop)
if(@($processes|Where-Object{($_.CommandLine -and $_.CommandLine.IndexOf($targetHost,[StringComparison]::OrdinalIgnoreCase)-ge 0) -or ($_.ExecutablePath -and $_.ExecutablePath.StartsWith($targetHost,[StringComparison]::OrdinalIgnoreCase))}).Count){throw 'Host still used'}
$removed=@();[long]$bytes=0
foreach($rel in @('Intermediate','DerivedDataCache')){
 $path=[IO.Path]::GetFullPath((Join-Path $targetHost $rel))
 if(-not $path.StartsWith($targetHost+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Outside fixed host'}
 if(-not(Test-Path -LiteralPath $path)){continue}
 $item=Get-Item -LiteralPath $path -Force
 if(($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or [IO.Path]::GetFullPath((Resolve-Path -LiteralPath $path).Path) -ne $path){throw 'Path/link refused'}
 $items=@(Get-ChildItem -LiteralPath $path -Force -Recurse)
 if(@($items|Where-Object{$_.Attributes -band [IO.FileAttributes]::ReparsePoint}).Count){throw 'Linked descendant'}
 $files=@($items|Where-Object{-not $_.PSIsContainer}|Select-Object FullName,Length,LastWriteTimeUtc)
 [long]$size=($files|Measure-Object Length -Sum).Sum
 foreach($file in $files){$now=Get-Item -LiteralPath $file.FullName;if($now.Length -ne $file.Length -or $now.LastWriteTimeUtc -ne $file.LastWriteTimeUtc){throw 'Cache changed during check'}}
 Remove-Item -LiteralPath $path -Force -Recurse
 $removed+=@{path=$path;bytes=$size;files=$files.Count};$bytes+=$size
}
@{task='MAIN251';bytes=$bytes;removed=$removed;preserved='Content, binaries, source, all inputs and original success/failure evidence';installed=$false;desktopUpdated=$false;gpuLaunched=$false}|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $evidence 'completion.json') -Encoding utf8NoBOM
Write-Output ('Removed ended-host caches: '+$bytes+' bytes')
