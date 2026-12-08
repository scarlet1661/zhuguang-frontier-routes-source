$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$out=Join-Path $lab 'Automation/Evidence/Flight275-20261031'
$hostDir=[IO.Path]::GetFullPath('C:/Users/A/AppData/Local/Temp/WayfarerPackaging/20261031-182805-0c5b8b53')
$plan=Get-Content -Raw -LiteralPath (Join-Path $out 'playable/plan.json')|ConvertFrom-Json
$installed=Get-Content -Raw -LiteralPath (Join-Path $out 'playable/installed.json')|ConvertFrom-Json
if($plan.host -ne $hostDir -or $plan.task -ne 'MAIN275' -or -not $installed.installed){throw 'Unfinished or unexpected build'}
foreach($p in @(Get-CimInstance Win32_Process)){
    if($p.CommandLine -and $p.CommandLine.IndexOf($hostDir,[StringComparison]::OrdinalIgnoreCase)-ge 0){throw 'Host still active'}
    if($p.ExecutablePath -and ($p.ExecutablePath.Contains('Flight275-test-') -or $p.ExecutablePath.Contains('Wayfarer-Playable-275'))){throw 'Test still active'}
}
function CheckTree([string]$path,[string]$root){
    $full=[IO.Path]::GetFullPath($path);$bound=[IO.Path]::GetFullPath($root)
    if(-not $full.StartsWith($bound+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Outside expected root'}
    $ancestor=$full
    while($ancestor -ne $bound){
        if((Get-Item -LiteralPath $ancestor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Linked ancestor'}
        $ancestor=[IO.Path]::GetDirectoryName($ancestor)
    }
    if((Get-Item -LiteralPath $bound -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Linked root'}
    $all=@(Get-ChildItem -LiteralPath $full -Recurse -Force)
    if(@($all|Where-Object {$_.Attributes -band [IO.FileAttributes]::ReparsePoint}).Count){throw 'Linked descendant'}
    return $all
}
function Hash([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash}
$archives=@()
foreach($rel in @('shipping/revision-1/shipping-1080.json','shipping/shipping-1080.json','shipping/shipping-720.json','playable/flight1080.json')){
    $state=Get-Content -Raw -LiteralPath (Join-Path $out $rel)|ConvertFrom-Json
    if(-not $state.passed -or $state.pid){throw 'Test not completed'}
    $source=[IO.Path]::GetFullPath($state.fixture)
    if($source -notmatch '\\(Flight275-test-[^\\]+|Wayfarer-Playable-275)\\Windows\\WayfarerCandidate\\Automation\\Verification\\save_package_[a-f0-9]{32}$'){throw 'Not an owned synthetic profile'}
    $files=@(CheckTree $source (Join-Path $lab 'Builds')|Where-Object {-not $_.PSIsContainer})
    $target=[IO.Path]::GetFullPath((Join-Path $out ('TestProfiles/'+[IO.Path]::GetFileName($source))))
    if(-not $target.StartsWith($out+'\TestProfiles\') -or (Test-Path -LiteralPath $target)){throw 'Archive path conflict'}
    New-Item -ItemType Directory -Path $target -Force|Out-Null
    $entries=@()
    foreach($file in $files){
        $relative=[IO.Path]::GetRelativePath($source,$file.FullName)
        $picture=$file.DirectoryName -eq $source -and $file.Extension -eq '.png'
        $dest=if($picture){Join-Path $state.output $file.Name}else{Join-Path $target $relative}
        if(-not $picture){New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force|Out-Null;Copy-Item -LiteralPath $file.FullName -Destination $dest}
        $hash=Hash $file.FullName
        if(-not (Test-Path -LiteralPath $dest) -or (Hash $dest) -ne $hash){throw 'Archive mismatch'}
        $entries+=@{source=$file.FullName;archived=$dest;sha256=$hash;bytes=$file.Length}
    }
    @{original=$source;files=$entries;synthetic=$true}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $target 'archive.json') -Encoding utf8
    foreach($entry in $entries){if((Hash $entry.source) -ne $entry.sha256 -or (Hash $entry.archived) -ne $entry.sha256){throw 'Archive changed'}}
    Remove-Item -LiteralPath $source -Recurse -Force
    $archives+=@{source=$source;target=$target;files=$entries.Count}
}
$items=@();[long]$bytes=0
foreach($rel in @('Intermediate','DerivedDataCache','Plugins/WayfarerRuntime/Intermediate','Saved/Cooked','Saved/StagedBuilds')){
    $target=[IO.Path]::GetFullPath((Join-Path $hostDir $rel))
    if(-not(Test-Path -LiteralPath $target)){continue}
    $files=@(CheckTree $target $hostDir|Where-Object {-not $_.PSIsContainer})
    [long]$size=($files|Measure-Object -Property Length -Sum).Sum
    $items+=@{path=$target;bytes=$size;files=$files.Count};$bytes+=$size
}
@{task='MAIN275';targets=$items;bytes=$bytes}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $out 'shipping-cleanup-plan.json') -Encoding utf8
foreach($item in $items){Remove-Item -LiteralPath $item.path -Recurse -Force}
@{task='MAIN275';removedBytes=$bytes;removedGiB=[Math]::Round($bytes/1GB,3);targets=$items;syntheticArchives=$archives;personalSaveAccessed=$false;programsAndRollbackPreserved=$true}|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $out 'shipping-cleanup.json') -Encoding utf8
Write-Output ('Released '+[Math]::Round($bytes/1GB,3)+' GiB; synthetic profiles archived; personal saves untouched')
