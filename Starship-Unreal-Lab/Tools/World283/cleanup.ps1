$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$e=Join-Path $lab 'Automation/Evidence/MiningGame283-20261101'
function Read-JsonFile([string]$p){Get-Content -Raw -LiteralPath $p | ConvertFrom-Json}
function Verified-Path([string]$root,[string]$rel,[string]$digest){
    $base=[IO.Path]::GetFullPath($root)
    $file=[IO.Path]::GetFullPath((Join-Path $base $rel))
    if(!$file.StartsWith($base+'\',[StringComparison]::OrdinalIgnoreCase) -or $rel -match '(^|[\\/])(PlayerData|\.\.|Saved)([\\/]|$)'){throw "Out of scope: $rel"}
    $item=Get-Item -LiteralPath $file
    if($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "Unexpected file: $file"}
    for($i=$item.Directory; $i; $i=$i.Parent){
        if($i.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Linked parent: $file"}
    }
    if((Get-FileHash -LiteralPath $file).Hash -ne $digest){throw "Changed file: $file"}
    return Get-Item -LiteralPath $file
}
$old=Read-JsonFile (Join-Path $e 'build-133909/static.json')
$current=Read-JsonFile (Join-Path $e 'build-134416/static.json')
$initial=Read-JsonFile (Join-Path $lab 'Automation/Evidence/ShippingAcceptance/20261101-134049-mine283-1080-9301055d/status.json')
$oldRoot=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/Mine283-test-133909/Windows'))
$newRoot=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/Mine283-test-134416/Windows'))
if(!$initial.passed -or $initial.pid -or $initial.archive -ne $oldRoot -or !$old.testOnly -or !$current.testOnly -or !$current.passed -or $old.root -ne $oldRoot -or $current.root -ne $newRoot){throw 'Unexpected build identity'}
$hostRoot=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerPackaging/20261031-182805-0c5b8b53'))
$stage=Join-Path $hostRoot 'Saved/StagedBuilds/Windows'
$processes=Get-CimInstance Win32_Process | Where-Object { $_.Name -in @('WayfarerCandidate-Win64-Shipping.exe','UnrealEditor-Cmd.exe','dotnet.exe') }
foreach($p in $processes){foreach($root in @($oldRoot,$newRoot,$hostRoot)){if($p.CommandLine -and $p.CommandLine.Contains($root)){throw 'A test is running'}}}
$files=@()
foreach($kv in $old.hashes.psobject.Properties){$files+=Verified-Path $oldRoot $kv.Name $kv.Value}
foreach($kv in $current.hashes.psobject.Properties){
    $null=Verified-Path $newRoot $kv.Name $kv.Value
    if(Test-Path -LiteralPath (Join-Path $stage $kv.Name)){$files+=Verified-Path $stage $kv.Name $kv.Value}
}
foreach($s in @($initial,(Read-JsonFile (Join-Path $e 'shipping-1080.json')),(Read-JsonFile (Join-Path $e 'shipping-720.json')))){
    if(!$s.passed -or $s.pid){throw 'Unverified capture'}
    $fixture=[IO.Path]::GetFullPath($s.fixture)
    $uid=Split-Path -Leaf $fixture
    if($uid -notmatch '^save_package_[0-9a-f]{32}$' -or $fixture -ne [IO.Path]::GetFullPath((Join-Path $s.archive ('WayfarerCandidate/Automation/Verification/'+$uid)))){throw 'Unexpected fixture'}
    $out=[IO.Path]::GetFullPath($s.out)
    if((Split-Path -Parent $out) -ne [IO.Path]::GetFullPath((Join-Path $lab 'Automation/Evidence/ShippingAcceptance'))){throw 'Unexpected evidence'}
    $report=Read-JsonFile (Join-Path $out 'phase-37.json')
    foreach($shot in $report.presentationMetrics.images){
        if($shot.file -notmatch '^mine283-\d\d(-\d\d)?\.png$'){throw 'Unexpected image'}
        $retained=Join-Path $out $shot.file
        $files+=Verified-Path $fixture $shot.file (Get-FileHash -LiteralPath $retained).Hash
    }
}
[long]$bytes=($files|Measure-Object Length -Sum).Sum
if(($files.FullName|Sort-Object -Unique).Count -ne $files.Count){throw 'Duplicate file in removal list'}
foreach($f in $files){Remove-Item -LiteralPath $f.FullName -Force}
@{task='MAIN283';files=$files.Count;bytes=$bytes;QAArchiveRetained=$newRoot;testProfilesAndEvidenceRetained=$true} | ConvertTo-Json | Set-Content -Encoding utf8 -LiteralPath (Join-Path $e 'cleanup.json')
Write-Output ("Recovered {0:N1} MiB ({1} files)." -f ($bytes/1MB),$files.Count)
