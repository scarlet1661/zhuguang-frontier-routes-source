$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
& $py -B "$S\runjob_t3.py" r4_build_bl.py mr_A2 "$S\wMR" "$S\wMR\data\pieces_A.npz" "$S\wMR" A render:64:door_turn_a,hand_a "$S\wMR\mr_shots.json"
"done A2 $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py mr_B2 "$S\wMR" "$S\wMR\data\pieces_B.npz" "$S\wMR" B render:64:door_turn_b,hand_b "$S\wMR\mr_shots.json"
"done B2 $(Get-Date -Format HH:mm:ss)"
"done all2 $(Get-Date -Format HH:mm:ss)"
