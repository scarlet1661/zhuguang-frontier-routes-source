$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
& $py -B "$S\runjob_t3.py" r4_build_bl.py mrf_export "$S\wMRF" "$S\wMRF\data\pieces.npz" "$S\wMRF" cand "export:SM_TL26_ServiceCart,SM_TL26_CartYoke,SM_TL26_CartFloorLock,SM_TL26_CartCastorDockFar,SM_TL26_CartCastorDockLever,SM_TL26_CartCastorPedalFar,SM_TL26_CartCastorPedalLever:TL26_machinery_cart_return_a"
"done export $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py mrf_cand "$S\wMRF" "$S\wMRF\data\pieces.npz" "$S\wMRF" cand render:64 "$S\wMRF\mrf_shots.json"
"done cand $(Get-Date -Format HH:mm:ss)"
"done all $(Get-Date -Format HH:mm:ss)"
