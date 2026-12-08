#requires -Version 7.0
[CmdletBinding()]
param([int]$TimeoutSeconds=240)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$pauseFile=Join-Path $lab 'Automation/client-launch-paused.json'
if(Test-Path -LiteralPath $pauseFile){throw 'Client launches paused by user. Keep this guard until launches are authorized again.'}
$report=Get-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/runtime-package-verification.json') -Raw | ConvertFrom-Json
if(-not $report.passed){throw 'Successful cooked package verification required'}
if($report.configuration -and $report.configuration -ne 'Development'){throw 'Fixed audit is development-only; never auto-launch a Shipping player package'}
$package=[IO.Path]::GetFullPath($report.candidate)
$allowed=(Join-Path $lab 'Builds')+[IO.Path]::DirectorySeparatorChar
if(-not $package.StartsWith($allowed) -or -not ([IO.Path]::GetFileName($package)).StartsWith('Unreal-Candidate-')){throw 'Fixed project candidate required'}
$exe=Join-Path $package 'WayfarerCandidate/Binaries/Win64/WayfarerCandidate.exe'
foreach($item in $report.fileHashes.psobject.Properties){if((Get-FileHash -LiteralPath (Join-Path $package $item.Name)).Hash -ne $item.Value){throw ('Candidate changed: '+$item.Name)}}
$busy=Get-CimInstance Win32_Process -Filter "Name='WayfarerCandidate.exe'" | Where-Object {$_.ExecutablePath -and $_.ExecutablePath.StartsWith($package)}
if($busy){throw 'Candidate is already in use; preserve player session'}
Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices; using System.Text;
public static class WayfarerManifest {
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern IntPtr LoadLibraryEx(string p,IntPtr f,uint flags);
 [DllImport("kernel32.dll",SetLastError=true)] static extern IntPtr FindResource(IntPtr h,IntPtr n,IntPtr t);
 [DllImport("kernel32.dll")] static extern uint SizeofResource(IntPtr h,IntPtr r);
 [DllImport("kernel32.dll")] static extern IntPtr LoadResource(IntPtr h,IntPtr r);
 [DllImport("kernel32.dll")] static extern IntPtr LockResource(IntPtr r);
 [DllImport("kernel32.dll")] static extern bool FreeLibrary(IntPtr h);
 public static string Read(string p) {var h=LoadLibraryEx(p,IntPtr.Zero,0x22); if(h==IntPtr.Zero)throw new Exception("Cannot read executable resource"); try {var r=FindResource(h,(IntPtr)1,(IntPtr)24);if(r==IntPtr.Zero)throw new Exception("Manifest missing");var b=new byte[SizeofResource(h,r)];Marshal.Copy(LockResource(LoadResource(h,r)),b,0,b.Length);return Encoding.UTF8.GetString(b);}finally{FreeLibrary(h);}}
}
'@
$manifest=[xml]([WayfarerManifest]::Read($exe).TrimStart([char]0xFEFF))
$level=$manifest.SelectSingleNode("//*[local-name()='requestedExecutionLevel']")
if(-not $level -or $level.level -ne 'asInvoker' -or $level.uiAccess -ne 'false'){throw 'Refuse elevation-capable game executable'}
$id=[guid]::NewGuid().ToString('N')
$fixture=Join-Path $package ('WayfarerCandidate/Automation/Verification/save_package_'+$id)
if(Test-Path -LiteralPath $fixture){throw 'Fresh synthetic directory required'}
New-Item -ItemType Directory -Path (Join-Path $fixture 'UserData') | Out-Null
$out=Join-Path $lab ('Automation/Evidence/PackagedAcceptance/'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+$id.Substring(0,8))
New-Item -ItemType Directory -Path $out | Out-Null
$status=@{task='MAIN-131-packaged-acceptance';candidate=$package;fixture=$fixture;output=$out;state='running';phase=0;noNativeWindow=$true;noOSInput=$true;personalSaveAccessed=$false;phases=@()}
$process=$null
try {
    for($phase=0;$phase -lt 6;$phase++) {
        if(Test-Path -LiteralPath $pauseFile){throw 'Client launch pause requested; stop before next phase'}
        $psi=[Diagnostics.ProcessStartInfo]::new()
        $psi.FileName=$exe;$psi.WorkingDirectory=$package;$psi.UseShellExecute=$false;$psi.CreateNoWindow=$true;$psi.WindowStyle='Hidden'
        $psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true
        foreach($arg in @('-WayfarerPackageAudit',('-WayfarerAuditId='+$id),('-WayfarerAuditPhase='+$phase),('-UserDir='+(Join-Path $fixture 'UserData')),'-RenderOffScreen','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-windowed','-ForceRes','-ResX=1600','-ResY=900','-benchmark','-fps=30','-stdout','-FullStdOutLogOutput',('-abslog='+(Join-Path $out ('phase-'+$phase+'.log'))))){$psi.ArgumentList.Add($arg)}
        $started=Get-Date;$process=[Diagnostics.Process]::Start($psi)
        $status.phase=$phase;$status.pid=$process.Id;$status|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $out 'status.json') -Encoding utf8NoBOM
        Write-Output ('Packaged phase '+$phase+' PID '+$process.Id+'; '+$out)
        $stdout=$process.StandardOutput.ReadToEndAsync();$stderr=$process.StandardError.ReadToEndAsync()
        while(-not $process.WaitForExit(500)){
            if(Test-Path -LiteralPath $pauseFile){throw 'Stop requested for this owned synthetic audit'}
            $process.Refresh()
            if($process.MainWindowHandle -ne [IntPtr]::Zero){throw 'Unexpected native window: stopping this owned audit'}
            if(((Get-Date)-$started).TotalSeconds -gt $TimeoutSeconds){throw ('Phase timeout: '+$phase)}
        }
        [IO.File]::WriteAllText((Join-Path $out ('phase-'+$phase+'-stdout.log')),$stdout.GetAwaiter().GetResult())
        [IO.File]::WriteAllText((Join-Path $out ('phase-'+$phase+'-stderr.log')),$stderr.GetAwaiter().GetResult())
        $exitCode=$process.ExitCode;$process.Dispose();$process=$null
        $phaseReport=Join-Path $fixture ('phase-'+$phase+'.json')
        if(Test-Path -LiteralPath $phaseReport){Copy-Item -LiteralPath $phaseReport -Destination $out;$result=Get-Content -LiteralPath $phaseReport -Raw|ConvertFrom-Json;$status.phases+=@{phase=$phase;passed=$result.passed;exitCode=$exitCode;checks=$result.checks.Count}}
        else {throw ('Missing fixed-stage receipt, exit '+$exitCode)}
        if($exitCode -ne 0 -or -not $result.passed){throw ('Packaged phase failed: '+$phase)}
        Copy-Item -LiteralPath (Join-Path $fixture ('phase-'+$phase+'.png')) -Destination $out
        Write-Output ('Phase '+$phase+' passed; fresh process restart follows.')
    }
    $status.state='completed';$status.passed=$true;$status.pid=$null
} catch {
    $status.state='failed';$status.passed=$false;$status.error=$_.Exception.Message
    throw
} finally {
    if($process){if(-not $process.HasExited){$process.Kill($true);$process.WaitForExit()};$process.Dispose()}
    $status|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $out 'status.json') -Encoding utf8NoBOM
}
Write-Output ('Packaged restart acceptance completed: '+$out)
