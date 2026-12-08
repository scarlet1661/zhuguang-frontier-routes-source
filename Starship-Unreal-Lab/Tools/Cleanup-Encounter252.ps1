$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$evidence=Join-Path $lab 'Automation/Evidence/EncounterPresentation252-20261030'
$run=Get-Content -LiteralPath (Join-Path $evidence 'review.json') -Raw|ConvertFrom-Json
if(-not $run.passed -or -not $run.productionUnchanged){throw 'Acceptance has not completed'}
$followup=Join-Path $lab 'Automation/Evidence/Combat254-20261030/review.json'
if(Test-Path -LiteralPath $followup){
 $latest=Get-Content -LiteralPath $followup -Raw|ConvertFrom-Json
 if(-not $latest.nativePlannerCpuVerified -or -not $latest.productionUnchanged){throw 'MAIN254 follow-up not completed'}
 $finalStatus=Get-Content -LiteralPath (Join-Path $latest.runtimeEvidence 'status.json') -Raw|ConvertFrom-Json
 if($finalStatus.state -ne 'completed' -or -not $finalStatus.passed -or $finalStatus.pid){throw 'MAIN254 runner not completed'}
}
$root=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerRuntimeBuild'))
$targetHost=[IO.Path]::GetFullPath((Join-Path $root '20261029-200714-340daa6c'))
if([IO.Path]::GetDirectoryName($targetHost) -ne $root -or $run.host -ne $targetHost){throw 'Not fixed CPU host'}
$marker=Get-Content -LiteralPath (Join-Path $targetHost 'encounter252-marker.json') -Raw|ConvertFrom-Json
if($marker.task -ne 'MAIN252'){throw 'Wrong marker'}
$cleanupTask='MAIN252'
if(Test-Path -LiteralPath (Join-Path $targetHost 'flight255-marker.json')){
 $flightEvidence=Join-Path $lab 'Automation/Evidence/FlightPath255-20261030'
 $flightReview=Get-Content -LiteralPath (Join-Path $flightEvidence 'review.json') -Raw|ConvertFrom-Json
 if(-not $flightReview.passed -or -not $flightReview.nativeCpuVerified -or -not $flightReview.productionUnchanged -or $flightReview.host -ne $targetHost){throw 'MAIN255 acceptance incomplete'}
 $flightLatest=@(Get-ChildItem -LiteralPath $flightEvidence -Directory -Filter 'runtime-*'|Sort-Object Name)[-1]
 if($flightLatest.FullName -ne $flightReview.runtimeEvidence){throw 'Newer MAIN255 work has not completed'}
 $flightStatus=Get-Content -LiteralPath (Join-Path $flightLatest.FullName 'status.json') -Raw|ConvertFrom-Json
 if($flightStatus.state -ne 'completed' -or -not $flightStatus.passed -or -not $flightStatus.productionUnchanged -or $flightStatus.pid){throw 'MAIN255 runner incomplete'}
 $evidence=$flightEvidence;$cleanupTask='MAIN255'
}
if(Test-Path -LiteralPath (Join-Path $targetHost 'flight256-marker.json')){
 $pilotEvidence=Join-Path $lab 'Automation/Evidence/FlightPilot256-20261030'
 $pilotReview=Get-Content -LiteralPath (Join-Path $pilotEvidence 'review.json') -Raw|ConvertFrom-Json
 if(-not $pilotReview.passed -or -not $pilotReview.nativeCpuVerified -or -not $pilotReview.productionUnchanged -or $pilotReview.host -ne $targetHost){throw 'MAIN256 acceptance incomplete'}
 $pilotLatest=@(Get-ChildItem -LiteralPath $pilotEvidence -Directory -Filter 'runtime-*'|Sort-Object Name)[-1]
 if($pilotLatest.FullName -ne $pilotReview.runtimeEvidence){throw 'Newer MAIN256 work has not completed'}
 $pilotStatus=Get-Content -LiteralPath (Join-Path $pilotLatest.FullName 'status.json') -Raw|ConvertFrom-Json
 if($pilotStatus.state -ne 'completed' -or -not $pilotStatus.passed -or -not $pilotStatus.productionUnchanged -or $pilotStatus.pid){throw 'MAIN256 runner incomplete'}
 $evidence=$pilotEvidence;$cleanupTask='MAIN256'
}
if((Get-Item -LiteralPath $targetHost).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Host link refused'}
$processes=@(Get-CimInstance Win32_Process -ErrorAction Stop)
if(@($processes|Where-Object{($_.CommandLine -and $_.CommandLine.IndexOf($targetHost,[StringComparison]::OrdinalIgnoreCase)-ge 0) -or ($_.ExecutablePath -and $_.ExecutablePath.StartsWith($targetHost,[StringComparison]::OrdinalIgnoreCase))}).Count){throw 'Host still used'}
$removed=@();[long]$bytes=0
foreach($rel in @('Intermediate','DerivedDataCache','Plugins/WayfarerRuntime/Intermediate')){
 $path=[IO.Path]::GetFullPath((Join-Path $targetHost $rel))
 if(-not $path.StartsWith($targetHost+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Outside fixed host'}
 if(-not(Test-Path -LiteralPath $path)){continue}
 $ancestor=$path
 while($ancestor -ne $root){
  if((Get-Item -LiteralPath $ancestor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Linked ancestor'}
  $ancestor=[IO.Path]::GetDirectoryName($ancestor)
 }
 if([IO.Path]::GetFullPath((Resolve-Path -LiteralPath $path).Path) -ne $path){throw 'Unresolved target'}
 $items=@(Get-ChildItem -LiteralPath $path -Force -Recurse)
 if(@($items|Where-Object{$_.Attributes -band [IO.FileAttributes]::ReparsePoint}).Count){throw 'Linked descendant'}
 $files=@($items|Where-Object{-not $_.PSIsContainer}|Select-Object FullName,Length,LastWriteTimeUtc)
 [long]$size=($files|Measure-Object Length -Sum).Sum
 foreach($file in $files){$now=Get-Item -LiteralPath $file.FullName;if($now.Length -ne $file.Length -or $now.LastWriteTimeUtc -ne $file.LastWriteTimeUtc){throw 'Cache still changing'}}
 Remove-Item -LiteralPath $path -Force -Recurse
 $removed+=@{path=$path;bytes=$size;files=$files.Count};$bytes+=$size
}
@{task=$cleanupTask;bytes=$bytes;removed=$removed;preserved='Content, Binaries, Source, inputs, synthetic saves, all success/failure evidence';installed=$false;desktopUpdated=$false;gpuLaunched=$false}|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $evidence 'completion.json') -Encoding utf8NoBOM
Write-Output ('Removed ended-host caches: '+$bytes+' bytes')
