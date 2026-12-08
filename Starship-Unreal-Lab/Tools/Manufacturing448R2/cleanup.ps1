param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Manufacturing448'
$installed=Get-Content -LiteralPath (Join-Path $e 'normal-r2/installed.json') -Raw|ConvertFrom-Json
if(!$installed.installed -or $installed.version -ne 448){throw 'Accepted desktop release required'}
$journal=Get-Content -LiteralPath (Join-Path $e 'normal-r2/host-restore-journal.json') -Raw|ConvertFrom-Json
Assert-WfHostIdle @($journal.host,(Join-Path $lab 'Builds/Wayfarer-Playable-448'))
$duplicateRoot=Assert-WfGeneratedPath (Join-Path $e 'normal-r2/host-before') $e -Tree
$retainedRoot=Assert-WfGeneratedPath (Join-Path $e 'normal/host-before') $e -Tree
$rows=@()
foreach($item in $journal.files){
 if(!$item.backup){continue}
 $p=[IO.Path]::GetFullPath($item.backup)
 if(!$p.StartsWith($duplicateRoot+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Backup outside scoped tree'}
 $keep=$p.Replace((Join-Path $e 'normal-r2/host-before'),(Join-Path $e 'normal/host-before'))
 $keep=[IO.Path]::GetFullPath($keep)
 if(!$keep.StartsWith($retainedRoot+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Retained backup outside scoped tree'}
 $h=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()
 if($h -ne $item.sha256 -or $h -ne (Get-FileHash -LiteralPath $keep).Hash.ToLowerInvariant() -or $h -ne (Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant()){throw 'Restoration/duplicate mismatch'}
 $rows+=@{path=$p;retained=$keep;sha256=$h;bytes=(Get-Item -LiteralPath $p).Length}
}
$failed=Assert-WfGeneratedPath (Join-Path $lab 'Builds/Wayfarer-Playable-448') (Join-Path $lab 'Builds') -Tree
$buildFiles=@(Get-ChildItem -LiteralPath $failed -Recurse -File)
$plan=Join-Path $e 'cleanup-plan.json'
$record=@{task='MAIN448';duplicates=$rows;failedBuild=$failed;failedFiles=$buildFiles.Count;failedBytes=($buildFiles|Measure-Object Length -Sum).Sum;duplicateBytes=($rows|Measure-Object bytes -Sum).Sum;preserve='Accepted r2 build, MAIN441 rollback, all unique images/logs/source/art and save data. One exact pre-build host backup retained.'}
if($Action -eq 'Plan'){
 if(Test-Path -LiteralPath $plan){throw 'Existing cleanup plan'}
 $record|ConvertTo-Json -Depth 7|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
 $record|Select-Object task,failedBuild,failedFiles,failedBytes,duplicateBytes
}else{
 $saved=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
 if($saved.failedBuild -ne $failed -or $saved.failedFiles -ne $buildFiles.Count -or $saved.failedBytes -ne $record.failedBytes -or $saved.duplicates.Count -ne $rows.Count){throw 'Cleanup inventory changed'}
 foreach($r in $rows){if(@($saved.duplicates|Where-Object {$_.path -eq $r.path -and $_.sha256 -eq $r.sha256 -and $_.retained -eq $r.retained}).Count -ne 1){throw 'Duplicate plan changed'}}
 foreach($r in $rows){Remove-Item -LiteralPath (Assert-WfGeneratedPath $r.path (Join-Path $e 'normal-r2')) -Force}
 Remove-Item -LiteralPath (Assert-WfGeneratedPath $failed (Join-Path $lab 'Builds') -Tree) -Recurse -Force
 $record.personalSaveAccessed=$false;$record.completed=$true
 $record|ConvertTo-Json -Depth 7|Set-Content -LiteralPath (Join-Path $e 'cleanup.json') -Encoding utf8NoBOM
}
