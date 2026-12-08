param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Relay435'
$installed=Get-Content -LiteralPath (Join-Path $e 'normal-r2/installed.json') -Raw|ConvertFrom-Json
if(!$installed.installed -or $installed.version -ne 435){throw 'Accepted desktop release required before retiring failed capture candidate'}
$old=Get-Content -LiteralPath (Join-Path $e 'normal-r1/static.json') -Raw|ConvertFrom-Json
$archive=Join-Path $lab 'Builds/Wayfarer-Playable-435-r1/Windows'
if([IO.Path]::GetFullPath($archive) -ne (Join-Path $lab 'Builds/Wayfarer-Playable-435-r1/Windows')){throw 'Wrong retired candidate'}
Assert-WfHostIdle @($archive)
$rows=@()
foreach($prop in $old.hashes.PSObject.Properties){
    if($prop.Name -match '(^|[/\\])(PlayerData|Saved|UserData)([/\\]|$)' -or [IO.Path]::IsPathRooted($prop.Name)){throw 'Unexpected program inventory'}
    $p=Assert-WfGeneratedPath (Join-Path $archive $prop.Name) (Join-Path $lab 'Builds')
    $hash=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()
    if($hash -ne $prop.Value){throw ('Retired candidate changed; preserve '+$p)}
    $rows+=@{path=$p;sha256=$hash;bytes=(Get-Item -LiteralPath $p).Length}
}
$plan=Join-Path $e 'cleanup-final-plan.json'
if($Action -eq 'Plan'){
    if(Test-Path -LiteralPath $plan){throw 'Inspect existing cleanup plan'}
    @{task='MAIN435';role='Retired normal-r1 program files only';files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;
      preserve='MAIN434 valid rollback, new435 current package, all captures/logs/receipts, hot cache, sources, frozen art and every unlisted file. No save directories enumerated.'}|
        ConvertTo-Json -Depth 5|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
    $p=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
    if($p.files.Count -ne $rows.Count){throw 'Inventory changed'}
    foreach($row in $rows){
        $match=@($p.files|Where-Object {$_.path -eq $row.path -and $_.sha256 -eq $row.sha256 -and $_.bytes -eq $row.bytes})
        if($match.Count -ne 1){throw 'Cleanup inventory changed'}
    }
    foreach($row in $rows){$safe=Assert-WfGeneratedPath $row.path (Join-Path $lab 'Builds');Remove-Item -LiteralPath $safe -Force}
    @{task='MAIN435';files=$rows;bytes=$p.bytes;personalSaveAccessed=$false}|ConvertTo-Json -Depth 5|
        Set-Content -LiteralPath (Join-Path $e 'cleanup-final.json') -Encoding utf8NoBOM
}
@{action=$Action;files=$rows.Count;bytes=($rows|Measure-Object bytes -Sum).Sum}|ConvertTo-Json -Compress
