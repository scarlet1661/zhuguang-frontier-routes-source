[CmdletBinding()]
param([switch]$Apply, [switch]$Rollback)

# Default is read-only planning. Never self-elevates, starts Unreal, or changes user defaults.
$ErrorActionPreference = 'Stop'
if ($Apply -and $Rollback) { throw 'Choose Apply or Rollback, not both.' }
$taskProjectRoot = Split-Path -Parent $PSScriptRoot
$taskSelector = 'C:\Program Files\Epic Games\Launcher\Engine\Binaries\Win64\UnrealVersionSelector.exe'
$taskEvidence = Join-Path $taskProjectRoot 'Automation\Evidence\machine-association-repair.json'
$taskBackupDir = Join-Path $taskProjectRoot 'Automation\Backups\main130-machine-association'
$taskBackup = Join-Path $taskBackupDir 'registry-values-before.json'
$taskProject = Join-Path $taskProjectRoot '逐光：边境航线.uproject'
$taskUtf8 = [Text.UTF8Encoding]::new($false)

function Save-TaskJson($Path, $Value) {
    [IO.File]::WriteAllText($Path, ($Value | ConvertTo-Json -Depth 10), $taskUtf8)
}

function Read-TaskValue($Entry) {
    $key = [Microsoft.Win32.Registry]::LocalMachine.OpenSubKey($Entry.path)
    try {
        $exists = $null -ne $key
        $hasValue = $exists -and ($key.GetValueNames() -contains $Entry.name)
        [ordered]@{
            path = $Entry.path; name = $Entry.name; keyExisted = $exists
            valueExisted = $hasValue
            value = if ($hasValue) { $key.GetValue($Entry.name) } else { $null }
            kind = if ($hasValue) { $key.GetValueKind($Entry.name).ToString() } else { $null }
        }
    } finally { if ($key) { $key.Close() } }
}

$taskQuote = '"' + $taskSelector + '"'
$taskEntries = @(
    @{path='Software\Classes\.uproject'; name=''; value='Unreal.ProjectFile'},
    @{path='Software\Classes\Unreal.ProjectFile'; name=''; value='Unreal Engine Project File'},
    @{path='Software\Classes\Unreal.ProjectFile\DefaultIcon'; name=''; value=$taskQuote}
)
$taskVerbs = @(
    @{name='open'; label='Open'; argument='/editor'},
    @{name='run'; label='Launch game'; argument='/game'},
    @{name='rungenproj'; label='Generate Visual Studio project files'; argument='/projectfiles'},
    @{name='switchversion'; label='Switch Unreal Engine version...'; argument='/switchversion'}
)
foreach ($verb in $taskVerbs) {
    $path = 'Software\Classes\Unreal.ProjectFile\shell\' + $verb.name
    $taskEntries += @{path=$path; name=''; value=$verb.label}
    if ($verb.name -ne 'open') { $taskEntries += @{path=$path; name='Icon'; value=$taskQuote} }
    $taskEntries += @{path=$path+'\command'; name=''; value=($taskQuote+' '+$verb.argument+' "%1"')}
}

if (-not (Test-Path -LiteralPath $taskSelector -PathType Leaf)) { throw 'Official version selector missing.' }
$taskSignature = Get-AuthenticodeSignature -LiteralPath $taskSelector
if ($taskSignature.Status -ne 'Valid' -or $taskSignature.SignerCertificate.Subject -notmatch 'Epic Games') {
    throw 'Expected a valid Epic Games signature.'
}
$taskSelectorHash = (Get-FileHash -LiteralPath $taskSelector -Algorithm SHA256).Hash
if ($taskSelectorHash -ne '61F8D9DDCEE3D54ECC7A1D92EDFBC5A0E0BCBFE1041BA53632AC11623929A375') {
    throw 'Selector changed since review; inspect the new installation before applying.'
}
$taskProjectHash = (Get-FileHash -LiteralPath $taskProject -Algorithm SHA256).Hash
$taskBefore = @($taskEntries | ForEach-Object { Read-TaskValue $_ })
$taskAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $Apply -and -not $Rollback) {
    [ordered]@{mode='plan';hive='HKEY_LOCAL_MACHINE';isAdministrator=$taskAdmin;
        selector=$taskSelector;entries=$taskEntries;before=$taskBefore;
        neverTouches=@('HKCU and UserChoice','Unity','save files','Unreal assets');
        applyCommand='Run this exact script with -Apply in an administrator process only after user authorization';
        rollbackCommand='Run this exact script with -Rollback; it checks current values before restoring'} | ConvertTo-Json -Depth 10
    exit 0
}
if (-not $taskAdmin) { throw 'Administrator permission is required; this script will not request it.' }

Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public static class WayfarerMachineAssociation {
 [DllImport("shell32.dll")]public static extern void SHChangeNotify(uint e,uint flags,IntPtr a,IntPtr b);
 [DllImport("shlwapi.dll",CharSet=CharSet.Unicode,ExactSpelling=true)]static extern int AssocQueryStringW(uint flags,uint kind,string assoc,string extra,StringBuilder output,ref uint length);
 public static string Command() {var s=new StringBuilder(32768);uint n=32768;int hr=AssocQueryStringW(0,1,".uproject","open",s,ref n);return hr==0?s.ToString():"HRESULT:0x"+hr.ToString("X8");}
}
'@

