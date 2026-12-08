#requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('status','list_parts','set_transform','set_material','refresh_assets','configure_game_scene_entry','verify_bridge_io','verify_migration_domain','verify_game_presentation','verify_game_ui','inspect_game_appearance','repair_game_appearance','verify_game_appearance','inspect_world_emission','repair_world_emission','import_migration_world','build_game_scene','build_game_player','snapshot_corridor','snapshot_corridor_fixtures','inspect_corridor_model','install_corridor','extend_corridor','verify_corridor','inspect_label_contrast','repair_label_contrast','inspect_cockpit_lighting','repair_cockpit_lighting','inspect_cockpit_geometry','inspect_ship_exterior','inspect_bank_clearance','repair_bank_clearance','stage_maintenance_p1a','apply_maintenance_p1a_lights','stage_habitat_p1b','apply_habitat_p1b_lights','inspect_cargo_edges','repair_cargo_edges','inspect_cockpit_contacts','verify_cockpit_contacts','install_cockpit_contacts','verify_installed_cockpit_contacts','inspect_freight_labels','repair_freight_labels','stage_drives_p4a_fix','inspect_drives_p4a_fix','inspect_installed_drives_p4a_fix','install_drives_p4a_fix','inspect_exterior_attachments','repair_exterior_attachments','install_drives_p4a','stage_drives_p4a','verify_drives_p4a','verify_drives_p4a_envelope','verify_drives_p4a_presentation','verify_installed_drives_p4a','install_exterior_r12','verify_installed_exterior_r12','stage_exterior_r12','verify_exterior_r12','verify_exterior_r12_envelope','verify_exterior_r12_collision','stage_exterior_r11','verify_exterior_r11','verify_exterior_r11_envelope','verify_exterior_r11_presentation','verify_exterior_r11_collision','stage_exterior_r10','verify_exterior_r10','verify_exterior_envelope','verify_exterior_presentation','verify_exterior_collision','stage_habitat_p1b_fix','verify_habitat_p1b_fix','inspect_last_build','inspect_render_stability','repair_game_view','inspect_world_text','repair_world_text','verify_envelope','repair_surface_seams')][string]$Operation,
    [string]$AssetPath='Assets/Wayfarer/Generated/Kestrel.prefab',
    [string]$TargetId,
    [float[]]$Position,
    [float[]]$Rotation,
    [float[]]$Scale,
    [float[]]$Color,
    [float]$Metallic=-1,
    [float]$Roughness=-1,
    [string]$ExpectedHash,
    [switch]$NoWait,
    [int]$TimeoutSeconds=20
)
$ErrorActionPreference='Stop'
$project=Split-Path -Parent $PSScriptRoot
$queue=Join-Path $project 'Automation'
$inbox=Join-Path $queue 'Inbox'
New-Item -ItemType Directory -Path $inbox -Force | Out-Null
$id=[Guid]::NewGuid().ToString('N')
$request=@{id=$id;operation=$Operation;assetPath=$AssetPath;metallic=$Metallic;roughness=$Roughness}
if($Operation -like 'set_*' -or $Operation -in @('repair_game_appearance','repair_world_emission','install_corridor','extend_corridor','repair_label_contrast','repair_cockpit_lighting','repair_bank_clearance','stage_maintenance_p1a','apply_maintenance_p1a_lights','stage_habitat_p1b','apply_habitat_p1b_lights','inspect_cargo_edges','repair_cargo_edges','inspect_cockpit_contacts','verify_cockpit_contacts','install_cockpit_contacts','verify_installed_cockpit_contacts','inspect_freight_labels','repair_freight_labels','stage_drives_p4a_fix','inspect_drives_p4a_fix','inspect_installed_drives_p4a_fix','install_drives_p4a_fix','inspect_exterior_attachments','repair_exterior_attachments','install_drives_p4a','stage_drives_p4a','verify_drives_p4a','verify_drives_p4a_envelope','verify_drives_p4a_presentation','verify_installed_drives_p4a','install_exterior_r12','verify_installed_exterior_r12','stage_exterior_r12','verify_exterior_r12','verify_exterior_r12_envelope','verify_exterior_r12_collision','stage_exterior_r11','verify_exterior_r11','verify_exterior_r11_envelope','verify_exterior_r11_presentation','verify_exterior_r11_collision','stage_exterior_r10','verify_exterior_r10','verify_exterior_envelope','verify_exterior_presentation','verify_exterior_collision','stage_habitat_p1b_fix','repair_world_text','repair_surface_seams')) {
    if(-not $ExpectedHash){throw 'Writes require -ExpectedHash from a fresh list_parts receipt or SHA256 of the material asset.'}
    $request.expectedHash=$ExpectedHash
}
if($Operation -eq 'set_transform') {
    if(-not $TargetId -or $Position.Count -ne 3 -or $Rotation.Count -ne 4 -or $Scale.Count -ne 3){throw 'set_transform requires TargetId, Position x,y,z, Rotation quaternion x,y,z,w, Scale x,y,z.'}
    $request.targetId=$TargetId;$request.position=$Position;$request.rotation=$Rotation;$request.scale=$Scale
}
if($Color){$request.color=$Color}
$temp=Join-Path $inbox ($id+'.tmp')
$file=Join-Path $inbox ($id+'.json')
$request | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $temp -Encoding utf8NoBOM
Move-Item -LiteralPath $temp -Destination $file
$result=Join-Path $queue ('Results/'+$id+'.json')
if($NoWait){[pscustomobject]@{id=$id;status='queued';receipt=$result};return}
$watch=[Diagnostics.Stopwatch]::StartNew()
while($watch.Elapsed.TotalSeconds -lt $TimeoutSeconds) {
    if(Test-Path -LiteralPath $result){Get-Content -LiteralPath $result -Raw;return}
    Start-Sleep -Milliseconds 200
}
[pscustomobject]@{id=$id;status='queued';receipt=$result;message='Unity may be closed, compiling, in Play/Prefab mode, or have unsaved edits. The command remains queued; no window was opened.'}
