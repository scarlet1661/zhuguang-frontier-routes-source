$ErrorActionPreference='Stop';. (Join-Path $PSScriptRoot 'CleanupScope.ps1')
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'));$e=Join-Path $lab 'Automation/Evidence/Workflow290'
$dir=[IO.Path]::GetFullPath((Join-Path $e ('guard-fixture-'+[guid]::NewGuid().ToString('N'))))
if([IO.Path]::GetDirectoryName($dir) -ne $e){throw 'unexpected QA path'}
$good=Join-Path $dir 'cache';$foreign=Join-Path $dir 'outside';$null=New-Item -Type Directory -Path $good,$foreign
$marker=Join-Path $foreign 'keep.txt';'keep'|Set-Content -LiteralPath $marker
$link=Join-Path $good 'alias';$bad=Join-Path $good 'PlayerData'
$tests=@()
try{
  $null=New-Item -ItemType Junction -Path $link -Target $foreign
  try{$null=Assert-WfGeneratedPath $good $dir -Tree}catch{$tests+='nested-link'}
  if(!((Get-Item -LiteralPath $link -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'not a junction'}
  [IO.Directory]::Delete($link,$false)
  $null=New-Item -Type Directory -Path $bad
  try{$null=Assert-WfGeneratedPath $good $dir -Tree}catch{$tests+='protected-child'}
  [IO.Directory]::Delete($bad,$false)
  try{$null=Assert-WfGeneratedPath $foreign $good}catch{$tests+='scope-escape'}
  try{Assert-WfHostIdle @([IO.Path]::GetDirectoryName((Get-Process -Id $PID).Path))}catch{$tests+='active-host'}
  if($tests.Count -ne 4 -or (Get-Content -LiteralPath $marker) -ne 'keep'){throw 'guard did not reject'}
  $closed=Get-Content -LiteralPath (Join-Path $e 'close-smoke-result.json') -Raw|ConvertFrom-Json
  if(!$closed.passed -or $closed.bytes -ne 624157468){throw 'close evidence missing'}
  $plan=& (Join-Path $PSScriptRoot 'Close-ShareSmoke.ps1') -Mode Plan
  if($plan -ne 'Plan: 0 approved program files'){throw 'cleanup not idempotent'}
  @{passed=$true;negative=$tests;secondPlanCount=0;closed=$closed}|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $e 'cleanup-check.json')
}finally{
  if(Test-Path -LiteralPath $link){[IO.Directory]::Delete($link,$false)}
  if(Test-Path -LiteralPath $bad){[IO.Directory]::Delete($bad,$false)}
  Remove-Item -LiteralPath $marker
  foreach($p in @($good,$foreign,$dir)){[IO.Directory]::Delete($p,$false)}
}
