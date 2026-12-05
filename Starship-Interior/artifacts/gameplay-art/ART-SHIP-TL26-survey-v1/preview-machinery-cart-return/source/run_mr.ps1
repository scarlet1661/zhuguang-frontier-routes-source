$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
& $py -B "$S\runjob_t3.py" r4_build_bl.py mr_A "$S\wMR" "$S\wMR\data\pieces_A.npz" "$S\wMR" A render:64:door_turn_a,door_park_a,hand_a "$S\wMR\mr_shots.json"
"done A $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py mr_B "$S\wMR" "$S\wMR\data\pieces_B.npz" "$S\wMR" B render:64:door_turn_b,door_park_b,hand_b "$S\wMR\mr_shots.json"
"done B $(Get-Date -Format HH:mm:ss)"
"done all $(Get-Date -Format HH:mm:ss)"
