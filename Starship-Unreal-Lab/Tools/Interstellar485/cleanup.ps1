param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$root=Join-Path $lab 'Automation/Evidence/Interstellar485'
$retainedRoot=Join-Path $lab 'Automation/Evidence/Cold473'
$proof=Get-Content -LiteralPath (Join-Path $root 'cleanup-provenance.json') -Raw|ConvertFrom-Json
Assert-WfHostIdle @($proof.host,$root)
$names=@('UnrealEditor-WayfarerRuntime.dll','UnrealEditor-WayfarerRuntime.pdb','UnrealEditor.modules','UnrealEditor.target')
$rows=@()
foreach($r in $proof.files){
 $p=Assert-WfGeneratedPath $r.path $root
 $keep=Assert-WfGeneratedPath $r.retained $retainedRoot
 if([IO.Path]::GetFileName($p) -notin $names -or [IO.Path]::GetFileName([IO.Path]::GetDirectoryName($p)) -ne 'host-rollback' -or $p -eq $keep){throw 'Not a duplicate rollback file'}
 if((Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant() -ne $r.sha256 -or (Get-Item -LiteralPath $p).Length -ne $r.bytes -or (Get-FileHash -LiteralPath $keep).Hash.ToLowerInvariant() -ne $r.sha256){throw 'Evidence changed'}
 $rows+=@{path=$p;bytes=$r.bytes;sha256=$r.sha256;retained=$keep}
}
if($rows.Count -ne 8){throw 'Unexpected inventory'}
$record=@{task='MAIN485';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;personalSaveAccessed=$false}
$plan=Join-Path $root 'cleanup-plan.json'
if($Action -eq 'Plan'){
 if(Test-Path -LiteralPath $plan){throw 'Plan exists'}
 $record|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
 $old=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
 if($old.files.Count -ne $rows.Count -or $old.bytes -ne $record.bytes){throw 'Plan differs'}
 foreach($r in $rows){if(@($old.files|Where-Object {$_.path -eq $r.path -and $_.sha256 -eq $r.sha256 -and $_.retained -eq $r.retained}).Count -ne 1){throw 'Plan changed'}}
 foreach($r in $rows){Remove-Item -LiteralPath $r.path -Force}
 $record.completed=$true
 $record|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $root 'cleanup.json') -Encoding utf8NoBOM
}
$record|Select-Object task,bytes,completed|ConvertTo-Json
