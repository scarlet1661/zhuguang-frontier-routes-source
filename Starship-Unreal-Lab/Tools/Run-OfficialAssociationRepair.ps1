[CmdletBinding()]
param([switch]$Apply)

# MAIN-130: one explicitly authorized invocation of Epic's signed repair tool.
# Default is read-only. Does not launch Unreal, alter project files, or access saves.
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskExe = 'C:\Program Files\Epic Games\Launcher\Engine\Binaries\Win64\UnrealVersionSelector.exe'
$taskExpectedHash = '61F8D9DDCEE3D54ECC7A1D92EDFBC5A0E0BCBFE1041BA53632AC11623929A375'
$taskEvidence = Join-Path $taskRoot 'Automation/Evidence/official-association-repair-execution.json'
$taskBackup = Join-Path $taskRoot 'Automation/Backups/main130-association-warning/official-execution-before.json'
$taskProject = Join-Path $taskRoot '逐光：边境航线.uproject'
$taskUtf8 = [Text.UTF8Encoding]::new($false)

function Read-AssociationTree($Hive, [string]$Path) {
    $key = $Hive.OpenSubKey($Path)
    if (-not $key) { return }
    try {
        [pscustomobject]@{path=$Path; values=@(foreach ($name in $key.GetValueNames()) {
            [pscustomobject]@{name=$name; kind=$key.GetValueKind($name).ToString(); value=$key.GetValue($name)}
        })}
        foreach ($child in $key.GetSubKeyNames()) { Read-AssociationTree $Hive ($Path+'\'+$child) }
    } finally { $key.Dispose() }
}
function Read-AssociationSnapshot {
    [ordered]@{
        machine=@(foreach ($path in @('Software\Classes\.uproject','Software\Classes\Unreal.ProjectFile')) {
            Read-AssociationTree ([Microsoft.Win32.Registry]::LocalMachine) $path
        })
        user=@(foreach ($path in @('Software\Classes\.uproject','Software\Classes\Unreal.ProjectFile','Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.uproject')) {
            Read-AssociationTree ([Microsoft.Win32.Registry]::CurrentUser) $path
        })
    }
}
function Save-AssociationJson($Path, $Data) {
    [IO.File]::WriteAllText($Path, ($Data | ConvertTo-Json -Depth 15), $taskUtf8)
}
if ((Get-FileHash -LiteralPath $taskExe).Hash -cne $taskExpectedHash) { throw 'Official repair executable changed; review before execution.' }
$taskSignature = Get-AuthenticodeSignature -LiteralPath $taskExe
if ($taskSignature.Status -ne 'Valid' -or $taskSignature.SignerCertificate.Subject -notmatch 'CN=Epic Games Inc\.') { throw 'Epic signature validation failed.' }
if (Get-Process -Name UnrealVersionSelector -ErrorAction SilentlyContinue) { throw 'A selector is already running; do not duplicate it.' }
$taskPlan = [ordered]@{executable=$taskExe;arguments='/fileassociations';sha256=$taskExpectedHash;signature='Valid Epic Games Inc.';projectSha256=(Get-FileHash -LiteralPath $taskProject).Hash;approval='User explicitly approved this official association repair and one UAC/result dialog.'}
if (-not $Apply) { $taskPlan | ConvertTo-Json; exit 0 }
if ((Test-Path -LiteralPath $taskEvidence) -or (Test-Path -LiteralPath $taskBackup)) { throw 'Execution evidence already exists; never repeat the UAC automatically.' }
$taskBefore = Read-AssociationSnapshot
Save-AssociationJson $taskBackup $taskBefore
$taskRecord = [ordered]@{task='MAIN-130';startedAt=(Get-Date).ToString('o');plan=$taskPlan;backup=$taskBackup;status='uac-request-starting';uacRequests=1;guiWarningGoneVerified=$false}
Save-AssociationJson $taskEvidence $taskRecord
try {
    # This is the only elevation launch. User consent was obtained for this exact action.
    $taskChild = Start-Process -FilePath $taskExe -ArgumentList '/fileassociations' -Verb RunAs -WindowStyle Hidden -PassThru
    $taskRecord['pid'] = $taskChild.Id
    $taskRecord['status'] = 'official-repair-running'
    Save-AssociationJson $taskEvidence $taskRecord
    "Official repair started: PID $($taskChild.Id)."
    $taskChild.WaitForExit()
    $taskRecord['exitCode'] = $taskChild.ExitCode
    $taskRecord['status'] = if ($taskChild.ExitCode -eq 0) {'process-exited-zero-ui-unverified'} else {'official-repair-nonzero-exit'}
} catch {
    $taskRecord['status'] = 'official-launch-or-repair-error'
    $taskRecord['error'] = $_.Exception.Message
} finally {
    $taskRecord['after'] = Read-AssociationSnapshot
    $taskRecord['finishedAt'] = (Get-Date).ToString('o')
    $taskRecord['projectHashUnchanged'] = ((Get-FileHash -LiteralPath $taskProject).Hash -ceq $taskPlan.projectSha256)
    Save-AssociationJson $taskEvidence $taskRecord
}
[pscustomobject]$taskRecord | Select-Object status,pid,exitCode,error,projectHashUnchanged,guiWarningGoneVerified | ConvertTo-Json
