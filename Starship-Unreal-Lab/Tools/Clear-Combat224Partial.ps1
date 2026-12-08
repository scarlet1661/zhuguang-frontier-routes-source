# Fixed abandoned preparation: only verified duplicate files; no engine ever ran here.
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$root=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerStartupQA'))
$target=[IO.Path]::GetFullPath((Join-Path $root '20261029-134959-0d248125'))
if([IO.Path]::GetDirectoryName($target) -ne $root){throw 'Wrong fixed target'}
$ev=Join-Path $lab 'Automation/Evidence/CombatFeedback224-20261029'
$receipt=Join-Path $ev 'partial-host-cleanup.json'
if(Test-Path -LiteralPath $receipt){throw 'Already recorded; inspect receipt'}
$expected=Get-Content -LiteralPath (Join-Path $ev 'gpu-20261029-134959-0d248125/protected-before.json') -Raw|ConvertFrom-Json -AsHashtable
$native=Get-Content -LiteralPath (Join-Path $ev '20261029-134538-1aeb0872/assets.json') -Raw|ConvertFrom-Json -AsHashtable
foreach($k in $native.Keys){if($expected.ContainsKey($k)){throw 'Duplicate key'};$expected[$k]=$native[$k]}
$cur=$target
while($cur){if((Get-Item -LiteralPath $cur -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Ancestor link refused'};$cur=[IO.Path]::GetDirectoryName($cur)}
function Check-Processes {
 foreach($p in Get-CimInstance Win32_Process){if(($p.ExecutablePath -and $p.ExecutablePath.StartsWith($target+'\',[StringComparison]::OrdinalIgnoreCase)) -or ($p.CommandLine -and $p.CommandLine.Contains($target,[StringComparison]::OrdinalIgnoreCase))){throw 'Fixed abandoned host now in use'}}
}
Check-Processes
$all=@(Get-ChildItem -LiteralPath $target -Recurse -Force)
if($all|Where-Object {$_.Attributes -band [IO.FileAttributes]::ReparsePoint}){throw 'Nested link refused'}
$files=@($all|Where-Object {!$_.PSIsContainer});if($files.Count -ne $expected.Count){throw 'Unexpected files'}
[long]$bytes=0
foreach($f in $files){$r=[IO.Path]::GetRelativePath($target,$f.FullName).Replace('\','/');if(!$expected.ContainsKey($r) -or (Get-FileHash -LiteralPath $f.FullName).Hash.ToLowerInvariant() -ne $expected[$r]){throw ('Changed copy: '+$r)};$bytes+=$f.Length}
if($all|Where-Object {$_.PSIsContainer -and $_.FullName -notlike ($target+'\Content*') -and $_.FullName -notlike ($target+'\Config*')}){throw 'Unexpected generated directory'}
$record=@{task='MAIN224';target=$target;state='verified';files=$files.Count;bytes=$bytes;expected=$expected;scope='Aborted prepare duplicate Content/Config; no editor, source or save data created here.'}
$record|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $receipt -Encoding utf8NoBOM
Check-Processes
Remove-Item -LiteralPath $target -Recurse -Force
if(Test-Path -LiteralPath $target){throw 'Incomplete removal'}
$record.state='completed';$record|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $receipt -Encoding utf8NoBOM
[pscustomobject]@{deleted=$target;files=$files.Count;bytesRemoved=$bytes}|ConvertTo-Json
