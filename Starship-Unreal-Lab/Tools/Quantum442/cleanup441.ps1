param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Quantum441'
$installedPath=Join-Path $e 'normal-r4/installed.json'
if(Test-Path -LiteralPath $installedPath){
    $installed=Get-Content -LiteralPath $installedPath -Raw|ConvertFrom-Json
    if(!$installed.installed -or $installed.version -ne 441){throw 'Unexpected installed release'}
}else{
    $prior=Get-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/Specialization437/desktop-installation.json') -Raw|ConvertFrom-Json
    if((Get-FileHash -LiteralPath $prior.executable).Hash.ToLowerInvariant() -ne $prior.executableSha256){throw 'Valid desktop 437 no longer matches'}
    $candidate=Get-Content -LiteralPath (Join-Path $e 'normal-r4/static.json') -Raw|ConvertFrom-Json
    $identity=Get-Content -LiteralPath (Join-Path $e 'normal-r4/plan.json') -Raw|ConvertFrom-Json
    if((Get-FileHash -LiteralPath $candidate.exe).Hash.ToLowerInvariant() -ne $identity.normalExecutableSHA){throw 'Replacement candidate no longer matches'}
}
$rows=@()
foreach($revision in @('r1','r2','r3')){
    $old=Get-Content -LiteralPath (Join-Path $e "normal-$revision/static.json") -Raw|ConvertFrom-Json
    $relative=if($revision -eq 'r1'){'Builds/Wayfarer-Playable-441/Windows'}else{"Builds/Wayfarer-Playable-441-$revision/Windows"}
    $archive=Join-Path $lab $relative
    Assert-WfHostIdle @($archive)
    foreach($prop in $old.hashes.PSObject.Properties){
        if($prop.Name -match '(^|[/\\])(PlayerData|Saved|UserData)([/\\]|$)' -or [IO.Path]::IsPathRooted($prop.Name)){throw 'Unexpected program file'}
        $p=Assert-WfGeneratedPath (Join-Path $archive $prop.Name) (Join-Path $lab 'Builds')
        $hash=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()
        if($hash -ne $prop.Value){throw ('Retired candidate changed: '+$p)}
        $rows+=@{path=$p;sha256=$hash;bytes=(Get-Item -LiteralPath $p).Length;role='rejected-ordinary-candidate-program'}
    }
}
$plan=Join-Path $e 'cleanup441-plan.json'
if($Action -eq 'Plan'){
    if(Test-Path -LiteralPath $plan){throw 'Inspect existing plan before repeating'}
    @{task='MAIN441';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;preserve='Current441-r4, valid437 rollback, sources, frozen art, Unity, all saves, unique rejected images and build evidence, hot caches, all unlisted files'}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
    $p=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
    if($p.files.Count -ne $rows.Count){throw 'Inventory changed'}
    foreach($row in $rows){if(@($p.files|Where-Object {$_.path -eq $row.path -and $_.sha256 -eq $row.sha256 -and $_.bytes -eq $row.bytes}).Count -ne 1){throw 'Cleanup plan changed'}}
    foreach($row in $rows){$safe=Assert-WfGeneratedPath $row.path $lab;Remove-Item -LiteralPath $safe -Force}
    @{task='MAIN441';files=$rows;bytes=$p.bytes;personalSaveAccessed=$false}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $e 'cleanup441.json') -Encoding utf8NoBOM
}
@{action=$Action;files=$rows.Count;bytes=($rows|Measure-Object bytes -Sum).Sum}|ConvertTo-Json -Compress
