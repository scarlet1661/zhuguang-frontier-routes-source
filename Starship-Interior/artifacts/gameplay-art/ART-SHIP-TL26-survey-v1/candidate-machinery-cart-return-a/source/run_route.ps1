$S = "C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\tl26b5"
$py = "C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:OPENBLAS_NUM_THREADS = 1
# wMRF\base\data\collision-proposal.json = a copy of candidate-machinery-handover-b data/collision-proposal.json (ASCII path for this script)
& $py -B -X utf8 "$S\mr_route.py" "$S\wMRF\route" "$S\wMRF\base" A
"done open $(Get-Date -Format HH:mm:ss)"
& $py -B -X utf8 "$S\mr_route.py" "$S\wMRF\route" "$S\wMRF\base" A closed
"done closed $(Get-Date -Format HH:mm:ss)"
"done all $(Get-Date -Format HH:mm:ss)"
