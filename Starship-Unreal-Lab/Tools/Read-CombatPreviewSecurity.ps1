#requires -Version 7.0
[CmdletBinding()]
param([Parameter(Mandatory)][string]$Since,[Parameter(Mandatory)][string]$Executable,[Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$exe=[IO.Path]::GetFullPath($Executable)
$outputPath=[IO.Path]::GetFullPath($Output)
if($exe -ne [IO.Path]::GetFullPath('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')){throw 'Fixed MAIN224-GP008 preview commandlet required'}
if(-not $outputPath.StartsWith((Join-Path $lab 'Automation/Evidence/CombatFeedback224-20261029')+[IO.Path]::DirectorySeparatorChar)){throw 'Fixed acceptance evidence directory required'}
$start=([datetimeoffset]::Parse($Since)).LocalDateTime
$result=@{windowsSecuritySettingsChanged=$false;readable=$true;firewallEvents=@();uacEventCount=0;channels=@{}}
foreach($channel in @('Microsoft-Windows-Windows Firewall With Advanced Security/Firewall','Microsoft-Windows-UAC/Operational')){
    $info=Get-WinEvent -ListLog $channel -ErrorAction Stop
    $result.channels[$channel]=@{enabled=$info.IsEnabled;readable=$true}
    try {$events=@(Get-WinEvent -FilterHashtable @{LogName=$channel;StartTime=$start} -ErrorAction Stop)}
    catch {if($_.FullyQualifiedErrorId -like 'NoMatchingEventsFound*'){$events=@()}else{throw}}
    if($channel -like '*UAC*'){$result.uacEventCount=$events.Count}
    else {
        foreach($event in $events){
            $data=@{};([xml]$event.ToXml()).Event.EventData.Data|ForEach-Object{$data[$_.Name]=$_.'#text'}
            if($data.ApplicationPath -and [string]::Equals($data.ApplicationPath,$exe,[StringComparison]::OrdinalIgnoreCase)){
                $result.firewallEvents+=@{id=$event.Id;time=$event.TimeCreated.ToString('o');applicationPath=$data.ApplicationPath;protocol=$data.Protocol;action=$data.Action}
            }
        }
    }
}
$result|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $outputPath -Encoding utf8NoBOM
Write-Output ('Security events retained: candidateFirewall='+$result.firewallEvents.Count+'; UAC='+$result.uacEventCount)
