param([ValidateSet('Plan','Apply')][string]$Action='Plan',[ValidateSet('normal','normal-r1')][string]$Revision='normal',[ValidateSet('Detail509','Detail511')][string]$Review='Detail509')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab ('Automation/Evidence/'+$Review)
$build=Get-Content -LiteralPath (Join-Path $e ($Revision+'/plan.json')) -Raw|ConvertFrom-Json
if(!$build.hostRestored){throw 'Unfinished build'}
$journal=Get-Content -LiteralPath (Join-Path $e ($Revision+'/host-restore-journal.json')) -Raw|ConvertFrom-Json
Assert-WfHostIdle @($journal.host)
$dups=Assert-WfGeneratedPath (Join-Path $e ($Revision+'/host-before')) $e -Tree
$keepBase=Join-Path $lab 'Automation/Evidence/Vessel464'
$keepRoot=Assert-WfGeneratedPath (Join-Path $keepBase 'normal/host-before') $keepBase -Tree
$rows=@()
foreach($f in $journal.files){
 if(!$f.backup){continue}
 # Both trees were checked above, including all links/protected descendants.
 # Do not walk every ancestor again for each of ~2,000 immutable files.
 $p=[IO.Path]::GetFullPath($f.backup)
 if(!$p.StartsWith($dups+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Backup path escaped'}
 $relative=[IO.Path]::GetRelativePath($dups,$p)
 $keep=[IO.Path]::GetFullPath((Join-Path $keepRoot $relative))
 if(!$keep.StartsWith($keepRoot+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Retained path escaped'}
 if(!(Test-Path -LiteralPath $keep -PathType Leaf)){continue}
 $hash=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()
 if($hash -ne $f.sha256){throw 'Current rollback differs from journal'}
 if($hash -ne (Get-FileHash -LiteralPath $keep).Hash.ToLowerInvariant()){continue}
 if($hash -ne (Get-FileHash -LiteralPath $f.path).Hash.ToLowerInvariant()){throw 'Host did not retain restored bytes'}
 $rows+=@{path=$p;retained=$keep;sha256=$hash;bytes=(Get-Item -LiteralPath $p).Length}
}
$record=@{revision=$Revision;task=$(if($Review -eq 'Detail511'){'MAIN511'}else{'MAIN510'});files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;personalSaveAccessed=$false}
$plan=Join-Path $e ('cleanup-'+$Revision+'-plan.json')
if($Action -eq 'Plan'){
 if(Test-Path -LiteralPath $plan){throw 'Inspect existing plan'}
 $record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
 $saved=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
 if($saved.files.Count -ne $rows.Count -or $saved.bytes -ne $record.bytes){throw 'Inventory changed'}
 $index=@{};foreach($r in $saved.files){if($index.ContainsKey($r.path)){throw 'Repeated path'};$index[$r.path]=$r}
 foreach($r in $rows){$s=$index[$r.path];if(!$s -or $s.sha256 -ne $r.sha256 -or $s.retained -ne $r.retained -or $s.bytes -ne $r.bytes){throw 'Plan changed'}}
 foreach($r in $rows){Remove-Item -LiteralPath $r.path -Force}
 $record.completed=$true
 $record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $e ('cleanup-'+$Revision+'.json')) -Encoding utf8NoBOM
}
$record|Select-Object task,bytes,completed,@{n='count';e={$rows.Count}}|ConvertTo-Json
