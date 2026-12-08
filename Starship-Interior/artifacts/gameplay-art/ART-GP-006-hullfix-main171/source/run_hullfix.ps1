#requires -Version 7.0
# ART-GP-006 hull fix (Claude, MAIN-171): regenerate the affected convex proposals with the exact hull. The generators are the
# delivered ones, copied unchanged except for proxy_tools.py / exact_hull.py and the full-precision proposal OBJ; they write only
# under work\ (the delivered r4, ART-GP-006A and ART-GP-006B folders are opened read-only). 青禾 (agri) proposals were already
# exact (residual 2e-13 m) and are not regenerated. Background CPU through run_bl.ps1 (waits while Unreal / Shipping runs).
param([Parameter(Mandatory)][string]$Root, [Parameter(Mandatory)][string]$Lab)
$A = (Resolve-Path (Join-Path $Root '..\..')).Path; $GA = "$A\gameplay-art"; $RB = "$A\freight-art-v132\run_bl.ps1"; $CT = "$Lab\SourceData\StellarEnvironment168\contract.json"
$W = "$Root\work"; New-Item -ItemType Directory -Force "$W\r4\stations", "$W\r4\ports", "$W\006A-stage", "$W\006B-stage", "$W\006A-work", "$W\006B-work" | Out-Null
& $RB -Blend "$A\stellar-concepts-main165\work\current-world.blend" -Script "$Root\source\build_stations.py" -ScriptArgs "$W\r4\stations|$CT" -Log "$W\build_stations.log"
& $RB -Blend "$GA\ART-GP-005B-fix-main159\staging\source\ART-GP-005B_port.blend" -Script "$Root\source\build_ports.py" -ScriptArgs "mine|$W\r4\ports|0|0|r4|contract=$CT" -Log "$W\build_mine.log"
& $RB -Script "$Root\source\build_haven.py" -ScriptArgs "$W\006A-stage|$W\006A-work|$CT" -Log "$W\build_006A.log"
$env:AGP006A_OBJ = "$GA\ART-GP-006A-haven\staging\obj"
& $RB -Script "$Root\source\build_haven_ring.py" -ScriptArgs "$W\006B-stage|$W\006B-work|$CT" -Log "$W\build_006B.log"
"HULLFIX_BUILD_DONE"
