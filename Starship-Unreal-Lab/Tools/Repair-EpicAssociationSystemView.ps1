[CmdletBinding()]
param([switch]$Apply,[switch]$Restore)
# MAIN-130. Use Windows' registry service because this tool process's user
# Classes view demonstrably differs from the real Epic/Explorer view.
# No HKLM writes, UAC, application launch, ACL changes, or game/save access.
$ErrorActionPreference='Stop'
if($Apply -and $Restore){throw 'Choose one action'}
$taskRoot=Split-Path -Parent $PSScriptRoot
$backupPath=Join-Path $taskRoot 'Automation/Backups/main130-association-warning/system-view-before.json'
$evidencePath=Join-Path $taskRoot 'Automation/Evidence/association-system-view-repair.json'
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$sidHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($sid)))
if($sidHash -cne 'C634BDD9F879C7DD7F31E34006A0CEDA1E84B7133B3FEB14249C4FEA52209B36'){throw 'Different user'}
$ext='_Classes\.uproject'
$history='\Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.uproject\OpenWithList'
$preview='_Classes\SystemFileAssociations\.uproject'
$handler='\shellex\{8895b1c6-b41f-4c1c-a562-0d564250836f}'
$clsid='{D8034CFA-F34B-41FE-AD45-62FCBB52A6DA}'
function Call-Reg([string]$Method,[string]$Suffix,[hashtable]$Extra=@{},[switch]$Machine){
    if($Machine){
        if($Method -notin @('EnumKey','EnumValues','GetStringValue')){throw 'HKLM is read-only'}
        if($Suffix -notmatch '^Software\\Classes\\(?:\.uproject|Unreal\.ProjectFile)(?:\\|$)'){throw 'Machine path outside scope'}
        $h=[uint32]2147483650;$path=$Suffix
    }else{
        $allowed=($Suffix -eq $ext -or $Suffix.StartsWith($ext+'\') -or $Suffix -eq $history -or $Suffix -eq $preview -or $Suffix.StartsWith($preview+'\') -or $Suffix -eq '_Classes\Unreal.ProjectFile' -or $Suffix -eq '\Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.uproject\UserChoice')
        if(-not $allowed){throw 'User path outside scope'}
        if($Method -in @('DeleteKey','CreateKey','SetStringValue') -and -not ($Suffix -eq $ext -or $Suffix.StartsWith($ext+'\') -or $Suffix -eq $history -or $Suffix -eq $preview -or $Suffix.StartsWith($preview+'\'))){throw 'Read-only path'}
        $h=[uint32]2147483651;$path=$sid+$Suffix
    }
    $a=@{hDefKey=$h;sSubKeyName=$path};foreach($k in $Extra.Keys){$a[$k]=$Extra[$k]}
    Invoke-CimMethod -Namespace root/default -ClassName StdRegProv -MethodName $Method -Arguments $a
}
function Read-Tree([string]$Suffix,[switch]$Machine){
    $k=Call-Reg EnumKey $Suffix -Machine:$Machine
    if($k.ReturnValue -eq 2){return}
    if($k.ReturnValue -ne 0){throw "EnumKey failed: $($k.ReturnValue)"}
    $v=Call-Reg EnumValues $Suffix -Machine:$Machine
    if($v.ReturnValue -ne 0){throw 'EnumValues failed'}
    $values=@(for($i=0;$i -lt $v.sNames.Count;$i++){
        if($v.Types[$i] -ne 1){throw 'Unexpected non-string value; stop without mutation'}
        $r=Call-Reg GetStringValue $Suffix @{sValueName=[string]$v.sNames[$i]} -Machine:$Machine
        if($r.ReturnValue -ne 0){throw 'Read named value failed'}
        [ordered]@{name=[string]$v.sNames[$i];type=1;value=$r.sValue}
    })
    # StdRegProv.EnumValues can return null when only the default value exists.
    $d=Call-Reg GetStringValue $Suffix @{sValueName=''} -Machine:$Machine
    if($d.ReturnValue -eq 0 -and @($values|Where-Object name -eq '').Count -eq 0){$values+=,[ordered]@{name='';type=1;value=$d.sValue}}
    if($d.ReturnValue -notin @(0,1,2)){throw 'Unexpected default value result'}
    [ordered]@{suffix=$Suffix;values=@($values|Sort-Object name);children=@($k.sNames|Sort-Object)}
    foreach($c in $k.sNames){Read-Tree ($Suffix+'\'+$c) -Machine:$Machine}
}
function Canon($Value){ConvertTo-Json -InputObject @($Value) -Depth 12 -Compress}
function Snapshot {
    [ordered]@{extension=@(Read-Tree $ext);history=@(Read-Tree $history);preview=@(Read-Tree $preview);machine=@(Read-Tree 'Software\Classes\.uproject' -Machine;Read-Tree 'Software\Classes\Unreal.ProjectFile' -Machine)}
}
function Expected-Extension {
    @([ordered]@{suffix=$ext;values=@();children=@('shellex')};[ordered]@{suffix=$ext+'\shellex';values=@();children=@('{8895b1c6-b41f-4c1c-a562-0d564250836f}')};[ordered]@{suffix=$ext+$handler;values=@([ordered]@{name='';type=1;value=$clsid});children=@()})
}
function Expected-Preview {
    @([ordered]@{suffix=$preview;values=@();children=@('shellex')};[ordered]@{suffix=$preview+'\shellex';values=@();children=@('{8895b1c6-b41f-4c1c-a562-0d564250836f}')};[ordered]@{suffix=$preview+$handler;values=@([ordered]@{name='';type=1;value=$clsid});children=@()})
}
function Write-Checked([string]$Method,[string]$Suffix,[hashtable]$Extra=@{}){
    $r=Call-Reg $Method $Suffix $Extra
    if($r.ReturnValue -ne 0){throw "$Method failed with $($r.ReturnValue) at $Suffix"}
}
function Remove-ExactTree([string]$Suffix,$Expected){
    if((Canon @(Read-Tree $Suffix)) -cne (Canon $Expected)){throw "Concurrent change at $Suffix; refuse removal"}
    # Delete only reviewed leaves, checking each has no remaining child.
    foreach($node in @($Expected|Sort-Object {$_.suffix.Length} -Descending)){
        $k=Call-Reg EnumKey $node.suffix
        if($k.ReturnValue -ne 0 -or @($k.sNames|Where-Object {$_}).Count -gt 0){throw 'Key no longer a leaf'}
        Write-Checked DeleteKey $node.suffix
    }
}
$before=Snapshot
$expectedHistory=@([ordered]@{suffix=$history;values=@([ordered]@{name='a';type=1;value='UnrealEditor.exe'};[ordered]@{name='MRUList';type=1;value='a'});children=@()})
if($Restore){
    if(-not(Test-Path -LiteralPath $backupPath)){throw 'Missing backup'}
    $backup=Get-Content -LiteralPath $backupPath -Raw|ConvertFrom-Json
    if($backup.sidHash -cne $sidHash){throw 'Backup user mismatch'}
    if($before.extension.Count -or $before.history.Count -or (Canon $before.preview) -cne (Canon (Expected-Preview)) -or (Canon $before.machine) -cne (Canon $backup.before.machine)){throw 'Subsequent change; restore refused'}
    foreach($node in @($backup.before.extension)+@($backup.before.history)){
        Write-Checked CreateKey $node.suffix
        foreach($v in $node.values){Write-Checked SetStringValue $node.suffix @{sValueName=[string]$v.name;sValue=[string]$v.value}}
    }
    Remove-ExactTree $preview (Expected-Preview)
    $after=Snapshot
    if((Canon $after.extension) -cne (Canon $backup.before.extension) -or (Canon $after.history) -cne (Canon $backup.before.history)){throw 'Restore readback mismatch'}
    'Restored only reviewed user association keys. No game/save changes.'
    exit 0
}
if((Canon $before.extension) -cne (Canon (Expected-Extension)) -or (Canon $before.history) -cne (Canon $expectedHistory) -or $before.preview.Count){throw 'Preflight differs from reviewed tree; no writes'}
$class=Call-Reg EnumKey '_Classes\Unreal.ProjectFile'
$choice=Call-Reg EnumKey '\Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.uproject\UserChoice'
if($class.ReturnValue -ne 2 -or $choice.ReturnValue -ne 2){throw 'Unexpected class override/UserChoice; stop'}
if(-not $Apply){[ordered]@{mode='reviewed-plan';before=$before;actions=@('Preserve preview registration under SystemFileAssociations\.uproject','Remove exactly three old user extension keys and one OpenWithList leaf','Keep machine registration byte values unchanged');noWrites=$true}|ConvertTo-Json -Depth 12;exit 0}
if(Test-Path -LiteralPath $backupPath){throw 'Existing backup; refuse automatic repeat'}
[ordered]@{time=(Get-Date).ToString('o');sidHash=$sidHash;source='Windows StdRegProv service real HKEY_USERS view';before=$before}|ConvertTo-Json -Depth 15|Set-Content -LiteralPath $backupPath -Encoding utf8
$record=[ordered]@{time=(Get-Date).ToString('o');backup=$backupPath;state='applying';actions=@();warningGoneVerified=$false}
try{
    Write-Checked CreateKey ($preview+$handler)
    Write-Checked SetStringValue ($preview+$handler) @{sValueName='';sValue=$clsid}
    if((Canon @(Read-Tree $preview)) -cne (Canon (Expected-Preview))){throw 'Preview readback failed; originals retained'}
    $record.actions+= 'Preserved actual Monaco preview registration under SystemFileAssociations'
    Remove-ExactTree $ext (Expected-Extension)
    $record.actions+= 'Removed three reviewed conflicting extension keys'
    Remove-ExactTree $history $expectedHistory
    $record.actions+= 'Removed reviewed OpenWithList leaf'
    $after=Snapshot
    if($after.extension.Count -or $after.history.Count -or (Canon $after.machine) -cne (Canon $before.machine)){throw 'Postcondition mismatch'}
    $record.after=$after
    $record.state='applied-service-readback-passed-awaiting-Epic-restart'
}catch{$record.state='failed-partial-actions-preserved';$record.error=$_.Exception.Message;throw}
finally{$record|ConvertTo-Json -Depth 15|Set-Content -LiteralPath $evidencePath -Encoding utf8}
[pscustomobject]$record|Select-Object state,actions,warningGoneVerified|ConvertTo-Json
