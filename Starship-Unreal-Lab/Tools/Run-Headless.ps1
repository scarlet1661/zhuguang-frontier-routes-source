#requires -Version 7.0
[CmdletBinding()]
param([Parameter(Mandatory)][ValidateSet('ExportUnity','ExportRuntimeOracle','ExportWorld','ExportWorldLayers','ExportFlightOracle','ExportDomainOracle','ExportCargo','ExportCargoOracle','ExportCabinOracle','ExportCabin','Convert','ConvertWorld','ConvertCargo','ConvertCabin','Probe','Import','Verify','VerifyUpdates','Queue','Finalize','VerifyShaderCache','BuildRuntime','PackageRuntime','InspectRuntimePackage','InstallRuntimeMap','InstallRuntimeClient','VerifyRuntime','VerifyFlight','VerifyDomain','VerifySave','VerifyCargo','VerifyGameplay','VerifyCabin','VerifyClient','DiagnoseStartup','InstallRuntimeFont','InstallRegularFont','InstallFreightFont','RecoverIndex','VerifyCurrentAssets','RepairStair','OptimizeRuntimeShadows','VerifyWorldShadows','VerifyPlayEntry','RepairRuntimeFloorMaterial','InstallRuntimeWorld','InstallRuntimeCargo','InstallRuntimeCabin','InstallFreightArt','InstallGameplayIcons','VerifyFreightBindings','RepairFreightBindings','RepairFreightCaps','InstallSurfacePorts','VerifySurfacePorts','VerifySurfacePortShaders','VerifyStellarCollision','VerifyHavenCandidate','VerifyHavenIntegration','VerifyMarkerPatch','VerifyQingheCollision','VerifyTransitPresentation','VerifyRoutePreview','VerifyQinghe180','VerifyQingheR5','VerifyQingheMaterial','VerifyQingheIntegration','VerifyConsole198','VerifyConsole201')][string]$Task,[int]$TimeoutSeconds=900)
$ErrorActionPreference='Stop'
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
$principal=[Security.Principal.WindowsPrincipal]::new($identity)
if($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Run background builds as a normal user; no Windows elevation is needed'}
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$evidence=Join-Path $lab 'Automation/Evidence'
New-Item -ItemType Directory -Path $evidence -Force | Out-Null
$stamp=Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$log=Join-Path $evidence ($Task+'-'+$stamp+'.log')
$psi=[Diagnostics.ProcessStartInfo]::new()
$psi.UseShellExecute=$false;$psi.CreateNoWindow=$true;$psi.WindowStyle='Hidden'
$psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true
# Never pass persistent evidence/source/backups as a tool-owned output directory.
# UAT clears uebp_LogFolder at startup; native UBT here uses a fresh temp host.
foreach($name in @('uebp_LogFolder','uebp_FinalLogFolder')){[void]$psi.Environment.Remove($name)}
if($Task -in @('Import','Convert','ExportUnity') -and ((Test-Path -LiteralPath (Join-Path $lab 'Content/Wayfarer/Maps/KestrelLab.umap')) -or (Test-Path -LiteralPath (Join-Path $lab 'Content/Wayfarer/Maps/WayfarerPlay.umap')))){throw 'Installed project exists; first-install/re-export tasks are disabled.'}
if($Task -in @('ExportUnity','ExportRuntimeOracle','ExportWorld','ExportWorldLayers','ExportFlightOracle','ExportDomainOracle','ExportCargo','ExportCargoOracle','ExportCabinOracle','ExportCabin')) {
    $psi.FileName='C:/Program Files/Unity/Hub/Editor/6000.6.6f1/Editor/Unity.exe'
    $work=Join-Path $lab 'Intermediate/UnityReadOnlyExport'
    if(-not (Test-Path (Join-Path $work 'Assets/Editor/UnityReadOnlyExport.cs'))){throw 'Prepare the isolated export first'}
    $psi.WorkingDirectory=$work
    $method=if($Task -eq 'ExportRuntimeOracle'){'UnityRuntimeOracle.Run'}elseif($Task -eq 'ExportWorld'){'UnityReadOnlyExport.RunWorld'}elseif($Task -eq 'ExportWorldLayers'){'UnityReadOnlyExport.WorldLayers'}elseif($Task -eq 'ExportFlightOracle'){'UnityFlightOracle.Run'}elseif($Task -eq 'ExportDomainOracle'){'UnityDomainOracle.Run'}elseif($Task -eq 'ExportCabinOracle'){'UnityCabinOracle.Run'}elseif($Task -eq 'ExportCabin'){'UnityReadOnlyExport.RunCabin'}elseif($Task -eq 'ExportCargoOracle'){'UnityCargoOracle.Run'}elseif($Task -eq 'ExportCargo'){'UnityReadOnlyExport.RunCargo'}else{'UnityReadOnlyExport.Run'}
    $argsList=@('-batchmode','-nographics','-quit','-projectPath',$work,'-executeMethod',$method,'-logFile',$log)
} elseif($Task -in @('Convert','ConvertWorld','ConvertCargo','ConvertCabin')) {
    $psi.FileName='C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
    $psi.WorkingDirectory=$lab
    $argsList=@('-B','-X','utf8',(Join-Path $lab 'Tools/blender_budget.py'),'--background','--factory-startup','--python-exit-code','1','--python',(Join-Path $lab 'Tools/convert_meshes.py'))
    if($Task -eq 'ConvertWorld'){$argsList+=@('--','--runtime-world')}elseif($Task -eq 'ConvertCabin'){$argsList+=@('--','--runtime-cabin')}elseif($Task -eq 'ConvertCargo'){$argsList+=@('--','--runtime-cargo')}
} elseif($Task -eq 'PackageRuntime') {
    $planPath=Join-Path $evidence 'runtime-package-plan.json'
    $plan=Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json
    $package=[IO.Path]::GetFullPath($plan.host)
    $allowed=[IO.Path]::GetFullPath((Join-Path ([IO.Path]::GetTempPath()) 'WayfarerPackaging'))+[IO.Path]::DirectorySeparatorChar
    if(-not $package.StartsWith($allowed) -or $package -match '[^\x00-\x7f]' -or (Test-Path -LiteralPath (Join-Path $package 'uat-started.json'))){throw 'Fresh isolated ASCII packaging host required'}
    if((Get-FileHash -LiteralPath (Join-Path $evidence 'client-integration-verification.json')).Hash -ne $plan.clientReportHash){throw 'Client evidence changed; prepare a fresh package host'}
    $current=Get-Content -LiteralPath (Join-Path $evidence 'runtime-candidate.json') -Raw | ConvertFrom-Json
    if($plan.isolatedCompiledOnly){
        $receipt=[IO.Path]::GetFullPath((Join-Path $lab $plan.buildStatus))
        $desktop259=$plan.task -eq 'MAIN259-desktop-package'
        $client266=$plan.task -eq 'MAIN266-client-package'
        $robot245=$plan.task -eq 'MAIN245-robot-package'
        $robot239=$plan.task -eq 'MAIN239-robot-package'
        $ui226=$plan.task -eq 'MAIN226-interface-package'
        $flight233=$plan.task -eq 'MAIN233-flight-package'
        $flight237=$plan.task -eq 'MAIN237-flight-visual-package'
        $repair232=$plan.task -eq 'MAIN232-repair-package'
        $scope=[IO.Path]::GetFullPath((Join-Path $evidence $(if($client266){'Presentation265-20261031'}elseif($desktop259){'FlightPilot256-20261030'}elseif($robot245){'RobotDuty243-20261030'}elseif($robot239){'RobotP1239-20261030'}elseif($flight237){'FlightVisuals237-20261030'}elseif($flight233){'Flight233-20261029'}elseif($repair232){'RepairUI231-20261029'}elseif($ui226){'Interface226-20261029'}else{'EngineerRuntime-20261028'})))+[IO.Path]::DirectorySeparatorChar
        if(-not $receipt.StartsWith($scope) -or [IO.Path]::GetFileName($receipt) -ne 'build-status.json'){throw 'Unexpected isolated build receipt'}
        $run=Get-Content -LiteralPath (Join-Path (Split-Path $receipt -Parent) 'status.json') -Raw | ConvertFrom-Json
        $built=Get-Content -LiteralPath $receipt -Raw | ConvertFrom-Json
        $robotInspect=$false
        if($robot239){
            $proofPath=Join-Path (Split-Path $receipt -Parent) 'gpu-inspection-scope.json'
            $proof=Get-Content -LiteralPath $proofPath -Raw|ConvertFrom-Json
            $robotInspect=$proof.visualInspectionMayProceed -and -not $proof.installationAllowed -and ((Get-FileHash -LiteralPath $proofPath).Hash -eq $plan.robotScopeSha256) -and ((Get-FileHash -LiteralPath (Join-Path (Split-Path $receipt -Parent) 'engineer-runtime-verification.json')).Hash -eq $proof.cpuReportSha256)
        }
        if($run.task -ne $(if($client266){'MAIN265'}elseif($desktop259){'MAIN256'}elseif($robot245){'MAIN243'}elseif($robot239){'MAIN239'}elseif($flight237){'MAIN237'}elseif($flight233){'MAIN233'}elseif($repair232){'MAIN231'}elseif($ui226){'MAIN226'}else{'MAIN213'}) -or (-not $run.passed -and -not $robotInspect) -or -not $run.productionUnchanged -or $run.pid -or $built.exitCode -ne 0){throw 'Isolated CPU acceptance missing'}
        if($client266){
            if(-not $plan.testOnly -or $plan.desktopEligible -or $plan.packageRevision -ne 'main266-r1' -or [IO.Path]::GetFileName($package) -ne '20261031-001700-ca683258'){throw 'Invalid fixed MAIN266 candidate'}
            & 'C:/Users/A/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -B (Join-Path $lab 'Tools/Client266.py') check
            if($LASTEXITCODE -ne 0){throw 'MAIN266 source/evidence/asset gate failed'}
        }
        if($desktop259){
            if($plan.testOnly -or -not $plan.desktopEligible){throw 'Invalid desktop candidate identity'}
            foreach($name in @('flight-pilot256-verification.json','flight-visual237-verification.json','client-integration-verification.json','interface231-verification.json')){if(-not (Get-Content -LiteralPath (Join-Path (Split-Path $receipt -Parent) $name) -Raw|ConvertFrom-Json).passed){throw 'Desktop CPU evidence missing'}}
            if((Get-FileHash -LiteralPath (Join-Path $package 'Config/DefaultGame.ini')).Hash -ne $plan.flightConfigSha256){throw 'Desktop flight config changed'}
            foreach($p in $plan.flightAssets.PSObject.Properties){if((Get-FileHash -LiteralPath (Join-Path $package $p.Name)).Hash -ne $p.Value){throw 'Installed flight asset changed'}}
        }
        if($robot239){
            $rr=Get-Content -LiteralPath (Join-Path (Split-Path $receipt -Parent) 'engineer-runtime-verification.json') -Raw|ConvertFrom-Json
            if(-not $robotInspect -or -not $plan.testOnly -or $plan.desktopEligible){throw 'Missing robot cabin acceptance'}
            if((Get-FileHash -LiteralPath (Join-Path $package 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRobot239.inl')).Hash -ne $plan.robotIncludeSha256){throw 'Robot inspection changed'}
        }
        if($robot245){
            $rr=Get-Content -LiteralPath (Join-Path (Split-Path $receipt -Parent) 'engineer-runtime-verification.json') -Raw|ConvertFrom-Json
            if(-not $rr.passed -or -not $rr.robot239.duty243.passed -or $rr.robot239.duty243.checks.Count -ne 32 -or -not $plan.testOnly -or $plan.desktopEligible){throw 'Missing full robot duty acceptance'}
            if((Get-FileHash -LiteralPath (Join-Path $package 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRobot245.inl')).Hash -ne $plan.robotIncludeSha256){throw 'Robot inspection changed'}
            foreach($p in $plan.robotCpuBufferAssets.PSObject.Properties){if((Get-FileHash -LiteralPath (Join-Path $package $p.Name)).Hash -ne $p.Value){throw 'CPU buffer assets changed'}}
        }
        if($flight237){
            foreach($name in @('flight-visual237-verification.json','flight-space235-verification.json','flight233-verification.json')){if(-not (Get-Content -LiteralPath (Join-Path (Split-Path $receipt -Parent) $name) -Raw | ConvertFrom-Json).passed){throw 'Missing flight visual CPU acceptance'}}
            if(-not $plan.testOnly -or $plan.desktopEligible){throw 'Unreviewed visuals cannot be published'}
            if((Get-FileHash -LiteralPath (Join-Path $package 'Config/DefaultGame.ini')).Hash -ne $plan.flightConfigSha256){throw 'Flight candidate config changed'}
        }
        if($ui226){foreach($name in @('interface225-verification.json','interface226-verification.json')){if(-not (Get-Content -LiteralPath (Join-Path (Split-Path $receipt -Parent) $name) -Raw | ConvertFrom-Json).passed){throw 'Missing interface CPU acceptance'}}}
        if($flight233){foreach($name in @('flight233-verification.json','interface231-verification.json','repair230-verification.json')){if(-not (Get-Content -LiteralPath (Join-Path (Split-Path $receipt -Parent) $name) -Raw | ConvertFrom-Json).passed){throw 'Missing flight CPU acceptance'}}}
        if($repair232){foreach($name in @('interface231-verification.json','repair230-verification.json')){if(-not (Get-Content -LiteralPath (Join-Path (Split-Path $receipt -Parent) $name) -Raw | ConvertFrom-Json).passed){throw 'Missing repair CPU acceptance'}}}
        foreach($src in Get-ChildItem -LiteralPath (Join-Path $lab 'Plugins/WayfarerRuntime/Source') -Recurse -File){
            $rel=[IO.Path]::GetRelativePath($lab,$src.FullName)
            if(($robot239 -or $robot245) -and $rel.Replace('\','/') -eq 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPackageAudit.cpp'){
                if((Get-FileHash -LiteralPath $src.FullName).Hash -ne $plan.robotAuditBaseSha256 -or (Get-FileHash -LiteralPath (Join-Path $package $rel)).Hash -ne $plan.robotAuditSha256){throw 'Robot fixed dispatch changed'}
                continue
            }
            if((Get-FileHash -LiteralPath $src.FullName).Hash -ne (Get-FileHash -LiteralPath (Join-Path $package $rel)).Hash){throw 'Source changed after isolated package preparation'}
        }
    }elseif($current.buildStatus -ne $plan.buildStatus){throw 'Compiled candidate changed'}
    $engine='C:/Program Files/Epic Games/UE_5.8/Engine'
    $psi.FileName=$engine+'/Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'
    $psi.WorkingDirectory=$package
    $psi.Environment['uebp_LogFolder']=Join-Path $package 'UATLogs'
    $psi.Environment['uebp_FinalLogFolder']=Join-Path $package 'FinalLogs'
    $psi.Environment['WAYFARER_COMMANDLET']='1'
    $psi.Environment['DOTNET_CLI_TELEMETRY_OPTOUT']='1'
    $configuration=if($plan.configuration){$plan.configuration}else{'Development'}
    if($configuration -notin @('Shipping','Development')){throw 'Unsupported reviewed packaging configuration'}
    $argsList=@(($engine+'/Binaries/DotNET/AutomationTool/AutomationTool.dll'),'-NoCompile','-UTF8Output','BuildCookRun',('-project='+$plan.project),'-noP4','-unattended','-build','-cook','-stage','-pak','-package','-archive',('-archivedirectory='+(Join-Path $package 'Package')),'-targetplatform=Win64',('-clientconfig='+$configuration),'-nullrhi','-NoXGE','-UbtArgs=-NoUBA -NoXGE -MaxParallelActions=8','-AdditionalCookerOptions=-nullrhi -unattended -nosplash -nosound -NoAudio -SkipZenStore -notraceserver','-map=/Game/Wayfarer/Maps/WayfarerPlay')
} elseif($Task -eq 'VerifyQingheR5') {
    $psi.FileName='C:/Users/A/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_QINGHE_MATERIAL_FIXED']='MAIN184'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $psi.Environment['PYTHONDONTWRITEBYTECODE']='1'
    $psi.Environment['OPENBLAS_NUM_THREADS']='1'
    $argsList=@((Join-Path $lab 'Tools/Verify-QingheR5.py'))
} elseif($Task -eq 'VerifyQingheMaterial') {
    $psi.FileName='C:/Users/A/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_QINGHE_MATERIAL_FIXED']='MAIN181'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $psi.Environment['OPENBLAS_NUM_THREADS']='1'
    $argsList=@((Join-Path $lab 'Tools/Verify-QingheMaterial181.py'))
} elseif($Task -eq 'VerifyQingheIntegration') {
    $psi.FileName='C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_QINGHE_INTEGRATION_FIXED']='MAIN180'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $argsList=@((Join-Path $lab 'Tools/Verify-QingheIntegration.py'))
} elseif($Task -eq 'VerifyQinghe180') {
    $psi.FileName='C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_QINGHE180_FIXED']='MAIN180'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $argsList=@((Join-Path $lab 'Tools/Verify-Qinghe180.py'))
} elseif($Task -eq 'VerifyConsole201') {
    $psi.FileName='C:/Users/A/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_CONSOLE198_FIXED']='MAIN198'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $psi.Environment['PYTHONDONTWRITEBYTECODE']='1'
    $argsList=@((Join-Path $lab 'Tools/Verify-ConsoleR3.py'))
} elseif($Task -eq 'VerifyConsole198') {
    $psi.FileName='C:/Users/A/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_CONSOLE198_FIXED']='MAIN198'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $argsList=@((Join-Path $lab 'Tools/Verify-ConsoleR1.py'))
} elseif($Task -eq 'VerifyTransitPresentation') {
    $psi.FileName='C:/Users/A/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_TRANSIT_PRESENTATION_FIXED']='MAIN183'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $argsList=@((Join-Path $lab 'Tools/Verify-TransitPresentation.py'))
} elseif($Task -eq 'VerifyRoutePreview') {
    $psi.FileName='C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_ROUTE_PREVIEW_FIXED']='MAIN179'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $argsList=@((Join-Path $lab 'Tools/Verify-RoutePreview.py'))
} elseif($Task -eq 'VerifyQingheCollision') {
    $psi.FileName='C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_QINGHE_FIXED']='MAIN177'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $argsList=@((Join-Path $lab 'Tools/Verify-QingheCollision.py'))
} elseif($Task -eq 'VerifyMarkerPatch') {
    $psi.FileName='C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_MARKER_FIXED']='MAIN177'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $argsList=@((Join-Path $lab 'Tools/Verify-MarkerPatch.py'))
} elseif($Task -eq 'VerifyHavenIntegration') {
    $psi.FileName='C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_HAVEN_INTEGRATION_FIXED']='MAIN176'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $argsList=@((Join-Path $lab 'Tools/Verify-HavenIntegration.py'))
} elseif($Task -eq 'VerifyHavenCandidate') {
    $psi.FileName='C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_HAVEN_FIXED']='MAIN175'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $argsList=@((Join-Path $lab 'Tools/Verify-HavenCandidate.py'))
} elseif($Task -eq 'VerifyStellarCollision') {
    # Native cook and socket import in a new ASCII fixture, never the live map.
    $psi.FileName='C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_COLLISION_FIXED']='MAIN174'
    $psi.Environment['PYTHONIOENCODING']='utf-8'
    $argsList=@((Join-Path $lab 'Tools/Verify-StellarCollision.py'))
} elseif($Task -eq 'BuildRuntime') {
    $engine='C:/Program Files/Epic Games/UE_5.8/Engine'
    $psi.FileName=$engine+'/Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'
    $psi.WorkingDirectory=$lab
    # Compile a source snapshot in a fresh host; never write the loaded project DLL.
    # MSVC response-file decoding cannot reliably compile through this Chinese
    # workspace path. Use a unique ASCII temporary host, never move the project.
    $buildRoot=[IO.Path]::GetFullPath((Join-Path ([IO.Path]::GetTempPath()) 'WayfarerRuntimeBuild'))
    $package=[IO.Path]::GetFullPath((Join-Path $buildRoot ($stamp+'-'+[guid]::NewGuid().ToString('N').Substring(0,8))))
    if(-not $package.StartsWith($buildRoot+[IO.Path]::DirectorySeparatorChar) -or $package -match '[^\x00-\x7f]' -or (Test-Path -LiteralPath $package)){throw 'Unsafe/non-fresh or non-ASCII build output'}
    $hostPlugin=Join-Path $package 'Plugins/WayfarerRuntime'
    New-Item -ItemType Directory -Path $hostPlugin -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $lab 'Plugins/WayfarerRuntime/Source') -Destination $hostPlugin -Recurse
    Copy-Item -LiteralPath (Join-Path $lab 'Plugins/WayfarerRuntime/WayfarerRuntime.uplugin') -Destination $hostPlugin
    $hostProject=Join-Path $package 'HostProject.uproject'
    '{"FileVersion":3,"Plugins":[{"Name":"WayfarerRuntime","Enabled":true}]}' | Set-Content -LiteralPath $hostProject -Encoding utf8NoBOM
    $psi.Environment['DOTNET_CLI_TELEMETRY_OPTOUT']='1'
    $psi.Environment['DOTNET_SKIP_FIRST_TIME_EXPERIENCE']='1'
    $argsList=@(($engine+'/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development',('-Project='+$hostProject),('-Plugin='+(Join-Path $hostPlugin 'WayfarerRuntime.uplugin')),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=8',('-log='+$log))
} else {
    $psi.FileName='C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
    $psi.WorkingDirectory=$lab
    $psi.Environment['WAYFARER_COMMANDLET']='1'
    if($Task -eq 'InspectRuntimePackage') {
        # Container listing needs no shared cache/service and must work with a restricted token.
        $inspectCache=Join-Path $lab 'Automation/Cache/IoStoreInspection'
        [System.IO.Directory]::CreateDirectory($inspectCache) | Out-Null
        $psi.Environment['UE-LocalDataCachePath']=$inspectCache
        $plan=Get-Content -LiteralPath (Join-Path $evidence 'runtime-package-plan.json') -Raw | ConvertFrom-Json
        $receipts=Get-ChildItem -LiteralPath $evidence -Filter 'PackageRuntime-*-status.json' | ForEach-Object { Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json } | Where-Object { $_.package -eq $plan.host -and $_.state -eq 'completed' -and $_.exitCode -eq 0 }
        if(-not $receipts){throw 'Successful matching package receipt required'}
        $utoc=Join-Path $plan.host 'Package/Windows/WayfarerCandidate/Content/Paks/WayfarerCandidate-Windows.utoc'
        if(-not (Test-Path -LiteralPath $utoc)){throw 'Packaged container missing'}
        $csv=Join-Path $evidence ('runtime-package-content-'+$stamp+'.csv')
        $argsList=@((Join-Path $lab '逐光：边境航线.uproject'),'-run=IoStore',('-List='+$utoc),('-CSV='+$csv),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-stdout','-FullStdOutLogOutput','-ddc=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache',('-abslog='+$log))
    } elseif($Task -in @('VerifyShaderCache','VerifySurfacePortShaders')) {
        # Native DDC commandlet compiles target-platform material data without a
        # graphics device or saving source packages. Never enable commandlet rendering.
        $map=Join-Path $lab 'Content/Wayfarer/Maps/WayfarerPlay'
        if(-not (Test-Path -LiteralPath ($map+'.umap'))){throw 'Playable map missing'}
        $argsList=@((Join-Path $lab '逐光：边境航线.uproject'),'-run=DerivedDataCache','-fill','-ProjectOnly','-TargetPlatform=WindowsEditor','-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-stdout','-FullStdOutLogOutput',('-abslog='+$log))
        if($Task -eq 'VerifyShaderCache'){$argsList+=('-Map='+$map)}
        # Surface assets load at runtime and are absent from map dependencies.
        # The dedicated fixed task fills project packages, then verifies exact coverage.
    } elseif($Task -in @('VerifyRuntime','VerifyFlight','VerifyDomain','VerifySave','VerifyCargo','VerifyGameplay','VerifyCabin','VerifyClient','DiagnoseStartup','InstallRuntimeFont','InstallRegularFont','InstallFreightFont')) {
        $argsList=@((Join-Path $lab '逐光：边境航线.uproject'),('-run='+$(if($Task -eq 'DiagnoseStartup'){'WayfarerStartupAudit'}elseif($Task -eq 'VerifyFlight'){'WayfarerFlightAudit'}elseif($Task -eq 'VerifyDomain'){'WayfarerDomainAudit'}elseif($Task -in @('InstallRuntimeFont','InstallRegularFont','InstallFreightFont')){'WayfarerFontInstall'}elseif($Task -eq 'VerifyCabin'){'WayfarerCabinAudit'}elseif($Task -eq 'VerifyClient'){'WayfarerClientAudit'}elseif($Task -eq 'VerifyGameplay'){'WayfarerGameplayAudit'}elseif($Task -eq 'VerifyCargo'){'WayfarerCargoAudit'}elseif($Task -eq 'VerifySave'){'WayfarerSaveAudit'}else{'WayfarerRuntimeAudit'})),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-stdout','-FullStdOutLogOutput',('-abslog='+$log))
    } else {
    $scripts=@{Probe='probe_unreal.py';Import='import_ship.py';Verify='verify_ship.py';VerifyUpdates='verify_update_bridge.py';Queue='process_queue.py';Finalize='finalize_lab.py';InstallRuntimeMap='install_runtime_map.py';InstallRuntimeClient='install_runtime_client.py';RecoverIndex='recover_install_index.py';VerifyCurrentAssets='verify_current_assets.py';RepairStair='repair_runtime_stair.py';OptimizeRuntimeShadows='repair_runtime_floor_shadows.py';VerifyWorldShadows='verify_runtime_shadows.py';VerifyPlayEntry='verify_play_entry.py';RepairRuntimeFloorMaterial='repair_runtime_floor_material.py';InstallRuntimeWorld='install_runtime_world.py';InstallRuntimeCargo='install_runtime_cargo.py';InstallRuntimeCabin='install_runtime_cabin.py';InstallFreightArt='install_freight_art.py';InstallGameplayIcons='install_gameplay_icons.py';VerifyFreightBindings='verify_freight_bindings.py';RepairFreightBindings='repair_freight_bindings.py';RepairFreightCaps='repair_freight_caps.py';InstallSurfacePorts='install_surface_ports.py';VerifySurfacePorts='verify_surface_ports.py'}
    $script=Join-Path $lab ('Content/Python/'+$scripts[$Task])
    if(-not (Test-Path -LiteralPath $script)){throw 'Missing fixed commandlet script'}
    $argsList=@((Join-Path $lab '逐光：边境航线.uproject'),'-run=pythonscript',('-script='+$script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-stdout','-FullStdOutLogOutput',('-abslog='+$log))
    }
}
if($psi.FileName.EndsWith('UnrealEditor-Cmd.exe')){$argsList+=@('-notraceserver','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities')}
if($Task -eq 'InstallRegularFont'){$argsList+='-Regular'}
if($Task -eq 'InstallFreightFont'){$argsList+='-FreightArt'}
if($Task -in @('InstallRuntimeMap','InstallRuntimeClient','VerifyRuntime','VerifyFlight','VerifyDomain','VerifySave','VerifyCargo','VerifyGameplay','VerifyCabin','VerifyClient','DiagnoseStartup','InstallRuntimeFont','InstallRegularFont','InstallFreightFont','RepairStair','OptimizeRuntimeShadows','VerifyWorldShadows','VerifyPlayEntry','RepairRuntimeFloorMaterial','InstallRuntimeWorld')){ $projectConfig=Get-Content -LiteralPath (Join-Path $lab '逐光：边境航线.uproject') -Raw | ConvertFrom-Json; if(-not ($projectConfig.Plugins | Where-Object { $_.Name -eq 'WayfarerRuntime' -and $_.Enabled })){$argsList+=@('-EnablePlugins=WayfarerRuntime')} }
if ($Task -in @('PackageRuntime','BuildRuntime','VerifyShaderCache')) {
    $kind=if ($Task -eq 'BuildRuntime'){'build'}else{'cook'}
    $argsList=@('-B',(Join-Path $lab 'Tools/Workflow/resource_budget.py'),'run',$kind,$psi.FileName)+$argsList
    $psi.FileName=Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
}
foreach($arg in $argsList){$psi.ArgumentList.Add($arg)}
$statusPath=Join-Path $evidence ($Task+'-'+$stamp+'-status.json')
$lockPath=Join-Path $lab 'Automation/headless.lock'
$lease=[IO.File]::Open($lockPath,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
$process=$null
try {
    if($Task -notin @('BuildRuntime','VerifyQingheR5','VerifyQingheMaterial','VerifyQingheIntegration','VerifyQinghe180','VerifyTransitPresentation','VerifyRoutePreview','VerifyHavenIntegration','VerifyMarkerPatch','VerifyQingheCollision','ExportUnity','ExportRuntimeOracle','ExportWorld','ExportWorldLayers','ExportFlightOracle','ExportDomainOracle','ExportCargo','ExportCargoOracle','ExportCabinOracle','ExportCabin','Convert','ConvertWorld','ConvertCargo','ConvertCabin')) {
        # Inspect only the project match; never log Epic authentication arguments.
        try {
            $busy=Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe' OR Name='UnrealEditor-Cmd.exe'" -ErrorAction Stop | Where-Object {
                $_.CommandLine -and ($_.CommandLine.Replace('\','/').Contains($lab.Replace('\','/')) -or $_.CommandLine.Contains('逐光：边境航线.uproject'))
            }
        } catch {
            # Limited Windows accounts may forbid WMI. Do not elevate: refuse
            # whenever ANY editor/commandlet exists, a stricter safe fallback.
            $busy=@(Get-Process -ErrorAction Stop | Where-Object {$_.ProcessName -in @('UnrealEditor','UnrealEditor-Cmd')})
        }
        if($busy){throw 'This Unreal project already has an editor/commandlet process. Use the existing editor queue or wait for the owned task.'}
    }
    $live=Join-Path $lab 'Automation/editor-status.json'
    if($Task -notin @('BuildRuntime','VerifyQingheR5','VerifyQingheMaterial','VerifyQingheIntegration','VerifyQinghe180','VerifyTransitPresentation','VerifyRoutePreview','VerifyHavenIntegration','VerifyMarkerPatch','VerifyQingheCollision','ExportUnity','ExportRuntimeOracle','ExportWorld','ExportWorldLayers','ExportFlightOracle','ExportDomainOracle','ExportCargo','ExportCargoOracle','ExportCabinOracle','ExportCabin') -and (Test-Path $live)){
        $state=Get-Content $live -Raw | ConvertFrom-Json
        # A stale bridge PID may have been reused by an unrelated application.
        # Keep the actual editor guard above; never treat PID existence alone as identity.
        $bridgeProcess=$null
        if($state.mode -eq 'editor' -and $state.pid){$bridgeProcess=Get-Process -Id $state.pid -ErrorAction SilentlyContinue}
        if($state.mode -eq 'editor' -and $bridgeProcess -and $bridgeProcess.ProcessName -in @('UnrealEditor','UnrealEditor-Cmd')){throw 'This Unreal project is open; use the existing editor file queue instead.'}
    }
    if($Task -in @('VerifyRuntime','VerifyFlight','VerifyDomain','VerifySave','VerifyCargo','VerifyGameplay','VerifyCabin','VerifyClient')){
        $reportName=if($Task -eq 'VerifyFlight'){'flight-core'}elseif($Task -eq 'VerifyDomain'){'domain-core'}elseif($Task -in @('InstallRuntimeFont','InstallRegularFont','InstallFreightFont')){'WayfarerFontInstall'}elseif($Task -eq 'VerifyCabin'){'cabin-presentation'}elseif($Task -eq 'VerifyClient'){'client-integration'}elseif($Task -eq 'VerifyGameplay'){'gameplay-flow'}elseif($Task -eq 'VerifyCargo'){'cargo-core'}elseif($Task -eq 'VerifySave'){'save-core'}else{'runtime-phase1'};$prior=Join-Path $evidence ($reportName+'-verification.json')
        if(Test-Path -LiteralPath $prior){Copy-Item -LiteralPath $prior -Destination (Join-Path $evidence ($reportName+'-before-'+$stamp+'.json'))}
    }
    if($Task -eq 'PackageRuntime'){@{started=$stamp;plan=$planPath;logsDisposable=$true}|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $package 'uat-started.json') -Encoding utf8NoBOM}
    $process=[Diagnostics.Process]::Start($psi)
    @{task=$Task;pid=$process.Id;state='running';log=$log;noWindow=$true;nullGraphics=$true}|ConvertTo-Json|Set-Content $statusPath -Encoding utf8NoBOM
    Write-Output "Started $Task PID $($process.Id); log $log"
    $stdout=$process.StandardOutput.ReadToEndAsync();$stderr=$process.StandardError.ReadToEndAsync()
    if(-not $process.WaitForExit($TimeoutSeconds*1000)){throw 'Owned headless task timeout'}
    [IO.File]::WriteAllText($log+'.stdout',$stdout.GetAwaiter().GetResult())
    [IO.File]::WriteAllText($log+'.stderr',$stderr.GetAwaiter().GetResult())
    if($Task -eq 'PackageRuntime' -and (Test-Path -LiteralPath (Join-Path $package 'UATLogs/Log.txt'))){Copy-Item -LiteralPath (Join-Path $package 'UATLogs/Log.txt') -Destination $log}
    @{task=$Task;pid=$process.Id;state='completed';exitCode=$process.ExitCode;log=$log;package=$package;packageRevision=$(if($Task -eq 'PackageRuntime'){$plan.packageRevision}else{$null});noWindow=$true;nullGraphics=$true}|ConvertTo-Json|Set-Content $statusPath -Encoding utf8NoBOM
    if($process.ExitCode -ne 0){throw "Headless $Task failed ($($process.ExitCode)); see $log"}
    Write-Output "Completed $Task (exit 0). Check task evidence before accepting assets."
} finally {
    if($process){if(-not $process.HasExited){$process.Kill($true);$process.WaitForExit()};$process.Dispose()}
    $lease.Dispose()
}
