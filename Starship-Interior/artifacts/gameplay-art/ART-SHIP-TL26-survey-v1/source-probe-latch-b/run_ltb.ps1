$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
& $py -B "$S\runjob_t3.py" r4_build_bl.py ltb_export "$S\wLTB" "$S\wLTB\data\pieces.npz" "$S\wLTB" cand "export:SM_TL26_Probe_Head,SM_TL26_ProbeStrap,SM_TL26_ProbeHookF,SM_TL26_ProbeHookR:TL26_probe_latch_b"
"done export $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py ltb_cand "$S\wLTB" "$S\wLTB\data\pieces.npz" "$S\wLTB" cand render:64 "$S\wLTB\ltb_shots.json"
"done cand $(Get-Date -Format HH:mm:ss)"
