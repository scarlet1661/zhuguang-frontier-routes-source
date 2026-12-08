param([switch]$Execute)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$evidence=Join-Path $lab 'Automation/Evidence/Review383'
$target=Join-Path $evidence 'cargo-checker-copy'
$planPath=Join-Path $evidence 'cleanup-plan.json'
if(!$Execute){
 $resolved=Assert-WfGeneratedPath $target $evidence -Tree
 $items=@(Get-ChildItem -LiteralPath $resolved -File -Recurse | ForEach-Object {
  [ordered]@{path=$_.FullName;bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLower()}
 })
 if($items.Count -ne 35){throw 'Unexpected file set in disposable checker copy'}
 [long]$total=0;foreach($item in $items){$total += $item['bytes']}
 [ordered]@{target=$resolved;reason='Disposable author checker copy; report and log retained outside';files=$items;bytes=$total} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $planPath -Encoding utf8
 [ordered]@{target=$resolved;files=$items.Count;bytes=$total;plan=$planPath} | ConvertTo-Json
 exit
}
$plan=Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json
$resolved=Assert-WfGeneratedPath $plan.target $evidence -Tree
if($resolved -ne [IO.Path]::GetFullPath($target)){throw 'Wrong cleanup target'}
Assert-WfHostIdle @($resolved)
$actual=@(Get-ChildItem -LiteralPath $resolved -File -Recurse)
if($actual.Count -ne $plan.files.Count){throw 'Cleanup file set changed'}
foreach($i in $plan.files){if((Get-FileHash -LiteralPath $i.path -Algorithm SHA256).Hash.ToLower() -ne $i.sha256){throw 'Cleanup file changed'}}
$a=Get-Content -LiteralPath (Join-Path $target 'data/checks.json') -Raw | ConvertFrom-Json
$b=Get-Content -LiteralPath (Join-Path $evidence 'cargo-cpu.json') -Raw | ConvertFrom-Json
if(!$a.pass -or !$b.pass -or ($a | ConvertTo-Json -Depth 40 -Compress) -ne ($b | ConvertTo-Json -Depth 40 -Compress)){throw 'Checker output not preserved'}
Remove-Item -LiteralPath $resolved -Recurse -Force
[ordered]@{completed=$true;deleted=$resolved;bytes=$plan.bytes;uniqueReportsPreserved=$true;authorPackagesTouched=$false} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'cleanup-result.json') -Encoding utf8
Get-Content -LiteralPath (Join-Path $evidence 'cleanup-result.json')
