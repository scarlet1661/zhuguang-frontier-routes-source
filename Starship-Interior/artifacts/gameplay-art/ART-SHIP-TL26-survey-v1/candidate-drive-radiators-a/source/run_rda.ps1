$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
$samples = $args[0]; if (-not $samples) { $samples = "64" }
& $py -B "$S\runjob_t3.py" r4_build_bl.py rda_export "$S\wRDA" "$S\wRDA\data\pieces.npz" "$S\wRDA" F "export:SM_TL26_Hull_Crew:TL26_drive_radiators_a" "$S\wRDA\rd2_shots.json"
"done export $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py rda_render "$S\wRDA" "$S\wRDA\data\pieces.npz" "$S\wRDA" F "render:${samples}:front_sb,rear_port,root,root_below" "$S\wRDA\rd2_shots.json"
"done render $(Get-Date -Format HH:mm:ss)"
"done all $(Get-Date -Format HH:mm:ss)"
