$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
foreach ($t in 'now', 'A', 'B') {
  & $py -B "$S\runjob_t3.py" r4_build_bl.py "mh_$t" "$S\wMH" "$S\wMH\data\pieces_$t.npz" "$S\wMH" $t render:64 "$S\wMH\mh_shots.json"
  "done $t $(Get-Date -Format HH:mm:ss)"
}
"done all $(Get-Date -Format HH:mm:ss)"