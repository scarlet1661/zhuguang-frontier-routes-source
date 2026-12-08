param([switch]$Execute)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$ev=Join-Path $lab 'Automation/Evidence/Review388'
$planPath=Join-Path $ev 'cleanup-local-plan.json'
$failedCandidate=Join-Path $lab 'Builds/Wayfarer-Playable-388-attempt1'
$installed=Get-Content -LiteralPath (Join-Path $ev 'editor-installation.json') -Raw | ConvertFrom-Json
$visual=Get-Content -LiteralPath (Join-Path $ev 'normal/visual-review.json') -Raw | ConvertFrom-Json
if(!$installed.installed -or !$installed.verified -or $installed.version -ne 388 -or !$visual.passed){throw 'Accepted editor and practice verification required'}
if(!$Execute){
 $files=@(Get-ChildItem -LiteralPath (Join-Path $ev 'browser') -Recurse -File -Filter '*.png'; Get-Item -LiteralPath (Join-Path $ev 'u12m_checks_cpu.js'))
 $rows=@($files | ForEach-Object {
  $null=Assert-WfGeneratedPath $_.FullName $ev
  @{path=$_.FullName;bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash}
 })
 $null=Assert-WfGeneratedPath $failedCandidate (Join-Path $lab 'Builds') -Tree
 Assert-WfHostIdle @($failedCandidate)
 $generated=@(Get-ChildItem -LiteralPath $failedCandidate -File -Recurse)
 $tree=@{path=$failedCandidate;bytes=($generated|Measure-Object Length -Sum).Sum;files=$generated.Count;role='uninstalled superseded audit-only candidate; failure screenshots/logs retained separately'}
 @{files=$rows;tree=$tree;bytes=(($files|Measure-Object Length -Sum).Sum+$tree.bytes);reason='Discard temporary browser exports and failed duplicate program after verified editor/practice acceptance; preserve current pending desktop candidate, original GPU captures, source, reports and failure evidence'} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $planPath -Encoding utf8
 Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json | Select-Object bytes,reason | ConvertTo-Json
 exit
}
$plan=Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json
foreach($r in $plan.files){
 $path=Assert-WfGeneratedPath $r.path $ev
 if(!($path.StartsWith((Join-Path $ev 'browser')+[IO.Path]::DirectorySeparatorChar) -and [IO.Path]::GetExtension($path) -eq '.png') -and $path -ne (Join-Path $ev 'u12m_checks_cpu.js')){throw 'Out of cleanup scope'}
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $r.sha256){throw 'Changed output'}
}
$old=Assert-WfGeneratedPath $plan.tree.path (Join-Path $lab 'Builds') -Tree
if($old -ne $failedCandidate){throw 'Unexpected obsolete candidate'}
Assert-WfHostIdle @($old)
$generated=@(Get-ChildItem -LiteralPath $old -File -Recurse)
if($generated.Count -ne $plan.tree.files -or ($generated|Measure-Object Length -Sum).Sum -ne $plan.tree.bytes){throw 'Candidate changed after plan'}
foreach($r in $plan.files){Remove-Item -LiteralPath $r.path}
Remove-Item -LiteralPath $old -Recurse
@{completed=$true;bytesRemoved=$plan.bytes;personalSaveAccessed=$false;originalsPreserved=$true} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $ev 'cleanup-local-result.json') -Encoding utf8
