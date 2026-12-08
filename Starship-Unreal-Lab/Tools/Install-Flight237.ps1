#requires -Version 7.0
[CmdletBinding()]param()
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$out=Join-Path $lab 'Automation/Evidence/FlightVisuals237-20261030'
function Read-Json($p){Get-Content -LiteralPath $p -Raw|ConvertFrom-Json}
function Hash($p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
$principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Ordinary token required'}
$review=Read-Json (Join-Path $out 'visual-review.json')
if(!$review.passed -or $review.task -ne 'MAIN237' -or @($review.runs).Count -ne 2){throw 'Both actual client resolutions must be reviewed'}
foreach($r in $review.runs){
    $p=[IO.Path]::GetFullPath($r.path)
    if(!$p.StartsWith((Join-Path $lab 'Automation/Evidence/ShippingAcceptance')+'\')){throw 'Unexpected client evidence'}
    $s=Read-Json (Join-Path $p 'status.json')
    if(!$s.passed -or $s.pid -or $s.scope -ne 'fixed-shipping-flight-visual-28-29' -or $s.executableSha256 -ne $review.executableSha256){throw 'Wrong actual client candidate'}
}
$cpu=[IO.Path]::GetFullPath((Join-Path $out $review.cpuRun))
if(!$cpu.StartsWith($out+'\runtime-')){throw 'Unexpected CPU receipt'}
$state=Read-Json (Join-Path $cpu 'status.json')
if(!$state.passed -or !$state.productionUnchanged -or $state.pid -or $state.task -ne 'MAIN237'){throw 'Completed protected CPU result required'}
$plan=Read-Json (Join-Path $lab 'Automation/Evidence/runtime-package-plan.json')
$pkg=Read-Json (Join-Path $lab 'Automation/Evidence/player-package-verification.json')
if(!$pkg.passed -or (Hash $pkg.executable) -ne $review.executableSha256 -or $plan.task -ne 'MAIN237-flight-visual-package'){throw 'Reviewed Shipping source required'}
$sourceRoot=[IO.Path]::GetFullPath($state.host)
if(!$sourceRoot.StartsWith([IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerRuntimeBuild'))+'\')){throw 'Wrong compile host'}
foreach($file in Get-ChildItem -LiteralPath (Join-Path $lab 'Plugins/WayfarerRuntime/Source') -Recurse -File){
    $rel=[IO.Path]::GetRelativePath($lab,$file.FullName)
    if((Hash $file.FullName) -ne (Hash (Join-Path $sourceRoot $rel)) -or (Hash $file.FullName) -ne (Hash (Join-Path $plan.host $rel))){throw 'Source differs from CPU/Shipping acceptance'}
}
$modules=Read-Json (Join-Path $sourceRoot 'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor.modules')
$engine=Read-Json 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.modules'
if($modules.BuildId -ne $engine.BuildId){throw 'Engine build mismatch'}
$assets=$plan.flightAssets
if(@($assets.PSObject.Properties).Count -ne 30){throw 'Exactly thirty reviewed native assets required'}
foreach($row in $assets.PSObject.Properties){
    if($row.Name -notmatch '^Content/Flight237/(Materials|Meshes|Textures)/[A-Za-z0-9_]+\.uasset$'){throw 'Outside new asset set'}
    if((Hash (Join-Path $plan.host $row.Name)) -ne $row.Value){throw 'Cooked source asset changed'}
}
$target=Join-Path $lab 'Content/Flight237'
$stage=Join-Path $lab 'Automation/Staging/main237-flight'
$backup=Join-Path $out 'before-install'
if((Test-Path -LiteralPath $target) -or (Test-Path -LiteralPath $stage) -or (Test-Path -LiteralPath $backup)){throw 'Never overwrite existing assets or rollback'}
$cfg=Join-Path $lab 'Config/DefaultGame.ini'
$before=Read-Json (Join-Path $cpu 'production-before.json')
if((Hash $cfg) -ne $before.'Config/DefaultGame.ini'){throw 'Project config changed since CPU review'}
$text=Get-Content -LiteralPath $cfg -Raw
if($text.Contains('[WayfarerFlightVisuals]') -or !$text.Contains('[WayfarerLighting]')){throw 'Unexpected configuration'}
$newText=$text.Replace('[WayfarerLighting]',"+DirectoriesToAlwaysCook=(Path=`"/Game/Flight237`")`n[WayfarerLighting]")+"`n[WayfarerFlightVisuals]`nEnabled=True`nQuality=2`n"
$lease=[IO.File]::Open((Join-Path $lab 'Automation/headless.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
try{
    if(@(Get-Process|Where-Object {$_.ProcessName -in @('UnrealEditor','UnrealEditor-Cmd')}).Count){throw 'Editor running; preserve project'}
    # New asset directory is staged completely and moved within this workspace.
    if(!([IO.Path]::GetFullPath($stage)).StartsWith($lab+'\Automation\Staging\') -or !([IO.Path]::GetFullPath($target)).StartsWith($lab+'\Content\')){throw 'Invalid resolved move target'}
    foreach($path in @($lab,(Join-Path $lab 'Content'),(Join-Path $lab 'Automation'))){if((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Link refused'}}
    New-Item -ItemType Directory -Path $backup|Out-Null
    Copy-Item -LiteralPath $cfg -Destination (Join-Path $backup 'DefaultGame.ini')
    Copy-Item -LiteralPath (Join-Path $lab 'Plugins/WayfarerRuntime/Binaries/Win64') -Destination $backup -Recurse
    Copy-Item -LiteralPath (Join-Path $lab 'Automation/Evidence/runtime-candidate.json') -Destination $backup
    foreach($row in $assets.PSObject.Properties){
        $dest=Join-Path $stage $row.Name.Substring('Content/Flight237/'.Length)
        New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($dest)) -Force|Out-Null
        Copy-Item -LiteralPath (Join-Path $plan.host $row.Name) -Destination $dest
        if((Hash $dest) -ne $row.Value){throw 'Staged hash mismatch'}
    }
    Move-Item -LiteralPath $stage -Destination $target
    foreach($file in Get-ChildItem -LiteralPath (Join-Path $sourceRoot 'Plugins/WayfarerRuntime/Binaries/Win64') -File){
        $dest=Join-Path $lab ('Plugins/WayfarerRuntime/Binaries/Win64/'+$file.Name)
        Copy-Item -LiteralPath $file.FullName -Destination $dest -Force
        if((Hash $dest) -ne (Hash $file.FullName)){throw 'Installed module mismatch; restore matching backup only'}
    }
    [IO.File]::WriteAllText($cfg,$newText,[Text.UTF8Encoding]::new($false))
    foreach($row in $assets.PSObject.Properties){if((Hash (Join-Path $lab $row.Name)) -ne $row.Value){throw 'Installed asset mismatch'}}
    $receipt=@{task='MAIN237';installed=$true;assetCount=30;assets=$assets;dllHash=(Hash (Join-Path $lab 'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'));configHash=(Hash $cfg);backup=$backup;buildStatus='Automation/Evidence/FlightVisuals237-20261030/'+$review.cpuRun+'/build-status.json';buildId=$modules.BuildId;projectEnabled=$true;runtimeVerified=$true;gpuEvidence=$review.runs;desktopChanged=$false;personalSaveAccessed=$false;rollback='Editor closed: compare current hashes with this receipt, restore backed-up Config and Binaries; remove only matching newly introduced Flight237 assets. Never restore campaign data.'}
    $receipt|ConvertTo-Json -Depth 12|Set-Content -LiteralPath (Join-Path $out 'installed.json') -Encoding utf8NoBOM
    $receipt|ConvertTo-Json -Depth 12|Set-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/runtime-candidate.json') -Encoding utf8NoBOM
}finally{$lease.Dispose()}
Write-Output 'MAIN237 thirty reviewed assets and matching module installed; desktop and saves unchanged.'
