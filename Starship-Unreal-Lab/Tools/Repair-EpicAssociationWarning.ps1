[CmdletBinding()]
param([switch]$Apply, [switch]$Restore, [switch]$ClearOpenWithHistory, [switch]$RestoreOpenWithHistory)

# MAIN-130: reconcile Epic's absent-HKCU-extension contract; preserve the preview handler.
# No self-elevation, process launch, UserChoice write, or machine-registry write.
$ErrorActionPreference = 'Stop'
if (@($Apply,$Restore,$ClearOpenWithHistory,$RestoreOpenWithHistory | Where-Object { $_ }).Count -gt 1) { throw 'Choose one repair or restore mode.' }
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskBackup = Join-Path $taskRoot 'Automation/Backups/main130-association-warning/registry-before.json'
$taskEvidence = Join-Path $taskRoot 'Automation/Evidence/association-warning-repair.json'
$taskUtf8 = [Text.UTF8Encoding]::new($false)
$taskExtension = 'Software\Classes\.uproject'
$taskHandlerId = '{8895b1c6-b41f-4c1c-a562-0d564250836f}'
$taskHandler = '{D8034CFA-F34B-41FE-AD45-62FCBB52A6DA}'
$taskTarget = 'Software\Classes\Unreal.ProjectFile\shellex\' + $taskHandlerId
$taskUser = [Microsoft.Win32.Registry]::CurrentUser
$taskExpected = @(
    @{path=$taskExtension; values=@(@{name=''; value='Unreal.ProjectFile'; kind='String'})},
    @{path=$taskExtension+'\OpenWithProgids'; values=@(@{name='Unreal.ProjectFile'; value=''; kind='String'})},
    @{path=$taskExtension+'\shellex'; values=@()},
    @{path=$taskExtension+'\shellex\'+$taskHandlerId; values=@(@{name=''; value=$taskHandler; kind='String'})}
)
function Save-TaskJson($Path, $Value) {
    [IO.File]::WriteAllText($Path, ($Value | ConvertTo-Json -Depth 15), $taskUtf8)
}
function Read-TaskTree($Hive, [string]$Path) {
    $key=$Hive.OpenSubKey($Path)
    if (-not $key) { return }
    try {
        [pscustomobject]@{path=$Path;values=@(foreach($name in $key.GetValueNames()){
            [pscustomobject]@{name=$name;value=$key.GetValue($name);kind=$key.GetValueKind($name).ToString()}
        })}
        foreach($child in $key.GetSubKeyNames()) { Read-TaskTree $Hive ($Path+'\'+$child) }
    } finally { $key.Dispose() }
}
function Assert-TaskTree($Actual, $Expected) {
    if ($Actual.Count -ne $Expected.Count) { throw 'Unexpected registry tree shape; preserving all entries.' }
    foreach($row in $Expected) {
        $current=@($Actual | Where-Object path -CEQ $row.path)
        if($current.Count -ne 1 -or $current[0].values.Count -ne $row.values.Count) { throw 'Registry tree changed.' }
        foreach($value in $row.values) {
            $found=@($current[0].values | Where-Object name -CEQ $value.name)
            if($found.Count -ne 1 -or $found[0].value -cne $value.value -or $found[0].kind -cne $value.kind) {
                throw 'Registry value changed; preserving current state.'
            }
        }
    }
}
function Assert-TaskMachineContract {
    $saved=Get-Content -LiteralPath (Join-Path $taskRoot 'Automation/Backups/main130-machine-association/registry-values-before.json') -Raw | ConvertFrom-Json
    $paths=@{}
    foreach($entry in $saved.expected) {
        $path=$entry.path
        if(-not $paths.ContainsKey($path)) { $paths[$path]=@() }
        $paths[$path]+= [pscustomobject]@{name=$entry.name;value=$entry.value;kind='String'}
        $parent=Split-Path -Parent $path
        while($parent.StartsWith('Software\Classes\Unreal.ProjectFile',[StringComparison]::Ordinal)) {
            if(-not $paths.ContainsKey($parent)) { $paths[$parent]=@() }
            $parent=Split-Path -Parent $parent
        }
    }
    $expected=@(foreach($path in $paths.Keys){[pscustomobject]@{path=$path;values=@($paths[$path])}})
    $actual=@(Read-TaskTree ([Microsoft.Win32.Registry]::LocalMachine) $taskExtension)
    $actual+=@(Read-TaskTree ([Microsoft.Win32.Registry]::LocalMachine) 'Software\Classes\Unreal.ProjectFile')
    Assert-TaskTree $actual $expected
    $choice=$taskUser.OpenSubKey('Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.uproject\UserChoice')
    if($choice){try{if($choice.GetValue('ProgId') -cne 'Unreal.ProjectFile'){throw 'Another user choice is active; no changes.'}}finally{$choice.Dispose()}}
}
function Remove-TaskEmptyKey([string]$Path) {
    $key=$taskUser.OpenSubKey($Path)
    if(-not $key){return}
    try { if($key.ValueCount -ne 0 -or $key.SubKeyCount -ne 0){throw 'Refusing to remove a nonempty key.'} }
    finally { $key.Dispose() }
    $taskUser.DeleteSubKey($Path,$false)
}
Assert-TaskMachineContract
$taskHistoryPath='Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.uproject\OpenWithList'
$taskHistoryExpected=@(@{path=$taskHistoryPath;values=@(
    @{name='a';value='UnrealEditor.exe';kind='String'},
    @{name='MRUList';value='a';kind='String'}
)})
# Epic Launcher 20.3.6 also requires this key absent on Windows 10+.
# Verified in the installed binary's GetRequiredRegistrySettings (RVA D0619E-D062xx),
# which differs from the installed UE5.8 source; never infer launcher parity again.
if($ClearOpenWithHistory -or $RestoreOpenWithHistory) {
    $historyBackup=Join-Path $taskRoot 'Automation/Backups/main130-association-warning/openwith-history-before.json'
    $historyBefore=@(Read-TaskTree $taskUser $taskHistoryPath)
    Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public static class AssociationHistory130 {
 [DllImport("shell32.dll")]public static extern void SHChangeNotify(uint e,uint flags,IntPtr a,IntPtr b);
 [DllImport("shlwapi.dll",CharSet=CharSet.Unicode)]public static extern int AssocQueryString(uint flags,uint kind,string assoc,string extra,StringBuilder output,ref uint count);
}
'@
    if($RestoreOpenWithHistory) {
        $saved=Get-Content -LiteralPath $historyBackup -Raw | ConvertFrom-Json
        Assert-TaskTree @($saved.before) $taskHistoryExpected
        if($historyBefore.Count -gt 0){Assert-TaskTree $historyBefore $taskHistoryExpected}
        $key=$taskUser.CreateSubKey($taskHistoryPath)
        try{foreach($v in $taskHistoryExpected[0].values){$key.SetValue($v.name,$v.value,[Microsoft.Win32.RegistryValueKind]::String)}}finally{$key.Dispose()}
        Assert-TaskTree @(Read-TaskTree $taskUser $taskHistoryPath) $taskHistoryExpected
        [AssociationHistory130]::SHChangeNotify(0x08000000,0x1000,[IntPtr]::Zero,[IntPtr]::Zero)
        'Reviewed OpenWithList history restored; Epic warning can return.'
        exit 0
    }
    Assert-TaskTree $historyBefore $taskHistoryExpected
    if(Test-Path -LiteralPath $historyBackup){throw 'Existing history backup preserved; do not apply again.'}
    if(@(Read-TaskTree $taskUser $taskExtension).Count -ne 0){throw 'User extension key returned; diagnose before changing history.'}
    $previewBefore=@(Read-TaskTree $taskUser $taskTarget)
    Assert-TaskTree $previewBefore @(@{path=$taskTarget;values=@(@{name='';value=$taskHandler;kind='String'})})
    New-Item -ItemType Directory -Path (Split-Path -Parent $historyBackup) -Force | Out-Null
    Save-TaskJson $historyBackup @{before=$historyBefore;restore='Use -RestoreOpenWithHistory as the same user; refuses later different history.'}
    $project=Join-Path $taskRoot '逐光：边境航线.uproject'
    $projectHash=(Get-FileHash -LiteralPath $project).Hash
    $key=$taskUser.OpenSubKey($taskHistoryPath,$true)
    try{
        # Recheck values immediately before deletion; delete the leaf only after empty.
        Assert-TaskTree @(Read-TaskTree $taskUser $taskHistoryPath) $taskHistoryExpected
        foreach($v in $taskHistoryExpected[0].values){$key.DeleteValue($v.name,$false)}
    }finally{$key.Dispose()}
    Remove-TaskEmptyKey $taskHistoryPath
    Assert-TaskMachineContract
    Assert-TaskTree @(Read-TaskTree $taskUser $taskTarget) $previewBefore
    if(@(Read-TaskTree $taskUser $taskHistoryPath).Count -ne 0){throw 'OpenWithList still exists.'}
    $buffer=[Text.StringBuilder]::new(4096);[uint32]$count=4096
    $hr=[AssociationHistory130]::AssocQueryString(0x40,1,'.uproject','open',$buffer,[ref]$count)
    $expectedCommand='"C:\Program Files\Epic Games\Launcher\Engine\Binaries\Win64\UnrealVersionSelector.exe" /editor "%1"'
    if($hr -ne 0 -or $buffer.ToString() -cne $expectedCommand){throw 'Open command changed.'}
    if((Get-FileHash -LiteralPath $project).Hash -cne $projectHash){throw 'Project changed during operation.'}
    [AssociationHistory130]::SHChangeNotify(0x08000000,0x1000,[IntPtr]::Zero,[IntPtr]::Zero)
    $evidence=Get-Content -LiteralPath $taskEvidence -Raw | ConvertFrom-Json
    $evidence.state='launcher-openwith-history-conflict-removed-awaiting-ui'
    $evidence | Add-Member -NotePropertyName launcherHistoryFollowup -NotePropertyValue ([ordered]@{
        timestamp=(Get-Date).ToString('o');priorWarningFixFailedInUserRetest=$true;
        exactInstalledLauncherVersion='20.3.6-0+UE5';
        reason='Installed launcher requires OpenWithList absent on Windows 10+, a condition missing from installed UE5.8 source.';
        binaryEvidence='Automation/Evidence/main130-shell-probe/epic-registry-refs.json';
        before=$historyBefore;afterKeyAbsent=$true;machineContractVerified=$true;
        openCommand=$buffer.ToString();previewUnchanged=$true;projectHashUnchanged=$true;
        userChoiceModified=$false;machineRegistryModified=$false;uacRequested=$false;programsLaunched=$false;
        backup='Automation/Backups/main130-association-warning/openwith-history-before.json';
        guiWarningGoneVerified=$false
    }) -Force
    Save-TaskJson $taskEvidence $evidence
    'Removed only reviewed .uproject OpenWithList history; association contract verified.'
    exit 0
}
$taskBefore=@(Read-TaskTree $taskUser $taskExtension)
$taskTargetBefore=@(Read-TaskTree $taskUser $taskTarget)
$taskProject=Join-Path $taskRoot '逐光：边境航线.uproject'
$taskHash=(Get-FileHash -LiteralPath $taskProject -Algorithm SHA256).Hash

if (-not $Apply -and -not $Restore) {
    Assert-TaskTree $taskBefore $taskExpected
    if($taskTargetBefore.Count -ne 0){throw 'Preview destination already exists; review required.'}
    @{mode='plan';source=$taskBefore;destination=$taskTarget;previewHandler=$taskHandler;
      machineContractVerified=$true;requiresAdministrator=$false;programsLaunched=$false} | ConvertTo-Json -Depth 15
    exit 0
}
Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public static class AssociationWarning130 {
 [DllImport("shell32.dll")]public static extern void SHChangeNotify(uint e,uint flags,IntPtr a,IntPtr b);
 [DllImport("shlwapi.dll",CharSet=CharSet.Unicode)]public static extern int AssocQueryString(uint flags,uint kind,string assoc,string extra,StringBuilder output,ref uint count);
}
'@
if($Restore) {
    $saved=Get-Content -LiteralPath $taskBackup -Raw | ConvertFrom-Json
    Assert-TaskTree @($saved.source) $taskExpected
    if($saved.destination -cne $taskTarget -or $saved.destinationBefore.Count -ne 0){throw 'Backup contract mismatch.'}
    foreach($row in $taskBefore) {
        $expected=@($taskExpected | Where-Object path -CEQ $row.path)
        if($expected.Count -ne 1){throw 'Later source changes; restore refused.'}
        foreach($value in $row.values){
            $match=@($expected[0].values | Where-Object { $_.name -ceq $value.name -and $_.value -ceq $value.value -and $_.kind -ceq $value.kind })
            if($match.Count -ne 1){throw 'Later source values; restore refused.'}
        }
    }
    if($taskTargetBefore.Count -gt 0){Assert-TaskTree $taskTargetBefore @(@{path=$taskTarget;values=@(@{name='';value=$taskHandler;kind='String'})})}
    foreach($row in $taskExpected){$key=$taskUser.CreateSubKey($row.path);try{foreach($v in $row.values){$key.SetValue($v.name,$v.value,[Microsoft.Win32.RegistryValueKind]::String)}}finally{$key.Dispose()}}
    if($taskTargetBefore.Count -gt 0){$key=$taskUser.OpenSubKey($taskTarget,$true);try{$key.DeleteValue('',$false)}finally{$key.Dispose()};Remove-TaskEmptyKey $taskTarget}
    # Leave the harmless empty destination parent to preserve any concurrent additions.
    Assert-TaskTree @(Read-TaskTree $taskUser $taskExtension) $taskExpected
    [AssociationWarning130]::SHChangeNotify(0x08000000,0x1000,[IntPtr]::Zero,[IntPtr]::Zero)
    Save-TaskJson $taskEvidence @{state='warning-fix-restored';timestamp=(Get-Date).ToString('o')}
    exit 0
}
Assert-TaskTree $taskBefore $taskExpected
if($taskTargetBefore.Count -ne 0 -or (Test-Path -LiteralPath $taskBackup)){throw 'Existing destination or backup preserved; review before applying.'}
New-Item -ItemType Directory -Path (Split-Path -Parent $taskBackup) -Force | Out-Null
Save-TaskJson $taskBackup @{source=$taskBefore;destination=$taskTarget;destinationBefore=$taskTargetBefore;restore='Run this script with -Restore as the same ordinary user; changes are guarded.'}
$taskActions=[Collections.Generic.List[string]]::new()
try {
    $key=$taskUser.CreateSubKey($taskTarget)
    try{$key.SetValue('',$taskHandler,[Microsoft.Win32.RegistryValueKind]::String)}finally{$key.Dispose()}
    $taskActions.Add('Preserved preview handler under Unreal.ProjectFile/shellex')
    Assert-TaskTree @(Read-TaskTree $taskUser $taskTarget) @(@{path=$taskTarget;values=@(@{name='';value=$taskHandler;kind='String'})})
    Assert-TaskTree @(Read-TaskTree $taskUser $taskExtension) $taskExpected
    foreach($row in ($taskExpected | Sort-Object { $_.path.Length } -Descending)) {
        $key=$taskUser.OpenSubKey($row.path,$true)
        try{foreach($value in $row.values){
            if($key.GetValue($value.name) -cne $value.value){throw 'Concurrent edit; stopping.'}
            $key.DeleteValue($value.name,$false)
        }}finally{$key.Dispose()}
        Remove-TaskEmptyKey $row.path
        $taskActions.Add('Removed reviewed key: '+$row.path)
    }
    Assert-TaskMachineContract
    if(@(Read-TaskTree $taskUser $taskExtension).Count -ne 0){throw 'User extension still exists.'}
    $buffer=[Text.StringBuilder]::new(4096);[uint32]$count=4096
    $hr=[AssociationWarning130]::AssocQueryString(0x40,1,'.uproject','open',$buffer,[ref]$count)
    $command='"C:\Program Files\Epic Games\Launcher\Engine\Binaries\Win64\UnrealVersionSelector.exe" /editor "%1"'
    if($hr -ne 0 -or $buffer.ToString() -cne $command){throw 'Open command verification failed.'}
    if((Get-FileHash -LiteralPath $taskProject -Algorithm SHA256).Hash -cne $taskHash){throw 'Project changed during operation.'}
    [AssociationWarning130]::SHChangeNotify(0x08000000,0x1000,[IntPtr]::Zero,[IntPtr]::Zero)
    Save-TaskJson $taskEvidence @{task='MAIN-130';state='epic-registry-contract-satisfied';timestamp=(Get-Date).ToString('o');
      actions=@($taskActions);machineRegistryModified=$false;userChoiceModified=$false;programsLaunched=$false;
      projectHashUnchanged=$true;previewHandlerPreserved=$true;resolvedCommand=$buffer.ToString();guiWarningGoneVerified=$false;
      userConfirmedEpicCardOpened=$true;backup='Automation/Backups/main130-association-warning/registry-before.json';
      reference='https://learn.microsoft.com/en-us/windows/win32/shell/how-to-register-a-preview-handler'}
} catch {
    Save-TaskJson $taskEvidence @{task='MAIN-130';state='partial-warning-repair-needs-review';actions=@($taskActions);error=$_.Exception.Message;backup=$taskBackup}
    throw
}
