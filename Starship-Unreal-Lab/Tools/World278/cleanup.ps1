# Remove only the intermediate staged program, after every file matches the archive.
# Keep the compiler cache for the normal build after graphical acceptance.
param([ValidateSet('MAIN278','MAIN279')][string]$Task='MAIN278')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$number=$Task.Substring(4)
$out=Join-Path $lab ("Automation/Evidence/World"+$number+"-20261101")
$plan=Get-Content -Raw -LiteralPath (Join-Path $out 'plan.json') | ConvertFrom-Json
$receipt=Get-Content -Raw -LiteralPath (Join-Path $out 'container-review.json') | ConvertFrom-Json
$stat=Get-Content -Raw -LiteralPath (Join-Path $out 'static.json') | ConvertFrom-Json
$buildRoot=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerPackaging/20261031-182805-0c5b8b53'))
$suffix=if($Task -eq 'MAIN279'){'-r2'}else{''}
$candidate=[IO.Path]::GetFullPath((Join-Path $lab ("Builds/World"+$number+"-test-20261031-182805-0c5b8b53"+$suffix+"/Windows")))
if($plan.task -ne $Task -or $plan.host -ne $buildRoot -or $stat.root -ne $candidate -or !$plan.testOnly -or !$receipt.verified -or !$stat.passed){throw 'Unverified archive'}
$marker=Join-Path $buildRoot ("world"+$number+"-shipping-marker.json")
if((Get-FileHash -LiteralPath $marker).Hash -ne (Get-FileHash -LiteralPath (Join-Path $out 'plan.json')).Hash){throw 'Host identity changed'}
foreach($p in @(Get-CimInstance Win32_Process)){
    if($p.CommandLine -and $p.CommandLine.IndexOf($buildRoot,[StringComparison]::OrdinalIgnoreCase) -ge 0){throw 'Host is in use'}
}
$target=[IO.Path]::GetFullPath((Join-Path $buildRoot 'Saved/StagedBuilds/Windows'))
if(!$target.StartsWith($buildRoot+'\Saved\StagedBuilds\',[StringComparison]::OrdinalIgnoreCase)){throw 'Staging path out of bounds'}
if(!(Test-Path -LiteralPath $target -PathType Container)){throw 'No matching staging directory'}
function NoLink([string]$p,[string]$bound){
    if($p -ne $bound -and !$p.StartsWith($bound+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Outside expected root'}
    while($true){
        if((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Linked path: $p"}
        if($p -eq $bound){break};$p=[IO.Path]::GetDirectoryName($p)
    }
}
NoLink $target $buildRoot
NoLink $candidate $lab
$items=@(Get-ChildItem -LiteralPath $target -Recurse -Force)
if(@($items|Where-Object {$_.Attributes -band [IO.FileAttributes]::ReparsePoint}).Count){throw 'Linked staging entry'}
$files=@($items|Where-Object {!$_.PSIsContainer});if(!$files.Count){throw 'Empty stage'}
$kept=@();$matches=@()
foreach($f in $files){
    $rel=[IO.Path]::GetRelativePath($target,$f.FullName).Replace('\','/')
    if($rel -match '(^|/)(PlayerData|Saved|save_package_[^/]*)(/|$)'){throw 'Unexpected data in program stage'}
    $digest=$stat.hashes.PSObject.Properties[$rel]
    if($null -eq $digest){$kept+=$rel;continue}
    $other=[IO.Path]::GetFullPath((Join-Path $candidate $rel))
    NoLink $other $candidate
    if((Get-FileHash -LiteralPath $other).Hash -ne $digest.Value -or (Get-FileHash -LiteralPath $f.FullName).Hash -ne $digest.Value){throw "Copy mismatch: $rel"}
    $matches+=$f
}
if(!$matches.Count){throw 'No verified duplicates'}
[long]$freed=($matches|Measure-Object Length -Sum).Sum
# Individual exact matches only. Unarchived staging receipts stay in place.
foreach($f in $matches){Remove-Item -LiteralPath $f.FullName -Force}
@{task=$Task;root=$target;removedBytes=$freed;matchedProgramFiles=$matches.Count;preservedUnmatched=$kept;compilerCachePreserved=$true} |
    ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $out 'cleanup.json') -Encoding utf8
Write-Output ("Verified staging duplicates removed: {0:N1} MiB ({1} files)" -f ($freed/1MB),$matches.Count)
