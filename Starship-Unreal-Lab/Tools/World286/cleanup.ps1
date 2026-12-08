param([switch]$Berth)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$e=Join-Path $lab 'Automation/Evidence'
$out=Join-Path $e 'Flight286-20261101'
function Read-Receipt($p){Get-Content -Raw -LiteralPath $p | ConvertFrom-Json}
function SafePath([string]$inputPath,[string]$boundary){
    $p=[IO.Path]::GetFullPath($inputPath)
    $base=[IO.Path]::GetFullPath($boundary)
    if (!$p.StartsWith($base+'\',[StringComparison]::OrdinalIgnoreCase) -or $p -match '[\\/]PlayerData([\\/]|$)'){throw "Unexpected scope: $p"}
    for($d=Get-Item -LiteralPath $p -Force; $d; ){
        if ($d.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Linked path"}
        $d=if($d.PSIsContainer){$d.Parent}else{$d.Directory}
    }
    return $p
}
$first=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/Wayfarer-Playable-286/Windows'))
$preview=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/Wayfarer-Playable-286-r2/Windows'))
$qa=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/World279-test-20261031-182805-0c5b8b53-r2/Windows'))
$hostBase=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerPackaging/20261031-182805-0c5b8b53'))
$stage=Join-Path $hostBase 'Saved/StagedBuilds/Windows'
if($Berth){
    $version=288
    $out=Join-Path $e 'Dock288-20261101'
    $preview=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/Wayfarer-Playable-288/Windows'))
    $normal=Join-Path $out 'normal'
    $retire=@()
    $receipts=@((Join-Path $normal 'flight1080.json'),(Join-Path $normal 'flight720.json'))
    $cleanupFile='shipping-cleanup.json'
}else{
    $version=286
    $normal=Join-Path $out 'normal-r2'
    $superseded=Read-Receipt (Join-Path $out 'normal/static.json')
    if($superseded.root -ne $first -or $superseded.testOnly){throw 'Retired preview mismatch'}
    $retire=$superseded.hashes.psobject.Properties
    $receipts=@((Join-Path $e 'World279-20261101/shipping-1080.json'),(Join-Path $e 'World279-20261101/shipping-720.json'),(Join-Path $out 'normal/flight1080.json'),(Join-Path $normal 'flight1080.json'),(Join-Path $normal 'flight720.json'))
    $cleanupFile='cleanup.json'
}
$static=Read-Receipt (Join-Path $normal 'static.json')
$installed=Read-Receipt (Join-Path $normal 'installed.json')
if(!$installed.installed -or $installed.version -ne $version -or $static.testOnly -or $static.version -ne $version -or $static.root -ne $preview){throw 'Preview identities not verified'}
foreach($p in @(Get-CimInstance Win32_Process | Where-Object Name -in 'WayfarerCandidate-Win64-Shipping.exe','UnrealEditor-Cmd.exe','dotnet.exe')){
    foreach($path in $qa,$first,$preview,$hostBase){if($p.CommandLine -and $p.CommandLine.Contains($path)){throw 'Host or test active'}}
}
$archives=@();$duplicates=@();[long]$bytes=0
foreach($receipt in $receipts){
    $r=Read-Receipt $receipt
    $root=if($Berth -and $r.task -eq 'MAIN288'){$preview}elseif($r.task -eq 'MAIN279'){$qa}elseif($r.task -eq 'MAIN286' -and $receipt -eq (Join-Path $out 'normal/flight1080.json')){$first}elseif($r.task -eq 'MAIN286'){$preview}else{throw 'Unexpected test'}
    if(!$r.passed -or $r.pid){throw 'Test unfinished'}
    $uid=Split-Path -Leaf $r.fixture
    $fixture=SafePath $r.fixture $root
    if($uid -notmatch '^save_package_[a-f0-9]{32}$' -or $fixture -ne [IO.Path]::GetFullPath((Join-Path $root "WayfarerCandidate/Automation/Verification/$uid"))){throw 'Not an owned fixture'}
    $dest=[IO.Path]::GetFullPath((Join-Path $out "TestProfiles/$uid"))
    if([IO.Path]::GetDirectoryName($dest) -ne (Join-Path $out 'TestProfiles') -or (Test-Path -LiteralPath $dest)){throw 'Archive conflict'}
    $files=@(Get-ChildItem -LiteralPath $fixture -Recurse -Force)
    if($files|Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }){throw 'Linked descendant'}
    $pics=foreach($item in $files){
        if(!$item.PSIsContainer -and $item.DirectoryName -eq $fixture -and $item.Extension -eq '.png'){
            $retained=SafePath (Join-Path $r.output $item.Name) (Join-Path $e 'ShippingAcceptance')
            if((Get-FileHash -LiteralPath $item.FullName).Hash -ne (Get-FileHash -LiteralPath $retained).Hash){throw 'Image mismatch'}
            $item.Name
        }
    }
    $null=New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force
    $null=SafePath ([IO.Path]::GetDirectoryName($dest)) $out
    Move-Item -LiteralPath $fixture -Destination $dest
    foreach($name in $pics){$duplicates+=Get-Item -LiteralPath (SafePath (Join-Path $dest $name) $dest)}
    $archives+=@{receipt=$receipt;profile=$dest;images=$pics.Count}
}
foreach($prop in $static.hashes.psobject.Properties){
    $p=Join-Path $stage $prop.Name
    # The launcher and quick-start note were produced directly in the archive.
    if(!(Test-Path -LiteralPath $p)){continue}
    $copy=SafePath $p $stage
    $retained=SafePath (Join-Path $preview $prop.Name) $preview
    if((Get-FileHash -LiteralPath $copy).Hash -ne $prop.Value -or (Get-FileHash -LiteralPath $retained).Hash -ne $prop.Value){throw 'Staging digest changed'}
    $duplicates+=Get-Item -LiteralPath $copy
}
foreach($prop in $retire){
    if($prop.Name -match '(^|[\\/])(\.\.|PlayerData|Saved|Automation|UserDir)([\\/]|$)' -or [IO.Path]::IsPathRooted($prop.Name)){throw 'Unexpected retired program file'}
    $p=SafePath (Join-Path $first $prop.Name) $first
    if((Get-FileHash -LiteralPath $p).Hash -ne $prop.Value){throw 'Retired private build changed'}
    $duplicates+=Get-Item -LiteralPath $p
}
if(($duplicates.FullName|Sort-Object -Unique).Count -ne $duplicates.Count){throw 'Duplicate candidate path'}
foreach($file in $duplicates){$bytes+=$file.Length;Remove-Item -LiteralPath $file.FullName -Force}
@{removedBytes=$bytes;files=$duplicates.Count;testProfiles=$archives}|ConvertTo-Json -Depth 4|Set-Content -LiteralPath (Join-Path $out $cleanupFile) -Encoding utf8
Write-Output ("Recovered {0:N1} MiB; retained images and {1} independent test profiles." -f ($bytes/1MB),$archives.Count)
