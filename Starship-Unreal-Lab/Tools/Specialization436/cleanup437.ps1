param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Specialization437'
$installed=Get-Content -LiteralPath (Join-Path $e 'normal-review/installed.json') -Raw|ConvertFrom-Json
if(!$installed.installed -or $installed.version -ne 437){throw 'Accepted MAIN437 required'}
$old=Get-Content -LiteralPath (Join-Path $e 'normal/static.json') -Raw|ConvertFrom-Json
$archive=Join-Path $lab 'Builds/Wayfarer-Playable-437/Windows'
$native=Get-Content -LiteralPath (Join-Path $e 'native-current.json') -Raw|ConvertFrom-Json
$proof=Get-Content -LiteralPath (Join-Path $native.folder 'host-restored.json') -Raw|ConvertFrom-Json
if(!$proof.passed){throw 'Native host not restored'}
$keep=Join-Path $lab 'Automation/Evidence/Relay435/native/20261110-190919-990478/host-rollback'
Assert-WfHostIdle @($archive)
$rows=@()
foreach($prop in $old.hashes.PSObject.Properties){
    if($prop.Name -match '(^|[/\\])(PlayerData|Saved|UserData)([/\\]|$)' -or [IO.Path]::IsPathRooted($prop.Name)){throw 'Unexpected program file'}
    $p=Assert-WfGeneratedPath (Join-Path $archive $prop.Name) (Join-Path $lab 'Builds')
    $hash=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()
    if($hash -ne $prop.Value){throw ('Retired candidate changed: '+$p)}
    $rows+=@{path=$p;sha256=$hash;bytes=(Get-Item -LiteralPath $p).Length;role='retired-pre-P1-candidate'}
}
$duplicateRoot=Assert-WfGeneratedPath (Join-Path $native.folder 'host-rollback') $e -Tree
foreach($file in Get-ChildItem -LiteralPath $duplicateRoot -File){
    $retained=Join-Path $keep $file.Name
    if(!(Test-Path -LiteralPath $retained)){continue}
    $hash=(Get-FileHash -LiteralPath $file.FullName).Hash.ToLowerInvariant()
    if($hash -ne (Get-FileHash -LiteralPath $retained).Hash.ToLowerInvariant()){continue}
    $matches=@($proof.binaries.PSObject.Properties|Where-Object {([IO.Path]::GetFileName($_.Name)) -eq $file.Name -and $_.Value -eq $hash})
    if($matches.Count -ne 1){throw 'Duplicate backup not covered by restoration evidence'}
    $rows+=@{path=$file.FullName;sha256=$hash;bytes=$file.Length;role='identical-retained-native-backup';retained=$retained}
}
$plan=Join-Path $e 'cleanup-plan.json'
if($Action -eq 'Plan'){
    if(Test-Path -LiteralPath $plan){throw 'Inspect existing plan before repeating'}
    @{task='MAIN437';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;preserve='Current437-r1, valid435 rollback, source, frozen art, Unity, all saves, unique evidence, hot caches and all unlisted files'}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
    $p=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
    if($p.files.Count -ne $rows.Count){throw 'Inventory changed'}
    foreach($row in $rows){
        if(@($p.files|Where-Object {$_.path -eq $row.path -and $_.sha256 -eq $row.sha256 -and $_.bytes -eq $row.bytes}).Count -ne 1){throw 'Cleanup plan changed'}
    }
    foreach($row in $rows){$safe=Assert-WfGeneratedPath $row.path $lab;Remove-Item -LiteralPath $safe -Force}
    @{task='MAIN437';files=$rows;bytes=$p.bytes;personalSaveAccessed=$false}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $e 'cleanup.json') -Encoding utf8NoBOM
}
@{action=$Action;files=$rows.Count;bytes=($rows|Measure-Object bytes -Sum).Sum}|ConvertTo-Json -Compress
