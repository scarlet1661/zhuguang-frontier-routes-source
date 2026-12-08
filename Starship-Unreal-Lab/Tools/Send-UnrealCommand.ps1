#requires -Version 7.0
param([Parameter(Mandatory)][ValidateSet('status','inventory','inspect_presentation','inspect_surfaces','repair_surface_graphs','repair_directional_priority','model_contract','prepare_model','apply_model','restore_model','set_transform','set_visibility','set_light','set_material')][string]$Operation,
      [hashtable]$Arguments=@{},[string]$ExpectedRevision='')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$inbox=Join-Path $lab 'Automation/Inbox'
New-Item -ItemType Directory -Path $inbox -Force|Out-Null
$id=[Guid]::NewGuid().ToString('N')
$req=@{id=$id;op=$Operation;args=$Arguments}
if($ExpectedRevision){$req.expectedRevision=$ExpectedRevision}
$temp=Join-Path $inbox ($id+'.tmp');$dest=Join-Path $inbox ($id+'.json')
[IO.File]::WriteAllText($temp,($req|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
[IO.File]::Move($temp,$dest)
@{id=$id;request=$dest;response=(Join-Path $lab ('Automation/Outbox/'+$id+'.json'));note='Existing editor consumes this queue; if closed, run Run-Headless.ps1 -Task Queue. This command does not open an editor.'}|ConvertTo-Json