if ($Rollback) {
    $saved = Get-Content -LiteralPath $taskBackup -Raw | ConvertFrom-Json
    if ($saved.hive -ne 'HKEY_LOCAL_MACHINE' -or $saved.expected.Count -ne $taskEntries.Count -or
        $saved.before.Count -ne $taskEntries.Count) { throw 'Invalid rollback contract.' }
    $restoreIndices = @()
    for ($i=0; $i -lt $taskEntries.Count; $i++) {
        $now = Read-TaskValue $taskEntries[$i]
        $expected = $saved.expected[$i]
        $old = $saved.before[$i]
        if ($expected.path -cne $taskEntries[$i].path -or $expected.name -cne $taskEntries[$i].name -or
            $expected.value -cne $taskEntries[$i].value -or $old.path -cne $expected.path -or
            $old.name -cne $expected.name) { throw 'Rollback contract mismatch.' }
        if ($now.valueExisted -eq $old.valueExisted -and $now.value -ceq $old.value -and $now.kind -eq $old.kind) { continue }
        if ($now.value -cne $expected.value -or $now.kind -ne 'String') { throw 'Later edits detected; rollback refused.' }
        $restoreIndices += $i
    }
    for ($i=$taskEntries.Count-1; $i -ge 0; $i--) {
        if ($restoreIndices -notcontains $i) { continue }
        $old = $saved.before[$i]
        $key = [Microsoft.Win32.Registry]::LocalMachine.OpenSubKey($old.path, $true)
        try {
            if ($old.valueExisted) { $kind = [Microsoft.Win32.RegistryValueKind]$old.kind; $key.SetValue($old.name, $old.value, $kind) }
            else { $key.DeleteValue($old.name, $false) }
        } finally { if ($key) { $key.Close() } }
    }
    # Empty keys are harmless; avoid recursive deletion of any later changes.
    [WayfarerMachineAssociation]::SHChangeNotify(0x08000000,0x1000,[IntPtr]::Zero,[IntPtr]::Zero)
    Save-TaskJson $taskEvidence @{task='MAIN-130';state='machine-values-rolled-back';timestamp=[DateTimeOffset]::Now.ToString('o')}
    exit 0
}

for ($i=0; $i -lt $taskEntries.Count; $i++) {
    if ($taskBefore[$i].valueExisted -and ($taskBefore[$i].value -cne $taskEntries[$i].value -or $taskBefore[$i].kind -ne 'String')) {
        throw 'Unexpected existing machine association; no values were changed.'
    }
}
if (Test-Path -LiteralPath $taskBackup) { throw 'Existing backup preserved; inspect before reapplying.' }
New-Item -ItemType Directory -Path $taskBackupDir -Force | Out-Null
Save-TaskJson $taskBackup @{hive='HKEY_LOCAL_MACHINE';before=$taskBefore;expected=$taskEntries;selectorHash=$taskSelectorHash}
$taskWritten = @()
try {
    foreach ($entry in $taskEntries) {
        $key = [Microsoft.Win32.Registry]::LocalMachine.CreateSubKey($entry.path)
        try { $key.SetValue($entry.name,$entry.value,[Microsoft.Win32.RegistryValueKind]::String) }
        finally { $key.Close() }
        $taskWritten += $entry.path + '::' + $entry.name
    }
    [WayfarerMachineAssociation]::SHChangeNotify(0x08000000,0x1000,[IntPtr]::Zero,[IntPtr]::Zero)
    $taskAfter = @($taskEntries | ForEach-Object { Read-TaskValue $_ })
    for ($i=0; $i -lt $taskEntries.Count; $i++) {
        if ($taskAfter[$i].value -cne $taskEntries[$i].value -or $taskAfter[$i].kind -ne 'String') { throw 'Registry readback mismatch.' }
    }
    $taskResolved = [WayfarerMachineAssociation]::Command()
    if ($taskResolved -cne ($taskQuote+' /editor "%1"')) { throw 'Merged shell association differs from expected command.' }
    if ((Get-FileHash -LiteralPath $taskProject -Algorithm SHA256).Hash -ne $taskProjectHash) { throw 'Project changed concurrently; do not restore project.' }
    Save-TaskJson $taskEvidence @{task='MAIN-130';state='machine-registration-installed-readback-verified';
        timestamp=[DateTimeOffset]::Now.ToString('o');written=$taskWritten;resolvedCommand=$taskResolved;
        projectHashUnchanged=$true;guiVerified=$false;programsLaunched=$false}
} catch {
    Save-TaskJson $taskEvidence @{task='MAIN-130';state='failed-review-partial-writes';timestamp=[DateTimeOffset]::Now.ToString('o');
        written=$taskWritten;error=$_.Exception.Message;backup=$taskBackup;guiVerified=$false}
    throw
}
