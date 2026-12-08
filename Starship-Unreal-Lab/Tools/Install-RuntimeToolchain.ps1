#requires -Version 7.0
[CmdletBinding()]
param([switch]$Install,[switch]$NetFx)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$exe=Join-Path $lab 'Automation/Prerequisites/vs_BuildTools.exe'
$expected='2A6AA7D94E38D457A4EB3930FC60056ECAB06865B2EB925E5275B8473A017583'
$signature=Get-AuthenticodeSignature -LiteralPath $exe
if($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch '^CN=Microsoft Corporation,') {throw 'Microsoft signature verification failed'}
if((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -ne $expected){throw 'Reviewed installer hash changed'}
$installRoot='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
$components=@('Microsoft.VisualStudio.Workload.VCTools','Microsoft.VisualStudio.Component.VC.14.44.17.14.x86.x64','Microsoft.VisualStudio.Component.VC.14.44.17.14.ATL','Microsoft.VisualStudio.Component.Windows11SDK.22621')
if($NetFx){$components=@('Microsoft.Net.Component.4.8.SDK','Microsoft.Net.Component.4.8.TargetingPack')}
$arguments='--quiet --wait --norestart --nocache --installPath "'+$installRoot+'" '+(($components | ForEach-Object {'--add '+$_}) -join ' ')
if($NetFx){$arguments='modify '+$arguments}
$plan=[ordered]@{task='MAIN-131';source='https://aka.ms/vs/17/release/vs_BuildTools.exe';installer=$exe;sha256=$expected;signature=$signature.Status.ToString();installPath=$installRoot;components=$components;arguments=$arguments;restartAllowed=$false;userApprovalRequired='One UAC for native C++ toolchain installation. Prior Epic-repair popup permission does not apply.';state='prepared-not-installed'}
$planFile=if($NetFx){'Automation/Prerequisites/netfx-plan.json'}else{'Automation/Prerequisites/toolchain-plan.json'}
$plan | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $lab $planFile) -Encoding utf8NoBOM
if(-not $Install){$plan | ConvertTo-Json -Depth 4;return}
# Invoke -Install only after explicit user approval for this system installation.
if((Test-Path -LiteralPath $installRoot) -and -not $NetFx){throw 'Installation already present: inspect it instead of reinstalling'}
if($NetFx -and -not (Test-Path -LiteralPath $installRoot)){throw 'Existing C++ toolchain required'}
if(Get-Process -Name vs_installer,vs_installershell,vs_setup_bootstrapper -ErrorAction SilentlyContinue){throw 'Another Visual Studio setup is active'}
$result=Join-Path $lab $(if($NetFx){'Automation/Prerequisites/netfx-installation.json'}else{'Automation/Prerequisites/toolchain-installation.json'})
if(Test-Path -LiteralPath $result){throw 'A prior attempt exists; inspect its result before another install'}
$p=Start-Process -FilePath $exe -ArgumentList $arguments -Verb RunAs -WindowStyle Hidden -PassThru
@{state='running';pid=$p.Id;started=(Get-Date).ToString('o');noRestart=$true} | ConvertTo-Json | Set-Content -LiteralPath $result -Encoding utf8NoBOM
Write-Output ('Started approved toolchain installer PID '+$p.Id)
$p.WaitForExit()
$code=$p.ExitCode
@{state='exited';pid=$p.Id;exitCode=$code;completed=(Get-Date).ToString('o');needsRestart=($code -eq 3010);buildVerified=$false} | ConvertTo-Json | Set-Content -LiteralPath $result -Encoding utf8NoBOM
if($code -notin @(0,3010)){throw ('Installer failed: '+$code)}
Write-Output ('Installer exit '+$code+'. Verify compiler, SDK and a native build before acceptance.')
