#requires -Version 7.0
param([Parameter(Mandatory)][string]$Installed,[Parameter(Mandatory)][string]$Previous)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$evidence=Join-Path $lab 'Automation/Evidence'
function Read-Evidence([string]$file){
    $p=(Get-Item -LiteralPath (Join-Path $lab $file)).FullName
    if(!$p.StartsWith(([IO.Path]::GetFullPath($evidence)+'\'),[StringComparison]::OrdinalIgnoreCase)){throw 'Outside project evidence'}
    Get-Content -LiteralPath $p -Encoding utf8 -Raw|ConvertFrom-Json -AsHashtable
}
$new=Read-Evidence $Installed
$old=Read-Evidence $Previous
$relative='WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
$exe=[IO.Path]::GetFullPath((Join-Path $new.target $relative))
if(!$new.installed -or $new.version -le $old.version -or $exe -ne $old.executable){throw 'Expected an in-place update of the verified desktop program'}
$sha=(Get-FileHash -LiteralPath $exe).Hash.ToLowerInvariant()
if($sha -ne $new.hashes[$relative] -or (Get-FileHash -LiteralPath (Join-Path $new.rollback $relative)).Hash -ne $old.executableSha256){throw 'Installed or previous executable mismatch'}
$shell=New-Object -ComObject WScript.Shell
$expected=@((Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) '逐光：边境航线.lnk'),(Join-Path $lab '启动逐光 Unreal 候选版.lnk'))
if(Compare-Object $expected @($old.links.path)){throw 'Unexpected shortcut list'}
$links=@(foreach($row in $old.links){
    $link=$shell.CreateShortcut($row.path)
    $hash=(Get-FileHash -LiteralPath $row.path).Hash.ToLowerInvariant()
    if($link.TargetPath -ne $exe -or $hash -ne $row.sha256 -or $link.Arguments -cne $row.arguments -or $link.Arguments -notmatch ' -WayfarerDesktopProfile(?: |$)' -or $link.Arguments -notmatch '-UserDir='){throw "Desktop profile mismatch: $($row.path)"}
    @{path=$row.path;sha256=$hash;arguments=$link.Arguments}
})
$out=Join-Path (Split-Path (Split-Path (Join-Path $lab $Installed))) 'desktop-installation.json'
@{task=$new.task;version=$new.version;desktopChanged=$true;shortcutRewritten=$false;executable=$exe;executableSha256=$sha;links=$links;personalSaveAccessed=$false}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $out -Encoding utf8NoBOM
Write-Output "$($new.task) desktop target and original profile verified."
