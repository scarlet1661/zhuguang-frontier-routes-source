$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
$samples = $args[0]; if (-not $samples) { $samples = "64" }
& $py -B "$S\runjob_t3.py" r4_build_bl.py rcb_export "$S\wRCB" "$S\wRCB\data\pieces.npz" "$S\wRCB" F "export:SM_TL26_Hull_Crew:TL26_roof_covers_b" "$S\wRCB\rcb_shots.json"
"done export $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py rcb_render "$S\wRCB" "$S\wRCB\data\pieces.npz" "$S\wRCB" F "render:${samples}:rear_port,roof_close,roof_side" "$S\wRCB\rcb_shots.json"
"done render $(Get-Date -Format HH:mm:ss)"
"done all $(Get-Date -Format HH:mm:ss)"
