#requires -Version 7.0
[CmdletBinding()]
param([ValidateSet('Current','Candidate')][string]$Profile='Current',[ValidateSet('haven','relay','meadow')][string]$Station='haven',[switch]$HangarOnly,[int]$TimeoutSeconds=600)
$ErrorActionPreference='Stop'
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
if(([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'No Windows elevation permitted for previews'}
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$plan=Get-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/lighting-preview-host.json') -Raw | ConvertFrom-Json
$qa=[IO.Path]::GetFullPath($plan.host)
$allowed=[IO.Path]::GetFullPath((Join-Path ([IO.Path]::GetTempPath()) 'WayfarerStartupQA'))+[IO.Path]::DirectorySeparatorChar
if(-not $qa.StartsWith($allowed) -or $qa -eq $lab){throw 'Preview must use the isolated QA host'}
try { $busy=Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe' OR Name='UnrealEditor-Cmd.exe'" | Where-Object {$_.CommandLine -and $_.CommandLine.Replace('\','/').Contains($qa.Replace('\','/'))} } catch { $busy=@(Get-Process -ErrorAction Stop | Where-Object {$_.ProcessName -in @('UnrealEditor','UnrealEditor-Cmd')}) }
if($busy){throw 'QA editor/commandlet is running; do not touch its files'}
$config=if($Profile -eq 'Current'){Join-Path $lab 'Config/DefaultGame.ini'}else{Join-Path $lab 'Automation/LightingPreview/Candidate.ini'}
if(-not (Test-Path -LiteralPath $config)){throw 'Prepared profile is missing'}
$lease=[IO.File]::Open((Join-Path $qa 'Automation/headless.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
$process=$null
try {
    foreach($item in $plan.files){if((Get-FileHash -LiteralPath (Join-Path $qa $item.path)).Hash -ne $item.sha256){throw ('QA file changed: '+$item.path)}}
    Copy-Item -LiteralPath $config -Destination (Join-Path $qa 'Config/DefaultGame.ini') -Force
    $stamp=Get-Date -Format 'yyyyMMdd-HHmmss-fff'
    $dir=Join-Path $lab ('Automation/Evidence/LightingPreview/'+$stamp+'-'+$Profile)
    New-Item -ItemType Directory -Path $dir | Out-Null
    Copy-Item -LiteralPath $config -Destination (Join-Path $dir 'lighting.ini')
    $psi=[Diagnostics.ProcessStartInfo]::new()
    $psi.FileName='C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
    $psi.WorkingDirectory=$qa;$psi.UseShellExecute=$false;$psi.CreateNoWindow=$true;$psi.WindowStyle='Hidden'
    $psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true;$psi.Environment['WAYFARER_COMMANDLET']='1'
    foreach($arg in @((Join-Path $qa 'WayfarerStartupQA.uproject'),'-run=WayfarerLightingPreview','-RenderOffScreen','-AllowCommandletRendering','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-stdout','-FullStdOutLogOutput',('-abslog='+(Join-Path $dir 'render.log')))){$psi.ArgumentList.Add($arg)}
    $psi.ArgumentList.Add('-WayfarerPreviewPort='+$Station)
    if($HangarOnly){$psi.ArgumentList.Add('-WayfarerPreviewHangarOnly')}
    $started=Get-Date
    $process=[Diagnostics.Process]::Start($psi)
    $status=@{task='LightingPreview';state='running';pid=$process.Id;profile=$Profile;station=$Station;host=$qa;noNativeWindow=$true;noOSInput=$true;output=$dir}
    $status|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $dir 'status.json') -Encoding utf8NoBOM
    Write-Output ('Preview rendering PID '+$process.Id+'; '+$dir)
    $stdout=$process.StandardOutput.ReadToEndAsync();$stderr=$process.StandardError.ReadToEndAsync()
    while(-not $process.WaitForExit(500)){
        $process.Refresh()
        if($process.MainWindowHandle -ne [IntPtr]::Zero){throw 'Unexpected native window; stopping owned preview process'}
        if(Get-Process -Name consent -ErrorAction SilentlyContinue){throw 'Authorization process observed; stop owned preview without interacting'}
        if(((Get-Date)-$started).TotalSeconds -gt $TimeoutSeconds){throw 'Preview timeout'}
    }
    [IO.File]::WriteAllText((Join-Path $dir 'stdout.log'),$stdout.GetAwaiter().GetResult())
    [IO.File]::WriteAllText((Join-Path $dir 'stderr.log'),$stderr.GetAwaiter().GetResult())
    $status.state='completed';$status.exitCode=$process.ExitCode
    $status|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $dir 'status.json') -Encoding utf8NoBOM
    if($process.ExitCode -ne 0){throw ('Preview failed, exit '+$process.ExitCode+'; see '+$dir)}
    $result=Get-ChildItem -LiteralPath (Join-Path $qa 'Automation/Evidence/LightingPreview') -Directory | Where-Object {$_.CreationTime -ge $started.AddSeconds(-2)} | Sort-Object CreationTime -Descending | Select-Object -First 1
    if(-not $result -or -not (Test-Path -LiteralPath (Join-Path $result.FullName 'preview.json'))){throw 'Renderer produced no completed receipt'}
    foreach($file in Get-ChildItem -LiteralPath $result.FullName -File){Copy-Item -LiteralPath $file.FullName -Destination (Join-Path $dir $file.Name)}
    Write-Output ('Preview complete: '+$dir)
} finally {
    if($process){if(-not $process.HasExited){$process.Kill($true);$process.WaitForExit()};$process.Dispose()}
    $lease.Dispose()
}
