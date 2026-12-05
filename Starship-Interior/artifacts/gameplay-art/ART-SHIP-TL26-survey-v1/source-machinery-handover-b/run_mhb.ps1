$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
& $py -B "$S\runjob_t3.py" r4_build_bl.py mhb_export "$S\wMHB" "$S\wMHB\data\pieces.npz" "$S\wMHB" cand "export:SM_TL26_Interior_Crew,SM_TL26_ServiceCart,SM_TL26_CartLatch,SM_TL26_CartLiftStrips,SM_TL26_CartLiftShaftF,SM_TL26_CartLiftShaftR,SM_TL26_CartLiftLink:TL26_machinery_handover_b"
"done export $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py mhb_cand "$S\wMHB" "$S\wMHB\data\pieces.npz" "$S\wMHB" cand render:64 "$S\wMHB\mhb_shots.json"
"done cand $(Get-Date -Format HH:mm:ss)"
"done all $(Get-Date -Format HH:mm:ss)"