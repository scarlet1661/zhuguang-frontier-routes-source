$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
& $py -B "$S\runjob_t3.py" r4_build_bl.py msb_export "$S\wMSB" "$S\wMSB\data\pieces.npz" "$S\wMSB" cand "export:SM_TL26_Interior_Crew,SM_TL26_IsoHandle:TL26_machinery_starboard_b"
"done export $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py msb_cand "$S\wMSB" "$S\wMSB\data\pieces.npz" "$S\wMSB" cand render:64 "$S\wMSB\msb_shots.json"
"done cand $(Get-Date -Format HH:mm:ss)"
"done all $(Get-Date -Format HH:mm:ss)"
