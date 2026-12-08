#requires -Version 7.0
# ART-UI-01 batch 3 (Claude): rebuild the 23 re-lettered signs and every piece of evidence into <Out>, CPU only, in the background.
# Blender always starts through run_bl.ps1, which waits while Unreal / a Shipping acceptance run is active (Codex GPU gate).
# Reads freight-art-v132 (scene-before.blend, scans, fonts, dry build) and staging-b2's sign table; writes only into <Out>.
# Usage: pwsh -File run_b3.ps1 -Out <dir> [-Python <python.exe with numpy + Pillow>] [-SkipRenders]
param([Parameter(Mandatory)][string]$Out, [string]$Python='C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe', [switch]$SkipRenders)
$ErrorActionPreference='Stop'
$S=$PSScriptRoot; $R=(Resolve-Path (Join-Path $S '..\..\..\..\..\..')).Path
$V="$R\Starship-Interior\artifacts\freight-art-v132"; $env:UI01_V132=$V; $L="$R/Starship-Unreal-Lab"
$B2="$R\Starship-Interior\artifacts\gameplay-art\ART-UI-01-interface-rebuild-v1\staging-b2\copy\sign-copy-b2.json"
$CAMS='SVC_eye_5m,SVC_eye_3m,CARGO_eye_3m,PILOT_eye_2m,ACC_24,ACC_72,ACC_104,CU_filterA,SVC_left_wall,SVC_right_wall,CU_cartridge,CU_airlock,FLIGHT_door,W3_part_01313,W3_part_01350,W3_part_01732,W3_part_01381,W3_part_01724,W3_console_R,W3_console_L,PER_stand_1.0m,SEATED_console_R,SEATED_console_L,W3_part_01423'
New-Item -ItemType Directory -Force "$Out\logs","$Out\previews" | Out-Null
function BL($blend,$script,$a,$log){ $r=& "$S\run_bl.ps1" -Blend $blend -Script "$S\$script" -ScriptArgs $a -Log "$Out\logs\$log"; if($r -ne 'exit 0'){ throw "$script failed: $r ($Out\logs\$log)" } }
function PY(){ & $Python @args; if($LASTEXITCODE){ throw "python $($args[0]) failed ($LASTEXITCODE)" } }
BL "$V\work\scene-before.blend" 'build_signs_b3.py' "$L|$Out\signs|F|label" 'build.log'
BL "$Out\signs\scene-after-F.blend" 'check_signs.py' "$L|$Out\signs\signs.json|$Out\signs" 'check_signs.log'
BL '' 'verify_fbx.py' "$Out\signs\scene-after-F.blend|$Out\signs\signs.json|$Out\signs\fbx|$Out\signs\fbx-verify.json" 'verify_fbx.log'
PY "$S\compare_fbx_dirs.py" "$Out\compare-vs-dry.json" "dry=$V\work\precision-main161\signs\fbx,$Out\signs\fbx"
PY "$S\check_signs_b3.py" "$Out\signs\signs.json" "$Out\signs\fbx" "$Out\signs\fbx" "$Out\signs\checks.json" "$Out\signs\fbx-verify.json" "$V\work\precision-main161\signs\signs.json" "$V\staging\signage\data\checks.json" $B2 "$Out\compare-vs-dry.json" "$Out\check-b3.json"
PY "$S\board_signs_b3.py" "$Out\signs" "$V\staging\signage\fbx" "$V\staging\signage\data\signs.json" "$V\staging\fonts\HarmonyOS_Sans_SC" "$Out\check-b3.json" "$Out\previews\UI01B3-signs-geometry.png"
if(-not $SkipRenders){
  BL "$Out\signs\scene-after-F.blend" 'render_set.py' "$Out\renders|b3|128|100|$CAMS" 'render-b3.log'
  BL "$V\work\precision-main161\signs\scene-after-F.blend" 'render_set.py' "$Out\renders|v132|128|100|$CAMS" 'render-v132.log'
  PY "$S\board_renders_b3.py" "$Out\renders" "$Out\signs\checks.json" "$Out\signs\signs.json" "$Out\check-b3.json" "$V\staging\fonts\HarmonyOS_Sans_SC" "$Out\previews" $CAMS
}
'RUN_B3_OK'
