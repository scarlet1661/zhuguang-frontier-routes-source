#requires -Version 7.0
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$scope=Join-Path $lab 'Automation/Evidence/Workbench300-release-r2'
$now=Get-Content -LiteralPath (Join-Path $scope 'normal/installed.json') -Raw | ConvertFrom-Json
if(!$now.installed -or $now.version -ne 300){throw 'MAIN300 program acceptance and installation required'}
$rel='WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
$exe=[IO.Path]::GetFullPath((Join-Path $now.target $rel))
$hash=(Get-FileHash -LiteralPath $exe).Hash.ToLowerInvariant()
if($hash -ne $now.hashes.$rel){throw 'Installed binary changed'}
$previous=Get-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/Desktop259-20261031/desktop-installation.json') -Raw | ConvertFrom-Json
$allowed=@((Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) '逐光：边境航线.lnk'),(Join-Path $lab '启动逐光 Unreal 候选版.lnk'))
$shell=New-Object -ComObject WScript.Shell
$plans=@()
foreach($link in $previous.links){
    $file=[IO.Path]::GetFullPath($link.path)
    if($file -notin $allowed -or (Get-FileHash -LiteralPath $file).Hash -ne $link.sha256){throw "Existing link changed: $file"}
    $backup=Join-Path $scope ("previous-"+$plans.Count+".lnk")
    $staging=Join-Path $scope ("publish-"+$plans.Count+".lnk")
    Copy-Item -LiteralPath $file -Destination $backup -Force
    Copy-Item -LiteralPath $file -Destination $staging -Force
    $shortcut=$shell.CreateShortcut($staging)
    if($shortcut.TargetPath -ne $previous.executable -or $shortcut.Arguments -ne $link.arguments){throw 'Unexpected previous target or UserDir'}
    $shortcut.TargetPath=$exe;$shortcut.WorkingDirectory=$now.target
    $args298=$link.arguments+' -WayfarerDesktopProfile'
    $shortcut.Arguments=$args298;$shortcut.IconLocation=$exe+',0';$shortcut.Description='逐光：边境航线 · 三工作台';$shortcut.Save()
    $verify=$shell.CreateShortcut($staging);$bytes=[IO.File]::ReadAllBytes($staging)
    if($verify.TargetPath -ne $exe -or $verify.Arguments -ne $args298 -or ([BitConverter]::ToUInt32($bytes,20) -band 0x2000)){throw 'Staged shortcut verification failed'}
    $plans+=@{path=$file;staging=$staging;backup=$backup;oldHash=$link.sha256;sha256=(Get-FileHash -LiteralPath $staging).Hash.ToLowerInvariant();arguments=$args298}
}
$done=@()
try{
    foreach($p in $plans){
        if((Get-FileHash -LiteralPath $p.path).Hash -ne $p.oldHash){throw 'Shortcut edited during publish'}
        [IO.File]::Move($p.staging,$p.path,$true);$done+=$p
        if((Get-FileHash -LiteralPath $p.path).Hash -ne $p.sha256){throw 'Shortcut readback mismatch'}
    }
}catch{foreach($p in $done){if((Get-FileHash -LiteralPath $p.path).Hash -eq $p.sha256){Copy-Item -LiteralPath $p.backup -Destination $p.path -Force}};throw}
@{task='MAIN300';version=300;desktopChanged=$true;executable=$exe;executableSha256=$hash;links=$plans;personalSaveAccessed=$false}|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $scope 'desktop-installation.json') -Encoding utf8NoBOM
