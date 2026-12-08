$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$evidence=Join-Path $lab 'Automation/Evidence/Delivery360'
$verified=Get-Content -LiteralPath (Join-Path $evidence 'native/verified.json') -Raw | ConvertFrom-Json
if(!$verified.passed -or !$verified.cpuOnly -or !$verified.hostRestored){throw 'Native run is not complete and restored'}
$native=Get-Content -LiteralPath $verified.native -Raw | ConvertFrom-Json
$hostRoot='C:\Users\A\AppData\Local\Temp\WayfarerRuntimeBuild\20261029-200714-340daa6c'
$profile=Join-Path $hostRoot 'Automation/Verification/save_trade293_917183E743F44160F8D602A94B9A75FD/save_delivery360'
if([IO.Path]::GetFullPath($native.savePath) -ne (Join-Path $profile 'campaign-unreal.json')){throw 'Unexpected synthetic profile identity'}
Assert-WfHostIdle @($hostRoot)
$profile=Assert-WfGeneratedPath -Path $profile -Root $hostRoot -Tree
$allowed=@('campaign-unreal.json','campaign-unreal.json.bak','campaign-unreal.json.lock')
$items=@(Get-ChildItem -LiteralPath $profile -Force)
if($items.Count -ne 3 -or @($items | Where-Object {$_.PSIsContainer -or $_.Name -notin $allowed}).Count){throw 'Unexpected synthetic profile content'}
$archive=Join-Path $evidence 'native/test-profile'
New-Item -ItemType Directory -Path $archive -Force | Out-Null
$rows=@()
foreach($item in $items){
    $hash=(Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    $dest=Join-Path $archive $item.Name
    if(Test-Path -LiteralPath $dest){
        if((Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw 'Archive already differs'}
    }else{Copy-Item -LiteralPath $item.FullName -Destination $dest}
    if((Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw 'Archive verification failed'}
    $rows+=@{source=$item.FullName;archive=$dest;sha256=$hash;bytes=$item.Length}
}
@{task='MAIN360';role='completed-synthetic-native-profile';files=$rows;personalSaveAccessed=$false} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $evidence 'cleanup-plan.json') -Encoding utf8
Assert-WfHostIdle @($hostRoot)
foreach($row in $rows){
    $checked=Assert-WfGeneratedPath -Path $row.source -Root $hostRoot
    if((Get-FileHash -LiteralPath $checked -Algorithm SHA256).Hash.ToLowerInvariant() -ne $row.sha256){throw 'Synthetic profile changed before cleanup'}
    Remove-Item -LiteralPath $checked
}
Remove-Item -LiteralPath $profile
if(Test-Path -LiteralPath $profile){throw 'Synthetic profile remained'}
@{task='MAIN360';passed=$true;archivedFiles=$rows.Count;removedTemporaryBytes=($rows.bytes | Measure-Object -Sum).Sum;personalSaveAccessed=$false;retained='Unique evidence, current candidate, restore binaries and reusable compile cache'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'cleanup-result.json') -Encoding utf8
Get-Content -LiteralPath (Join-Path $evidence 'cleanup-result.json') -Raw
