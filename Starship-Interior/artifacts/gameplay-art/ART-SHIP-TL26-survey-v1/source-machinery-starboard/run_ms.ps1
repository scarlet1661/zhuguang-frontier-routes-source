$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
$samples = $args[0]; if (-not $samples) { $samples = "64" }
& $py -B "$S\runjob_t3.py" r4_build_bl.py ms_now "$S\wMS" "$S\wMS\data\pieces_now.npz" "$S\wMS" now "render:${samples}:door,oblique" "$S\wMS\ms_shots.json"
"done now $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py ms_A "$S\wMS" "$S\wMS\data\pieces_A.npz" "$S\wMS" A "render:${samples}:door,oblique,close_off,close_on,stand" "$S\wMS\ms_shots.json"
"done A $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py ms_B "$S\wMS" "$S\wMS\data\pieces_B.npz" "$S\wMS" B "render:${samples}:door,oblique,close_off,close_on,stand" "$S\wMS\ms_shots.json"
"done B $(Get-Date -Format HH:mm:ss)"
"done all $(Get-Date -Format HH:mm:ss)"
