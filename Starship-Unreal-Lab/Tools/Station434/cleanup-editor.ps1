param([ValidateSet('Plan','Apply')][string]$Action='Plan')
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$e=Join-Path $lab 'Automation/Evidence/Station434'
$current=Get-Content -LiteralPath (Join-Path $e 'editor-installation.json') -Raw|ConvertFrom-Json
if(!$current.installed -or !$current.verified){throw 'Editor verification required'}
$build=Get-Content -LiteralPath $current.build -Raw|ConvertFrom-Json
Assert-WfHostIdle @($build.package)
$old=Assert-WfGeneratedPath (Join-Path $e 'editor/prior-431/Plugins/WayfarerRuntime/Binaries/Win64') $e -Tree
$kept=Assert-WfGeneratedPath (Join-Path $e 'editor-r1/prior-431/Plugins/WayfarerRuntime/Binaries/Win64') $e -Tree
$rows=@()
foreach($name in @('UnrealEditor-WayfarerRuntime.dll','UnrealEditor-WayfarerRuntime.pdb','UnrealEditor.modules')){
    $path=Assert-WfGeneratedPath (Join-Path $old $name) $e
    $keep=Join-Path $kept $name
    $hash=(Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant()
    if($hash -ne (Get-FileHash -LiteralPath $keep).Hash.ToLowerInvariant()){throw 'Rollback copies differ'}
    $rows+=@{path=$path;sha256=$hash;retained=$keep;bytes=(Get-Item -LiteralPath $path).Length}
}
$plan=Join-Path $e 'cleanup-editor-plan.json'
if($Action -eq 'Plan'){
    if(Test-Path -LiteralPath $plan){throw 'Plan already exists'}
    @{files=$rows;bytes=($rows|Measure-Object bytes -Sum).Sum;preserve='Full 431 rollback, failed logs/source and hot compiler cache'}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $plan -Encoding utf8NoBOM
}else{
    $p=Get-Content -LiteralPath $plan -Raw|ConvertFrom-Json
    if($p.files.Count -ne $rows.Count){throw 'Inventory changed'}
    foreach($row in $rows){
        $match=@($p.files|Where-Object {$_.path -eq $row.path -and $_.sha256 -eq $row.sha256 -and $_.bytes -eq $row.bytes})
        if($match.Count -ne 1){throw 'Plan changed'}
        Remove-Item -LiteralPath $row.path -Force
    }
    @{task='MAIN434';files=$rows;bytes=$p.bytes;personalSaveAccessed=$false}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $e 'cleanup-editor.json') -Encoding utf8NoBOM
}
@{action=$Action;files=$rows.Count;bytes=($rows|Measure-Object bytes -Sum).Sum}|ConvertTo-Json -Compress
