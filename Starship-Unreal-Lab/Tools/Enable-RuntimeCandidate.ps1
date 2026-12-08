#requires -Version 7.0
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$evidence=Join-Path $lab 'Automation/Evidence'
$client=Get-Content -LiteralPath (Join-Path $evidence 'client-integration-verification.json') -Raw | ConvertFrom-Json
$cabin=Get-Content -LiteralPath (Join-Path $evidence 'cabin-presentation-verification.json') -Raw | ConvertFrom-Json
$candidate=Get-Content -LiteralPath (Join-Path $evidence 'runtime-candidate.json') -Raw | ConvertFrom-Json
$installed=Get-Content -LiteralPath (Join-Path $evidence 'runtime-client-installation.json') -Raw | ConvertFrom-Json
if(-not $client.passed -or -not $client.clientActorFromMap -or -not $cabin.passed){throw 'Installed client and cabin acceptance required'}
$build=Get-Content -LiteralPath (Join-Path $lab $candidate.buildStatus) -Raw | ConvertFrom-Json
if($build.exitCode -ne 0 -or $build.state -ne 'completed'){throw 'Successful build required'}
$plugin=Join-Path $lab 'Plugins/WayfarerRuntime'
foreach($file in Get-ChildItem -LiteralPath (Join-Path $plugin 'Source') -Recurse -File){
    $copy=Join-Path $build.package ('Plugins/WayfarerRuntime/'+[IO.Path]::GetRelativePath($plugin,$file.FullName))
    if((Get-FileHash -LiteralPath $file.FullName).Hash -ne (Get-FileHash -LiteralPath $copy).Hash){throw 'Source changed after accepted build'}
}
if((Get-FileHash -LiteralPath (Join-Path $plugin 'Binaries/Win64/UnrealEditor-WayfarerRuntime.dll')).Hash -ne $candidate.dllHash){throw 'Binary mismatch'}
if((Get-FileHash -LiteralPath (Join-Path $lab 'Content/Wayfarer/Maps/WayfarerPlay.umap')).Hash -ne $installed.mapHash){throw 'Installed map changed; review before enabling'}
$lease=[IO.File]::Open((Join-Path $lab 'Automation/headless.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
try{
    $busy=Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe' OR Name='UnrealEditor-Cmd.exe'" | Where-Object {$_.CommandLine -and ($_.CommandLine.Replace('\','/').Contains($lab.Replace('\','/')) -or $_.CommandLine.Contains('逐光：边境航线.uproject'))}
    if($busy){throw 'Preserve open editor state; enable only while editor is closed'}
    $projectFile=Join-Path $lab '逐光：边境航线.uproject'
    $project=Get-Content -LiteralPath $projectFile -Raw | ConvertFrom-Json
    if($project.Plugins | Where-Object Name -eq 'WayfarerRuntime'){throw 'Runtime already configured; review existing state instead of overwrite'}
    $engineFile=Join-Path $lab 'Config/DefaultEngine.ini'
    $engine=Get-Content -LiteralPath $engineFile -Raw
    if($engine -notmatch '(?m)^GameDefaultMap=/Game/Wayfarer/Maps/KestrelLab\r?$'){throw 'Unexpected default map; review before enabling'}
    $gameFile=Join-Path $lab 'Config/DefaultGame.ini'
    $game=Get-Content -LiteralPath $gameFile -Raw
    $backup=Join-Path $lab ('Automation/Backups/main131-enable-'+(Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
    New-Item -ItemType Directory -Path $backup | Out-Null
    foreach($relative in @('逐光：边境航线.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini')){Copy-Item -LiteralPath (Join-Path $lab $relative) -Destination (Join-Path $backup ([IO.Path]::GetFileName($relative)))}
    $project.Plugins+=@{Name='WayfarerRuntime';Enabled=$true}
    $project.Category='Games'
    $project.Description='Wayfarer native gameplay candidate; comparison map and Unity progress remain separate.'
    $project | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $projectFile -Encoding utf8NoBOM
    $engine=[regex]::Replace($engine,'(?m)^GameDefaultMap=/Game/Wayfarer/Maps/KestrelLab\r?$','GameDefaultMap=/Game/Wayfarer/Maps/WayfarerPlay')
    [IO.File]::WriteAllText($engineFile,$engine,[Text.UTF8Encoding]::new($false))
    $game=[regex]::Replace($game,'(?m)^ProjectName=.*\r?$','ProjectName=逐光：边境航线')
    $game=[regex]::Replace($game,'(?m)^Description=.*\r?$','Description=Native gameplay candidate with independent Unreal progress; Unity retained.')
    [IO.File]::WriteAllText($gameFile,$game,[Text.UTF8Encoding]::new($false))
    @{task='MAIN-131';enabled=$true;buildStatus=$candidate.buildStatus;backup=$backup;editorStartupMap='KestrelLab';gameDefaultMap='WayfarerPlay';gpuVerified=$false;realPlayVerified=$false;desktopChanged=$false} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'runtime-enablement.json') -Encoding utf8NoBOM
    Write-Output 'Native candidate enabled. Comparison remains editor startup; desktop Unity unchanged.'
}finally{$lease.Dispose()}
