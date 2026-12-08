#requires -Version 7.0
[CmdletBinding()]
param(
    [ValidateSet('Plan','Apply')][string]$Mode='Plan',
    [string[]]$RunReceipts,
    [string]$PlanFile,
    [switch]$CloseHost
)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Workflow/cache-policy.ps1')
. (Join-Path $PSScriptRoot 'Workflow/CleanupScope.ps1')
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$evidence=[IO.Path]::GetFullPath((Join-Path $lab 'Automation/Evidence'))
$cacheRoot=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerRuntimeBuild'))
$packageRoot=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerPackaging'))
$previewRoot=[IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerStartupQA'))
$suffixes=@('Intermediate','Plugins\WayfarerRuntime\Intermediate','DerivedDataCache')
$packageSuffixes=$suffixes+@('Saved\Cooked','Saved\StagedBuilds','Saved\Shaders')
function Root-Of([string]$path){
    $matches=@(@($cacheRoot,$packageRoot,$previewRoot)|Where-Object {$path.StartsWith($_+'\',[StringComparison]::OrdinalIgnoreCase)})
    if($matches.Count -ne 1){throw "Outside generated runtime/package roots: $path"};return $matches[0]
}
function Write-Json($path,$value) {[IO.File]::WriteAllText($path,($value|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))}
function Evidence-Path([string]$relative) {
    $path=if([IO.Path]::IsPathRooted($relative)){[IO.Path]::GetFullPath($relative)}else{[IO.Path]::GetFullPath((Join-Path $lab $relative))}
    if(!$path.StartsWith($evidence+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Receipt must belong to this project evidence'}
    return $path
}
function Check-Receipt([string]$receipt) {
    $r=Get-Content -LiteralPath $receipt -Raw|ConvertFrom-Json
    if($r.host){
        if($r.state -notin @('completed','failed') -or $r.productionUnchanged -ne $true){throw "Incomplete or changed run: $receipt"}
        $hostDir=[IO.Path]::GetFullPath($r.host)
    }else{
        if($r.task -notin @('BuildRuntime','PackageRuntime') -or $r.state -ne 'completed' -or $r.exitCode -ne 0 -or !$r.noWindow -or !$r.nullGraphics){throw "Incomplete fixed build/package receipt: $receipt"}
        $hostDir=[IO.Path]::GetFullPath($r.package)
    }
    $root=Root-Of $hostDir
    if([IO.Path]::GetDirectoryName($hostDir) -ne $root -or [IO.Path]::GetFileName($hostDir) -notmatch '^20\d{6}-\d{6}(-\d{3})?-[0-9a-f]{8}$'){throw "Not a generated host: $hostDir"}
    if($root -eq $previewRoot){
        if($r.task -notin @('MAIN202','MAIN223-P2','MAIN224-GP008') -or $r.pid){throw 'Only terminal fixed preview receipts accepted'}
        $guard=Join-Path $hostDir $(if($r.task -eq 'MAIN224-GP008'){'combat224-marker.json'}elseif($r.task -eq 'MAIN223-P2'){'interceptor223-marker.json'}else{'console202-marker.json'})
        if(!(Test-Path -LiteralPath $guard -PathType Leaf)){throw 'Missing fixed console preview marker'}
        $g=Get-Content -LiteralPath $guard -Raw|ConvertFrom-Json
        if($g.task -ne $r.task -or $g.fixed -ne $true){throw 'Wrong preview marker'}
    }
    $marker=if($root -eq $packageRoot){'package-source-manifest.json'}elseif($root -eq $previewRoot){'WayfarerStartupQA.uproject'}else{'HostProject.uproject'}
    if(!(Test-Path -LiteralPath (Join-Path $hostDir $marker) -PathType Leaf)){throw "Missing host marker: $hostDir"}
    return $hostDir
}
function Check-Target([string]$path) {
    $full=[IO.Path]::GetFullPath($path)
    $root=Root-Of $full;$allowedSuffixes=if($root -eq $packageRoot){$packageSuffixes}else{$suffixes}
    $parts=$full.Substring($root.Length+1).Split('\',2)
    if($parts.Count -ne 2 -or $parts[0] -notmatch '^20\d{6}-\d{6}(-\d{3})?-[0-9a-f]{8}$' -or $allowedSuffixes -notcontains $parts[1]){throw "Not a permitted generated cache: $full"}
    $current=$full
    while($current.Length -ge $root.Length){
        if((Get-Item -LiteralPath $current -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Link refused: $current"}
        if($current -eq $root){break};$current=[IO.Path]::GetDirectoryName($current)
    }
    return Join-Path $root $parts[0]
}
function Snapshot([string]$path) {
    $null=Check-Target $path
    $null=Assert-WfGeneratedPath $path (Root-Of $path) -Tree
    $all=@(Get-ChildItem -LiteralPath $path -Force -Recurse)
    if($all|Where-Object {$_.Attributes -band [IO.FileAttributes]::ReparsePoint}){throw "Nested link refused: $path"}
    $files=@($all|Where-Object {!$_.PSIsContainer}|Sort-Object FullName)
    $rows=[Text.StringBuilder]::new();[long]$bytes=0
    foreach($file in $files){$bytes+=$file.Length;$null=$rows.AppendLine($file.FullName.Substring($path.Length+1)+'|'+$file.Length+'|'+$file.LastWriteTimeUtc.Ticks)}
    return [ordered]@{path=$path;bytes=$bytes;files=$files.Count;metadataSha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($rows.ToString())))}
}
function Check-Processes($hosts) {
    # Read only; fail closed if process inventory is unavailable. No process is stopped.
    Assert-WfHostIdle $hosts
}
if($Mode -eq 'Plan'){
    if(!$RunReceipts -or $RunReceipts.Count -eq 0){throw 'Explicit completed runtime receipts required'}
    $runs=@();$targets=@();$hosts=@();$retained=@()
    foreach($rel in $RunReceipts){
        $receipt=Evidence-Path $rel;$hostDir=Check-Receipt $receipt
        if($hosts -contains $hostDir){throw "Duplicate host: $hostDir"};$hosts+=$hostDir
        $runs+=@{receipt=$receipt;receiptSha256=(Get-FileHash -LiteralPath $receipt).Hash;host=$hostDir}
        $allowedSuffixes=if((Root-Of $hostDir) -eq $packageRoot){$packageSuffixes}else{$suffixes}
        foreach($suffix in $allowedSuffixes){
            $path=Join-Path $hostDir $suffix
            if(Test-Path -LiteralPath $path -PathType Container){
                $snap=Snapshot $path
                $last=@((Get-Item -LiteralPath $path).LastWriteTimeUtc,(Get-Item -LiteralPath $receipt).LastWriteTimeUtc)|Sort-Object -Descending|Select-Object -First 1
                $snap.disposition=Get-WfCacheDisposition $path $snap.bytes $last ([IO.DriveInfo]::new([IO.Path]::GetPathRoot($path)).AvailableFreeSpace) -Closed:$CloseHost
                if($snap.disposition -eq 'keep-hot'){$retained+=$snap}else{$targets+=$snap}
            }
        }
    }
    Check-Processes $hosts
    [long]$total=0;foreach($t in $targets){$total+=$t.bytes}
    $out=Join-Path $evidence ('Cleanup-'+(Get-Date -Format 'yyyyMMdd-HHmmss-fff'));New-Item -ItemType Directory -Path $out|Out-Null
    $path=Join-Path $out 'plan.json'
    Write-Json (Join-Path $out 'retained.json') @{policy='24h; 6GiB/cache; 32GiB free';hot=$retained;closed=$CloseHost.IsPresent}
    Write-Json $path ([ordered]@{task='completed-runtime-cache-cleanup';at=[DateTimeOffset]::Now.ToString('o');root=$cacheRoot;packageRoot=$packageRoot;toolSha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash;runs=$runs;scope='Explicit generated compilation/cooking caches only. Preserve source, Content, binaries, logs, saves, backups and published/candidate builds.';bytes=$total;targets=$targets})
    [pscustomobject]@{mode='plan';plan=$path;directories=$targets.Count;logicalGiB=[math]::Round($total/1GB,3)}|ConvertTo-Json
    exit 0
}
if(!$PlanFile){throw 'Explicit reviewed plan required'}
$planPath=Evidence-Path $PlanFile;$plan=Get-Content -LiteralPath $planPath -Raw|ConvertFrom-Json
if($plan.task -ne 'completed-runtime-cache-cleanup' -or $plan.root -ne $cacheRoot -or $plan.packageRoot -ne $packageRoot -or [DateTimeOffset]::Now-[DateTimeOffset]::Parse($plan.at) -gt [TimeSpan]::FromHours(4)){throw 'Wrong or expired cleanup plan'}
if($plan.toolSha256 -ne (Get-FileHash -LiteralPath $PSCommandPath).Hash){throw 'Cleaner changed after plan'}
$resultPath=Join-Path ([IO.Path]::GetDirectoryName($planPath)) 'result.json';if(Test-Path -LiteralPath $resultPath){throw 'Existing result; inspect before retry'}
$hosts=@();foreach($run in $plan.runs){
    $receipt=Evidence-Path $run.receipt
    if((Get-FileHash -LiteralPath $receipt).Hash -ne $run.receiptSha256){throw 'Run receipt changed'}
    $hostDir=Check-Receipt $receipt;if($hostDir -ne $run.host){throw 'Host changed'};$hosts+=$hostDir
}
Check-Processes $hosts
foreach($t in $plan.targets){
    if($hosts -notcontains (Check-Target $t.path)){throw 'Unlisted host'}
    $now=Snapshot $t.path;if($now.metadataSha256 -ne $t.metadataSha256 -or $now.bytes -ne $t.bytes){throw "Cache changed since plan: $($t.path)"}
}
$drive=[IO.DriveInfo]::new([IO.Path]::GetPathRoot($cacheRoot))
$result=[ordered]@{task=$plan.task;startedAt=[DateTimeOffset]::Now.ToString('o');state='deleting';planSha256=(Get-FileHash -LiteralPath $planPath).Hash;freeBefore=$drive.AvailableFreeSpace;bytesRemoved=0L;deleted=@();error=$null}
Write-Json $resultPath $result
try{
    foreach($t in $plan.targets){
        Check-Processes @((Check-Target $t.path))
        $now=Snapshot $t.path;if($now.metadataSha256 -ne $t.metadataSha256){throw "Concurrent change: $($t.path)"}
        # Canonical absolute target and ancestor links checked immediately before literal native deletion.
        Remove-Item -LiteralPath $t.path -Recurse -Force
        if(Test-Path -LiteralPath $t.path){throw "Delete incomplete: $($t.path)"}
        $result.bytesRemoved+=[long]$t.bytes;$result.deleted+=@{path=$t.path;bytes=$t.bytes;files=$t.files};Write-Json $resultPath $result
    }
    $result.state='completed'
}catch{$result.state='failed';$result.error=$_.Exception.Message;throw}
finally{$result.endedAt=[DateTimeOffset]::Now.ToString('o');$result.freeAfter=$drive.AvailableFreeSpace;$result.freeSpaceDelta=$result.freeAfter-$result.freeBefore;Write-Json $resultPath $result}
[pscustomobject]@{state=$result.state;directories=$result.deleted.Count;logicalGiB=[math]::Round($result.bytesRemoved/1GB,3);result=$resultPath}|ConvertTo-Json
