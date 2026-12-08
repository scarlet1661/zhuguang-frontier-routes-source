# Only regenerateable caches of the ended, fixed MAIN273 packaging host.
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$e=Join-Path $lab 'Automation/Evidence/Playable273-20261031'
$hostDir=[IO.Path]::GetFullPath('C:/Users/A/AppData/Local/Temp/WayfarerPackaging/20261031-182805-0c5b8b53')
$plan=Get-Content -LiteralPath (Join-Path $e 'plan.json') -Raw | ConvertFrom-Json
if($plan.host -ne $hostDir -or $plan.task -ne 'MAIN273'){throw 'Unexpected host'}
$review=Get-Content -LiteralPath (Join-Path $e 'review.json') -Raw | ConvertFrom-Json
if(-not $review.packaged -or -not $review.playable){throw 'Preserve incomplete candidate caches'}
foreach($p in @(Get-CimInstance Win32_Process)){
    if($p.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe','WayfarerCandidate-Win64-Shipping.exe')){
        if($p.CommandLine -and ($p.CommandLine.Contains($hostDir) -or $p.CommandLine.Contains('Wayfarer-Playable-273'))){throw 'Owned process still active'}
    }
}
$targets=@('Intermediate','DerivedDataCache','Plugins/WayfarerRuntime/Intermediate','Saved/Cooked','Saved/StagedBuilds')
$items=@();[long]$bytes=0
foreach($relative in $targets){
    $target=[IO.Path]::GetFullPath((Join-Path $hostDir $relative))
    if(-not $target.StartsWith($hostDir+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Escaping cache path'}
    if(-not (Test-Path -LiteralPath $target)){continue}
    $root=Get-Item -LiteralPath $target
    if($root.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Linked cache refused'}
    $all=@(Get-ChildItem -LiteralPath $target -Force -Recurse)
    if(@($all|Where-Object {$_.Attributes -band [IO.FileAttributes]::ReparsePoint}).Count){throw 'Linked cache descendant refused'}
    [long]$size=($all|Where-Object {-not $_.PSIsContainer}|Measure-Object -Property Length -Sum).Sum
    $items+=@{path=$target;bytes=$size;files=@($all|Where-Object {-not $_.PSIsContainer}).Count}
    $bytes+=$size
}
@{task='MAIN273';targets=$items;plannedBytes=$bytes;personalSaveAccessed=$false}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $e 'cleanup-plan.json') -Encoding utf8
foreach($item in $items){Remove-Item -LiteralPath $item.path -Recurse -Force}
@{task='MAIN273';targets=$items;removedBytes=$bytes;removedGiB=[Math]::Round($bytes/1GB,3);personalSaveAccessed=$false;candidatePreserved=$true;testSavesPreserved=$true}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $e 'cleanup.json') -Encoding utf8
Write-Output ('Released '+[Math]::Round($bytes/1GB,3)+' GiB; package and all saves retained')
