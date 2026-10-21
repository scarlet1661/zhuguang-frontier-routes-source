#requires -Version 7.0
[CmdletBinding()]
param([Parameter(Mandatory)][ValidateSet('inspect','migrate','persist','repair_keywords','verify')][string]$Operation,[string]$ExpectedHash)
$ErrorActionPreference='Stop'
$project=Split-Path -Parent $PSScriptRoot
if($Operation -in @('migrate','persist','repair_keywords') -and $ExpectedHash -notmatch '^[a-fA-F0-9]{64}$'){throw 'Migration requires the exact SHA256 of Automation/URP/plan.json from inspect'}
$queue=Join-Path $project 'Automation/URP/Inbox'
New-Item -ItemType Directory -Path $queue -Force|Out-Null
$id='urp-'+[Guid]::NewGuid().ToString('N')
$r=@{id=$id;operation=$Operation;expectedHash=if($ExpectedHash){$ExpectedHash.ToLowerInvariant()}else{''}}
$tmp=Join-Path $queue ($id+'.tmp');$path=Join-Path $queue ($id+'.json')
$r|ConvertTo-Json|Set-Content -LiteralPath $tmp -Encoding utf8
Move-Item -LiteralPath $tmp -Destination $path
[pscustomobject]@{id=$id;receipt=Join-Path $project "Automation/URP/Results/$id.json";status='queued; inspect receipt before claiming success'}
