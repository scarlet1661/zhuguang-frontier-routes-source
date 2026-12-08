$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$evidence=Join-Path $lab 'Automation/Evidence/Review378'
$previous=Get-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/Session372/desktop-installation.json') -Raw | ConvertFrom-Json
$installed=Get-Content -LiteralPath (Join-Path $evidence 'normal/installed.json') -Raw | ConvertFrom-Json
if(!$installed.installed -or $installed.version -ne 378){throw 'MAIN378 program not installed'}
$shell=New-Object -ComObject WScript.Shell
$links=@()
foreach($old in $previous.links){
    $link=$shell.CreateShortcut($old.path)
    $hash=(Get-FileHash -LiteralPath $old.path -Algorithm SHA256).Hash.ToLowerInvariant()
    if($hash -ne $old.sha256 -or $link.TargetPath -ne $old.target -or $link.Arguments -ne $old.arguments -or $link.WorkingDirectory -ne $old.workingDirectory){throw 'Existing shortcut or save routing changed'}
    $links+=@{path=$old.path;target=$link.TargetPath;arguments=$link.Arguments;workingDirectory=$link.WorkingDirectory;sha256=$hash}
}
$exe=$previous.executable
$sha=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
$expected=$installed.hashes.'WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
if($sha -ne $expected){throw 'Desktop target does not match installed client'}
@{version=378;programUpdated=$true;shortcutChanged=$false;personalSaveAccessed=$false;executable=$exe;executableSha256=$sha;links=$links} |
    ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $evidence 'desktop-installation.json') -Encoding utf8
Get-Content -LiteralPath (Join-Path $evidence 'desktop-installation.json') -Raw
