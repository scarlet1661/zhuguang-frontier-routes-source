#requires -Version 7.0
# ART-GP-007-P2 (Claude): run the P2 build chain in order, CPU / background only.  Blender always goes through run_bl.ps1 (waits while
# Unreal / Shipping or an acceptance run is active).  Stops at the first failing step.
# Usage: pwsh -NoProfile -File run_p2_chain.ps1 -Kit <ART-GP-007-interceptor-visual-v1 dir> -From lod|uv|bake|tex|export
param([Parameter(Mandatory)][string]$Kit, [string]$From = 'lod')
$ErrorActionPreference = 'Stop'
$py = 'C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$rb = Join-Path $Kit '..\..\freight-art-v132\run_bl.ps1'
$src = Join-Path $Kit 'source'; $out = Join-Path $Kit 'work\out'; $logs = Join-Path $Kit 'work\logs'
$steps = @('lod', 'uv', 'bake', 'tex', 'export'); $go = $false
function Bl([string]$blend, [string]$script, [string]$argsLine, [string]$log, [string]$ok) {
    $r = @(& pwsh -NoProfile -File $rb -Blend $blend -Script (Join-Path $src $script) -ScriptArgs $argsLine -Log (Join-Path $logs $log))[-1]   # run_bl may print 'waiting: ...' first
    $hit = Select-String -Path (Join-Path $logs $log) -Pattern $ok -SimpleMatch
    if ($r -ne 'exit 0' -or -not $hit) { throw "$script failed ($r); see $log" }
    $hit.Line
}
foreach ($s in $steps) {
    if ($s -eq $From) { $go = $true }
    if (-not $go) { continue }
    switch ($s) {
        'lod'    { if (Test-Path $out) { Remove-Item -LiteralPath $out -Recurse -Force }; Bl (Join-Path $Kit 'work\p1_source_copy.blend') 'p2_lod.py' $out 'lod.log' 'P2_LOD_OK' }
        'uv'     { & $py (Join-Path $src 'p2_uv.py') $out; if ($LASTEXITCODE) { throw 'p2_uv failed' } }
        'bake'   { Bl (Join-Path $out 'p2_lods.blend') 'p2_bake.py' $out 'bake.log' 'P2_BAKE_OK' }
        'tex'    { & $py -W ignore (Join-Path $src 'p2_tex.py') $out | Select-Object -Last 1; if ($LASTEXITCODE) { throw 'p2_tex failed' } }
        'export' { Bl (Join-Path $out 'p2_uv_ao.blend') 'p2_export.py' "$out|$Kit" 'export.log' 'P2_EXPORT_OK' }
    }
}
