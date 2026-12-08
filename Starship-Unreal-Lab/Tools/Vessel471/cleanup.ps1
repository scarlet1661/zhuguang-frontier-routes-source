param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$root=Join-Path $lab 'Automation/Evidence/Vessel471/compare/diagnostic'
Assert-WfHostIdle @($root)
$proof=Get-Content -LiteralPath (Join-Path $root 'cleanup-provenance.json') -Raw|ConvertFrom-Json
if(!$proof.diagnosticCodeIdentical -or !(Test-Path -LiteralPath $proof.originalBinary) -or !(Test-Path -LiteralPath $proof.retainedSymbols)){throw 'Missing retained evidence'}
$names=@('WayfarerCandidate-Win64-Shipping.exe','WayfarerCandidate-Win64-Shipping.pdb','symbols.map')
$rows=@()
foreach($r in $proof.files){
 $p=Assert-WfGeneratedPath $r.path $root
 if([IO.Path]::GetFileName($p) -notin $names -or [IO.Path]::GetDirectoryName($p) -ne $root){throw 'Unexpected cleanup item'}
 if((Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant() -ne $r.sha256 -or (Get-Item -LiteralPath $p).Length -ne $r.bytes){throw 'Generated evidence changed'}
 $rows+=@{path=$p;sha256=$r.sha256;bytes=$r.bytes}
}
if($rows.Count -ne 3){throw 'Incomplete inventory'}
$record=@{task='MAIN472';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;retained=@($proof.originalBinary,$proof.retainedSymbols,$proof.retainedCrashDumps);personalSaveAccessed=$false}
$plan=Join-Path $root 'cleanup-plan.json'
if($Action -eq 'Plan'){
 if(Test-Path -LiteralPath $plan){throw 'Plan already exists'}
 $record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
 $saved=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
 if($saved.files.Count -ne 3 -or $saved.bytes -ne $record.bytes){throw 'Plan changed'}
 foreach($r in $rows){if(@($saved.files|Where-Object {$_.path -eq $r.path -and $_.sha256 -eq $r.sha256 -and $_.bytes -eq $r.bytes}).Count -ne 1){throw 'Plan differs'}}
 foreach($r in $rows){Remove-Item -LiteralPath $r.path -Force}
 $record.completed=$true
 $record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $root 'cleanup.json') -Encoding utf8NoBOM
}
$record|Select-Object task,bytes,completed,files|ConvertTo-Json -Depth 4
