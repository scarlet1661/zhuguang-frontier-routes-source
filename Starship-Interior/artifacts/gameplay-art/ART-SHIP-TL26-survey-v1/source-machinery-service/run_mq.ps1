$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
$samples = $args[0]; if (-not $samples) { $samples = "64" }
& $py -B "$S\runjob_t3.py" r4_build_bl.py mq_now "$S\wMQ" "$S\wMQ\data\pieces_now.npz" "$S\wMQ" now "render:${samples}:door,inside" "$S\wMQ\mq_shots.json"
"done now $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py mq_A "$S\wMQ" "$S\wMQ\data\pieces_A.npz" "$S\wMQ" A "render:${samples}:door,inside,close" "$S\wMQ\mq_shots.json"
"done A $(Get-Date -Format HH:mm:ss)"
& $py -B "$S\runjob_t3.py" r4_build_bl.py mq_B "$S\wMQ" "$S\wMQ\data\pieces_B.npz" "$S\wMQ" B "render:${samples}:door,inside,close,close_pulled" "$S\wMQ\mq_shots.json"
"done B $(Get-Date -Format HH:mm:ss)"
"done all $(Get-Date -Format HH:mm:ss)"
