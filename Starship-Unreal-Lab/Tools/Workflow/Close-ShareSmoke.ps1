param([ValidateSet('Plan','Apply')][string]$Mode='Plan')
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'CleanupScope.ps1')
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$e=Join-Path $lab 'Automation/Evidence/Workflow290'
$approved=Get-Content -LiteralPath (Join-Path $e 'share-288.json') -Raw | ConvertFrom-Json
$normal=Get-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/Dock288-20261101/normal/static.json') -Raw|ConvertFrom-Json -AsHashtable
$root=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/Workflow290-share-smoke/Windows'))
foreach($res in @(720,1080)){
 $r=Get-Content -LiteralPath (Join-Path $e "share-qa/flight$res.json") -Raw|ConvertFrom-Json
 if(!$r.passed -or $r.pid -or $r.personalSaveAccessed -or !$r.exe.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'No completed independent QA'}
}
if((Get-FileHash -LiteralPath $approved.zip).Hash -ne $approved.archiveSHA){throw 'Original distribution no longer matches'}
Assert-WfHostIdle @($root)
$rows=@(foreach($rel in ($normal.hashes.Keys|Sort-Object)){
 if($rel -match '\.pdb$|^Manifest_Debug'){continue}
 $p=[IO.Path]::GetFullPath((Join-Path $root $rel))
 if(!$p.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase) -or $p -match '[\\/]PlayerData([\\/]|$)'){throw 'Invalid manifest scope'}
 if(!(Test-Path -LiteralPath $p)){continue}
 $null=Assert-WfGeneratedPath $p $root
 if((Get-FileHash -LiteralPath $p).Hash -ne $normal.hashes[$rel]){throw "Changed program file: $rel"}
 [ordered]@{path=$p;bytes=(Get-Item -LiteralPath $p).Length;sha=$normal.hashes[$rel]}
})
$plan=Join-Path $e 'close-smoke-plan.json'
if($Mode -eq 'Plan'){
 [ordered]@{root=$root;archiveSHA=$approved.archiveSHA;files=$rows}|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $plan
 "Plan: $($rows.Count) approved program files";return
}
$q=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
if($q.root -ne $root -or $q.archiveSHA -ne $approved.archiveSHA -or $q.files.Count -ne $rows.Count){throw 'Plan changed'}
for($i=0;$i -lt $rows.Count;$i++){if($q.files[$i].path -ne $rows[$i].path -or $q.files[$i].sha -ne $rows[$i].sha){throw 'Stale plan'}}
Assert-WfHostIdle @($root)
[long]$n=0
foreach($item in $rows){
 $path=Assert-WfGeneratedPath $item.path $root
 if((Get-FileHash -LiteralPath $path).Hash -ne $item.sha){throw 'Concurrent edit'}
 Remove-Item -LiteralPath $path -ErrorAction Stop
 $n+=$item.bytes
}
@{passed=$true;files=$rows.Count;bytes=$n;sourceRetained=(Test-Path -LiteralPath $approved.zip);fixturesRetained=$true}|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $e 'close-smoke-result.json')
"Closed $($rows.Count) program files; removed $n bytes. Evidence retained."
