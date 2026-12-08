[CmdletBinding()]
param([switch]$CompileOnly, [switch]$RunApprovedDiagnostic, [switch]$WatchEpicStartup)

# Does not self-elevate. User has authorized windows for this association repair.
$ErrorActionPreference = 'Stop'
if ($CompileOnly -and $RunApprovedDiagnostic) { throw 'Choose one mode.' }
if ($RunApprovedDiagnostic -and -not $WatchEpicStartup) { throw 'Current diagnostic requires WatchEpicStartup; no independent repair replay.' }
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskExe = 'C:\Program Files\Epic Games\Launcher\Engine\Binaries\Win64\UnrealVersionSelector.exe'
$taskLauncher = 'C:\Program Files\Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe'
$taskLib = Join-Path $taskRoot 'Automation/Evidence/main130-shell-probe/traceevent/lib/netstandard2.0'
$taskEvidence = Join-Path $taskRoot 'Automation/Evidence/epic-association-startup-trace.json'
$taskPlanPath = Join-Path $taskRoot 'Automation/Evidence/main130-shell-probe/epic-startup-trace-plan.json'
$taskExpectedHash = '61F8D9DDCEE3D54ECC7A1D92EDFBC5A0E0BCBFE1041BA53632AC11623929A375'
if ((Get-FileHash -LiteralPath $taskExe).Hash -cne $taskExpectedHash) { throw 'Official executable changed; review first.' }
if ((Get-FileHash -LiteralPath $taskLauncher).Hash -cne 'F8FB199926FEBA55FD61340DFCE8BDCDB690287479EDDCED86766C1203BACEA8') { throw 'Launcher changed; review first.' }
if (-not $CompileOnly -and -not $RunApprovedDiagnostic) {
    [ordered]@{
        mode='plan-only'; executable=$taskLauncher; launch='none; observe user restart of Epic'; waitSeconds=180;captureSeconds=30;
        record='Only exact-image new Epic/selector PIDs + .uproject/Unreal.ProjectFile registry paths, operation and NTSTATUS. No values/raw ETL/upload.';
        collection='Temporary system-wide kernel registry stream in memory, filtered before recording.';
        permission='User authorized repair-related windows; no input or process termination.';
        safety='No project/game/save access. No process termination. No self-elevation or automatic retry.';
        limitation='Compilation/privacy fixtures do not prove an actual elevated ETW capture works.'
    } | ConvertTo-Json
    exit 0
}
if ($RunApprovedDiagnostic) {
    $taskPrincipal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
    if (-not $taskPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'No elevation. Nothing launched.' }
    $taskPlan = Get-Content -LiteralPath $taskPlanPath -Raw | ConvertFrom-Json
    $taskSidBytes=[Text.Encoding]::UTF8.GetBytes([Security.Principal.WindowsIdentity]::GetCurrent().User.Value)
    $taskSidHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($taskSidBytes))
    if ($taskSidHash -cne $taskPlan.expectedUserSidSha256) { throw 'Different Windows user after elevation; nothing launched.' }
    foreach ($taskFile in $taskPlan.files) {
        $taskFullPath=Join-Path $taskRoot $taskFile.path
        if ((Get-FileHash -LiteralPath $taskFullPath).Hash -cne $taskFile.sha256) { throw 'Reviewed diagnostic file changed; nothing launched.' }
    }
    if (Test-Path -LiteralPath $taskEvidence) { throw 'Existing execution evidence: do not automatically retry.' }
    if (Get-Process -Name UnrealVersionSelector -ErrorAction SilentlyContinue) { throw 'Existing selector must not be duplicated.' }
    $taskSignature = Get-AuthenticodeSignature -LiteralPath $taskExe
    if ($taskSignature.Status -ne 'Valid' -or $taskSignature.SignerCertificate.Subject -notmatch 'CN=Epic Games Inc\.') { throw 'Epic signature validation failed.' }
    $taskLauncherSignature=Get-AuthenticodeSignature -LiteralPath $taskLauncher
    if ($taskLauncherSignature.Status -ne 'Valid' -or $taskLauncherSignature.SignerCertificate.Subject -notmatch 'CN=Epic Games Inc\.') { throw 'Launcher signature validation failed.' }
}
foreach ($taskName in @('Microsoft.Diagnostics.FastSerialization.dll','Microsoft.Diagnostics.Tracing.TraceEvent.dll')) {
    [Reflection.Assembly]::LoadFrom((Join-Path $taskLib $taskName)) | Out-Null
}
$taskReferences = @((Get-ChildItem -LiteralPath (Join-Path $PSHOME 'ref') -Filter '*.dll').FullName)
$taskReferences += Join-Path $taskLib 'Microsoft.Diagnostics.Tracing.TraceEvent.dll'
$taskReferences += Join-Path $taskLib 'Microsoft.Diagnostics.FastSerialization.dll'
Add-Type -Path (Join-Path $PSScriptRoot 'EpicAssociationTrace.cs') -ReferencedAssemblies $taskReferences
[EpicAssociationTrace]::SelfTest()
if ($CompileOnly) { exit 0 }
function Read-TaskAssociation($Hive,[string]$Path) {
    $key=$Hive.OpenSubKey($Path)
    if (-not $key) { return }
    try {
        [pscustomobject]@{path=$Path;values=@(foreach($name in $key.GetValueNames()){
            [pscustomobject]@{name=$name;kind=$key.GetValueKind($name).ToString();value=$key.GetValue($name)}
        })}
        foreach($child in $key.GetSubKeyNames()) { Read-TaskAssociation $Hive ($Path+'\'+$child) }
    } finally { $key.Dispose() }
}
$taskBackup=Join-Path $taskRoot 'Automation/Backups/main130-association-warning/before-epic-startup-trace.json'
if (Test-Path -LiteralPath $taskBackup) { throw 'Existing diagnostic backup; manual review required.' }
$taskBefore=[ordered]@{}
foreach($taskHiveName in @('CurrentUser','LocalMachine')) {
    $taskHive=[Microsoft.Win32.Registry]::$taskHiveName
    $taskBefore[$taskHiveName]=@(foreach($taskPath in @('Software\Classes\.uproject','Software\Classes\Unreal.ProjectFile','Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.uproject')) {
        Read-TaskAssociation $taskHive $taskPath
    })
}
$taskBefore | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $taskBackup -Encoding utf8
$taskRecord=[ordered]@{startedAt=(Get-Date).ToString('o');state='starting-approved-diagnostic';backup=$taskBackup;warningFixed=$false}
$taskRecord | ConvertTo-Json | Set-Content -LiteralPath $taskEvidence -Encoding utf8
try {
    $taskResult=[EpicAssociationTrace]::RunStartup($taskLauncher,$taskExe,(Join-Path $taskRoot 'Automation/Evidence/main130-shell-probe/epic-startup-trace-ready.json'))
    $taskRecord['result']=$taskResult
    $taskRecord['state']=if ($taskResult.Error -or $taskResult.CleanupError) { 'diagnostic-failed' } else { 'capture-returned-requires-review' }
} catch { $taskRecord['state']='diagnostic-failed';$taskRecord['error']=$_.Exception.Message }
finally {
    $taskRecord['finishedAt']=(Get-Date).ToString('o')
    $taskRecord | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $taskEvidence -Encoding utf8
}
[pscustomobject]$taskRecord | Select-Object state,finishedAt | ConvertTo-Json
if ($taskRecord['state'] -eq 'diagnostic-failed') { exit 1 }
