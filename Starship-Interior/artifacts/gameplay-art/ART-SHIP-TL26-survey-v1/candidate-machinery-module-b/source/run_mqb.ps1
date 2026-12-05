$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
& $py -B "$S\runjob_t3.py" r4_build_bl.py mqb_export "$S\wMQB" "$S\wMQB\data\pieces.npz" "$S\wMQB" cand "export:SM_TL26_Interior_Crew,SM_TL26_ServiceModule,SM_TL26_ServiceHookL,SM_TL26_ServiceHookR:TL26_machinery_module_b"
"done export $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py mqb_cand "$S\wMQB" "$S\wMQB\data\pieces.npz" "$S\wMQB" cand render:64 "$S\wMQB\mqb_shots.json"
"done cand $(Get-Date -Format HH:mm:ss)"
"done all $(Get-Date -Format HH:mm:ss)"
