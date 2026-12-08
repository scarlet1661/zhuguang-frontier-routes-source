param([switch]$Takeover)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '../Workflow/CleanupScope.ps1')
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$task=if($Takeover){'288'}else{'287'}
$e=[IO.Path]::GetFullPath((Join-Path $lab "Automation/Evidence/Dock$task-20261101"))
$hostRoot=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerRuntimeBuild/20261029-200714-340daa6c'))
$r=Get-Content -Encoding utf8 -Raw -LiteralPath (Join-Path $e 'native.json')|ConvertFrom-Json
if(!$r.passed -or !$r.hostRestored -or $r.task -ne "MAIN$task" -or [IO.Path]::GetDirectoryName($r.runs) -ne $e){throw 'Unknown test'}
function Assert-Safe($value,$boundary) {
    return (Assert-WfGeneratedPath $value $boundary -Tree)
}
$active=Get-CimInstance Win32_Process -Filter "Name='UnrealEditor-Cmd.exe' OR Name='UnrealEditor.exe' OR Name='dotnet.exe'"
if($active|Where-Object { $_.CommandLine -and $_.CommandLine.IndexOf($hostRoot,[StringComparison]::OrdinalIgnoreCase) -ge 0 }){throw 'Host in use'}
$archive=Join-Path $e 'TestProfiles'
$null=New-Item -ItemType Directory -Force -Path $archive
$null=Assert-Safe $archive $e
$profiles=@()
foreach($name in @('before','after')) {
    $j=Get-Content -Encoding utf8 -Raw -LiteralPath (Join-Path $r.runs "$name/dock$task-native.json")|ConvertFrom-Json
    if(!$j.passed -or $j.journey.fixture -notmatch '20261029-200714-340daa6c/Automation/Verification/(save_flight256_[A-F0-9]{32})$'){throw 'Unknown fixture'}
    $id=$Matches[1]; $dest=[IO.Path]::GetFullPath((Join-Path $archive $id))
    if([IO.Path]::GetDirectoryName($dest) -ne $archive -or (Test-Path -LiteralPath $dest)){throw 'Archive conflict'}
    $src=Assert-Safe (Join-Path $hostRoot "Automation/Verification/$id") $hostRoot
    Move-Item -LiteralPath $src -Destination $dest
    $profiles+=@($dest)
}
$build=Assert-Safe (Join-Path $hostRoot 'Plugins/WayfarerRuntime/Intermediate/Build') $hostRoot
$started=if($Takeover){(Get-Item -LiteralPath $e).CreationTime}else{(Get-Item -LiteralPath (Join-Path $e '152148-023457')).CreationTime}
$generated=(Get-Item -LiteralPath $build).CreationTime -ge $started
$bytes=0
. (Join-Path $lab 'Tools/Workflow/cache-policy.ps1')
$cacheBytes=(Get-ChildItem -LiteralPath $build -File -Recurse|Measure-Object -Sum Length).Sum
$disposition=Get-WfCacheDisposition $build $cacheBytes (Get-Item -LiteralPath $build).LastWriteTimeUtc ([IO.DriveInfo]::new([IO.Path]::GetPathRoot($build)).AvailableFreeSpace)
if($generated -and $disposition -ne 'keep-hot'){
    $bytes=(Get-ChildItem -LiteralPath $build -File -Recurse|Measure-Object -Sum Length).Sum
    Remove-Item -Recurse -LiteralPath $build -Force
}
$empty=Join-Path $e '152119-401006'
if(!$Takeover -and (Test-Path -LiteralPath $empty)){$empty=Assert-Safe $empty $e; if(@(Get-ChildItem -LiteralPath $empty -Force).Count -eq 0){Remove-Item -LiteralPath $empty}}
@{archivedProfiles=$profiles;removedIntermediateBytes=$bytes;testHost=$hostRoot}|ConvertTo-Json|Set-Content -Encoding utf8 -LiteralPath (Join-Path $e 'cleanup.json')
