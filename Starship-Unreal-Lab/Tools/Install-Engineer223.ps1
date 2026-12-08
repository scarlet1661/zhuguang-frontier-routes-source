#requires -Version 7.0
[CmdletBinding()]param()
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$out=Join-Path $lab 'Automation/Evidence/EngineerInstall223-20261029'
$run=Join-Path $out '20261029-124736-05b6b491'
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
if(([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Ordinary user only'}
$state=Get-Content -LiteralPath (Join-Path $run 'status.json') -Raw|ConvertFrom-Json
if(!$state.passed -or !$state.productionUnchanged -or $state.pid -or $state.task -ne 'MAIN223'){throw 'Fixed MAIN223 CPU result required'}
$visual=Get-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/EngineerLOD222-20261029/review.json') -Raw|ConvertFrom-Json
if($visual.task -ne 'MAIN222' -or !$visual.gpu.passed -or !$visual.cpu.passed -or $visual.gpu.screenshots -ne 99 -or $visual.manifestSha256 -ne '8623baf2cf7caa3acdebdff06da8b842069bb7452468524ada6901b07a3c5364'){throw 'Accepted MAIN222 receipt missing'}
$target=Join-Path $lab 'Content/Engineer216'
if(Test-Path -LiteralPath $target){throw 'Never overwrite existing character assets'}
$assets=(Get-Content -LiteralPath (Join-Path $run 'isolated-art-inputs.json') -Raw|ConvertFrom-Json).assets
if(@($assets.PSObject.Properties).Count -ne 12){throw 'Expected exactly twelve accepted assets'}
$sourceRoot=[IO.Path]::GetFullPath($state.host)
if($sourceRoot -ne [IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerRuntimeBuild/20261029-124736-05b6b491'))){throw 'Wrong source host'}
$stage=Join-Path $lab 'Automation/Staging/main223-engineer'
if(Test-Path -LiteralPath $stage){throw 'Staging already exists; inspect rather than overwrite'}
foreach($row in $assets.PSObject.Properties){
    if(!$row.Name.StartsWith('Content/Engineer216/') -or !$row.Name.EndsWith('.uasset') -or $row.Name.Contains('..')){throw 'Asset outside fixed install set'}
    $source=Join-Path $sourceRoot $row.Name
    if((Get-FileHash -LiteralPath $source).Hash -ne $row.Value){throw ('Native asset changed: '+$row.Name)}
}
$lease=[IO.File]::Open((Join-Path $lab 'Automation/headless.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
try{
    if(@(Get-Process | Where-Object {$_.ProcessName -in @('UnrealEditor','UnrealEditor-Cmd')}).Count){throw 'Editor running; preserve project'}
    foreach($row in $assets.PSObject.Properties){
        $relative=$row.Name.Substring('Content/Engineer216/'.Length)
        $destination=Join-Path $stage $relative
        New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($destination)) -Force|Out-Null
        Copy-Item -LiteralPath (Join-Path $sourceRoot $row.Name) -Destination $destination
        if((Get-FileHash -LiteralPath $destination).Hash -ne $row.Value){throw 'Staged asset mismatch'}
    }
    Move-Item -LiteralPath $stage -Destination $target
}finally{$lease.Dispose()}
$old=Join-Path $lab 'Automation/Evidence/runtime-candidate.json'
Copy-Item -LiteralPath $old -Destination (Join-Path $out 'runtime-candidate-before-install.json')
& (Join-Path $PSScriptRoot 'Install-RuntimeCandidate.ps1') -BuildStatus 'Automation/Evidence/EngineerInstall223-20261029/20261029-124736-05b6b491/build-status.json'
$candidate=Get-Content -LiteralPath $old -Raw|ConvertFrom-Json
@{task='MAIN223';installed=$true;desktopChanged=$false;assetCount=12;assets=$assets;runtime=$candidate;personalSaveAccessed=$false;rollback='Restore backed-up runtime binaries; remove only these twelve new matching assets with editor closed. No campaign write.'}|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $out 'installed.json') -Encoding utf8NoBOM
Write-Output 'MAIN223: twelve accepted character assets and CPU-verified normal binding installed. Desktop awaits actual client acceptance.'
