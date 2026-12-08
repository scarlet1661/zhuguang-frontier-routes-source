#requires -Version 7.0
[CmdletBinding()]
param([Parameter(Mandatory)][string]$BuildStatus)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$statusPath=[IO.Path]::GetFullPath((Join-Path $lab $BuildStatus))
if(-not $statusPath.StartsWith((Join-Path $lab 'Automation/Evidence/'))){throw 'Build receipt must belong to this project'}
$status=Get-Content -LiteralPath $statusPath -Raw | ConvertFrom-Json
if($status.task -ne 'BuildRuntime' -or $status.state -ne 'completed' -or $status.exitCode -ne 0){throw 'Successful native build required'}
$hostRoot=[IO.Path]::GetFullPath($status.package)
$tempRoot=[IO.Path]::GetFullPath((Join-Path ([IO.Path]::GetTempPath()) 'WayfarerRuntimeBuild'))
if(-not $hostRoot.StartsWith($tempRoot+[IO.Path]::DirectorySeparatorChar)){throw 'Unexpected build host path'}
$hostPlugin=Join-Path $hostRoot 'Plugins/WayfarerRuntime'
$plugin=Join-Path $lab 'Plugins/WayfarerRuntime'
foreach($file in Get-ChildItem -LiteralPath (Join-Path $plugin 'Source') -Recurse -File){
    $relative=[IO.Path]::GetRelativePath($plugin,$file.FullName)
    $compiled=Join-Path $hostPlugin $relative
    if(-not (Test-Path -LiteralPath $compiled) -or (Get-FileHash -LiteralPath $file.FullName).Hash -ne (Get-FileHash -LiteralPath $compiled).Hash){throw ('Source changed after build: '+$relative)}
}
$bin=Join-Path $hostPlugin 'Binaries/Win64'
$modules=Get-Content -LiteralPath (Join-Path $bin 'UnrealEditor.modules') -Raw | ConvertFrom-Json
$engine=Get-Content -LiteralPath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.modules' -Raw | ConvertFrom-Json
if($modules.BuildId -ne $engine.BuildId -or $modules.Modules.WayfarerRuntime -ne 'UnrealEditor-WayfarerRuntime.dll'){throw 'Engine binary version mismatch'}
$lease=[IO.File]::Open((Join-Path $lab 'Automation/headless.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
try{
    try {
        $busy=Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe' OR Name='UnrealEditor-Cmd.exe'" -ErrorAction Stop | Where-Object {$_.CommandLine -and ($_.CommandLine.Replace('\','/').Contains($lab.Replace('\','/')) -or $_.CommandLine.Contains('逐光：边境航线.uproject'))}
    } catch {
        # Same conservative WMI fallback as Run-Headless: no elevation, refuse
        # installation whenever any editor exists if its project is unknown.
        $busy=@(Get-Process -ErrorAction Stop | Where-Object {$_.ProcessName -in @('UnrealEditor','UnrealEditor-Cmd')})
    }
    if($busy){throw 'Project editor is running: preserve loaded binaries'}
    $target=Join-Path $plugin 'Binaries/Win64'
    $stamp=Get-Date -Format 'yyyyMMdd-HHmmss-fff'
    if(Test-Path -LiteralPath $target){$backup=Join-Path $lab ('Automation/Backups/main131-runtime-'+$stamp);New-Item -ItemType Directory -Path $backup | Out-Null;Copy-Item -LiteralPath $target -Destination $backup -Recurse}
    New-Item -ItemType Directory -Path $target -Force | Out-Null
    foreach($file in Get-ChildItem -LiteralPath $bin -File){Copy-Item -LiteralPath $file.FullName -Destination (Join-Path $target $file.Name) -Force}
    $config=Get-Content -LiteralPath (Join-Path $lab '逐光：边境航线.uproject') -Raw | ConvertFrom-Json
    $enabled=[bool]($config.Plugins | Where-Object { $_.Name -eq 'WayfarerRuntime' -and $_.Enabled })
    @{task='MAIN-131';buildStatus=$BuildStatus;buildId=$modules.BuildId;dllHash=(Get-FileHash -LiteralPath (Join-Path $target 'UnrealEditor-WayfarerRuntime.dll')).Hash;backup=$backup;projectEnabled=$enabled;runtimeVerified=$false} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/runtime-candidate.json') -Encoding utf8NoBOM
    Write-Output ('Compiled candidate installed; projectEnabled='+$enabled+'. Use fixed commandlets to verify.')
}finally{$lease.Dispose()}
