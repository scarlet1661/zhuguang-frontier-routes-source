param([switch]$Apply)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
. (Join-Path $lab 'Tools/Workflow/CleanupScope.ps1')
$evidence=Join-Path $lab 'Automation/Evidence/Orders357'
$planPath=Join-Path $evidence 'cleanup-plan.json'
$planHash=(Get-FileHash -LiteralPath $planPath -Algorithm SHA256).Hash
$plan=Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json
if($plan.task -ne 'MAIN357' -or $plan.scope -ne $lab){throw 'Wrong fixed cleanup plan'}
$builds=@('Wayfarer-Playable-357','Wayfarer-Playable-357-r2','Wayfarer-Playable-357-r3','Wayfarer-Playable-357-r4') | ForEach-Object {Join-Path $lab "Builds/$_"}
$verified=@()
foreach($a in $plan.actions){
    $path=Assert-WfGeneratedPath $a.path $lab
    if((Get-Item -LiteralPath $path).Length -ne $a.bytes){throw "Length changed: $path"}
    if($a.action -eq 'deduplicate-immutable-program'){
        $canonical=Assert-WfGeneratedPath $a.canonical $builds[3]
        if(!($builds[0..2] | Where-Object {$path.StartsWith($_+'\',[StringComparison]::OrdinalIgnoreCase)})){throw 'Unexpected old candidate'}
        if((Get-FileHash -LiteralPath $path).Hash -ne $a.sha256 -or (Get-FileHash -LiteralPath $canonical).Hash -ne $a.sha256){throw 'Immutable file changed'}
    }elseif($a.action -eq 'remove-redundant-browser-capture'){
        $null=Assert-WfGeneratedPath $path (Join-Path $evidence 'author356r1')
        if([IO.Path]::GetExtension($path) -ne '.png'){throw 'Only redundant browser PNG copies permitted'}
    }else{throw 'Unknown cleanup role'}
    $verified+=$a
}
if(!$Apply){[pscustomobject]@{planSHA256=$planHash;files=$verified.Count;bytes=($verified | Measure-Object bytes -Sum).Sum;apply=$false} | ConvertTo-Json;exit}
Assert-WfHostIdle $builds
$done=@()
foreach($a in $verified){
    if($a.action -eq 'deduplicate-immutable-program'){
        $tmp=$a.path+'.dedup357';$backup=$a.path+'.prior357'
        if((Test-Path -LiteralPath $tmp) -or (Test-Path -LiteralPath $backup)){throw 'Interrupted cleanup requires review'}
        $null=New-Item -ItemType HardLink -Path $tmp -Target $a.canonical
        try{
            [IO.File]::Replace($tmp,$a.path,$backup)
            if((Get-FileHash -LiteralPath $a.path).Hash -ne $a.sha256){throw 'Replaced file failed verification'}
            Remove-Item -LiteralPath $backup
        }catch{
            if(Test-Path -LiteralPath $backup){[IO.File]::Replace($backup,$a.path,$null)}
            if(Test-Path -LiteralPath $tmp){Remove-Item -LiteralPath $tmp}
            throw
        }
    }else{Remove-Item -LiteralPath $a.path}
    $done+=$a
}
[pscustomobject]@{task='MAIN357';planSHA256=$planHash;completed=$true;actions=$done;failedExecutablesRetained=$true;profilesRetained=$true;nativeScreenshotsRetained=$true;hotCachesUntouched=$true;personalSaveAccessed=$false} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $evidence 'cleanup-result.json') -Encoding utf8
Write-Output 'Fixed cleanup plan applied; all retained program contents verified.'
