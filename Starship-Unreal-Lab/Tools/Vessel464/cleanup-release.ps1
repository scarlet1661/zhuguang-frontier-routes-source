param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Vessel464'
$receipt=Get-Content -LiteralPath (Join-Path $e 'normal-r2/plan.json') -Raw|ConvertFrom-Json
if(!$receipt.hostRestored){throw 'Build host not restored'}
$journal=Get-Content -LiteralPath (Join-Path $e 'normal-r2/host-restore-journal.json') -Raw|ConvertFrom-Json
Assert-WfHostIdle @($journal.host)
$dup=Assert-WfGeneratedPath (Join-Path $e 'normal-r2/host-before') $e -Tree
$keepRoot=Assert-WfGeneratedPath (Join-Path $e 'normal/host-before') $e -Tree
$rows=@()
foreach($f in $journal.files){
 if(!$f.backup){continue}
 $p=[IO.Path]::GetFullPath($f.backup)
 if(!$p.StartsWith($dup+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Outside verified backup tree'}
 $relative=[IO.Path]::GetRelativePath($dup,$p)
 $keep=[IO.Path]::GetFullPath((Join-Path $keepRoot $relative))
 if(!$keep.StartsWith($keepRoot+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Outside retained tree'}
 $hash=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()
 if($hash -ne $f.sha256 -or $hash -ne (Get-FileHash -LiteralPath $keep).Hash.ToLowerInvariant() -or $hash -ne (Get-FileHash -LiteralPath $f.path).Hash.ToLowerInvariant()){throw 'Duplicate or restored host changed'}
 $rows+=@{path=$p;retained=$keep;sha256=$hash;bytes=(Get-Item -LiteralPath $p).Length}
}
$plan=Join-Path $e 'cleanup-release-plan.json'
$record=@{task='MAIN464-r2';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;preserve='Both ordinary candidates; all unique evidence, source, editor candidates, personal profiles, Unity and frozen art. Exact original host backup retained.'}
if($Action -eq 'Plan'){
 if(Test-Path -LiteralPath $plan){throw 'Review existing plan'}
 $record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
 $record|Select-Object task,bytes,@{n='count';e={$rows.Count}}
}else{
 $saved=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
 if($saved.files.Count -ne $rows.Count -or $saved.bytes -ne $record.bytes){throw 'Inventory changed'}
 $indexed=@{};foreach($f in $saved.files){if($indexed.ContainsKey($f.path)){throw 'Duplicate plan entry'};$indexed[$f.path]=$f}
 foreach($r in $rows){$f=$indexed[$r.path];if(!$f -or $f.retained -ne $r.retained -or $f.sha256 -ne $r.sha256 -or $f.bytes -ne $r.bytes){throw 'Plan changed'}}
 foreach($r in $rows){Remove-Item -LiteralPath $r.path -Force}
 $record.completed=$true;$record.personalSaveAccessed=$false
 $record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $e 'cleanup-release.json') -Encoding utf8NoBOM
 $record|Select-Object task,bytes,completed
}
