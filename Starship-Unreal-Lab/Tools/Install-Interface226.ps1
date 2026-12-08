#requires -Version 7.0
[CmdletBinding()]param()
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$out=Join-Path $lab 'Automation/Evidence/Interface226-20261029'
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
if(([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Ordinary user only'}
$visual=Get-Content -LiteralPath (Join-Path $out 'visual-review.json') -Raw|ConvertFrom-Json
$cpu=Get-Content -LiteralPath (Join-Path $out 'cpu-review.json') -Raw|ConvertFrom-Json
if(!$visual.passed -or $visual.task -ne 'MAIN226' -or !$cpu.passed){throw 'MAIN226 CPU and actual visual approval required'}
$run=Join-Path $out $cpu.runName
$state=Get-Content -LiteralPath (Join-Path $run 'status.json') -Raw|ConvertFrom-Json
if(!$state.passed -or !$state.productionUnchanged -or $state.pid -or $state.task -ne 'MAIN226'){throw 'Completed protected fixed CPU result required'}
$shipping=Get-Content -LiteralPath (Join-Path $visual.run 'status.json') -Raw|ConvertFrom-Json
if(!$shipping.passed -or $shipping.scope -ne 'fixed-shipping-interface-24-25' -or $shipping.executableSha256 -ne $visual.executableSha256){throw 'Matching actual client result required'}
$target=Join-Path $lab 'Content/Wayfarer/Runtime/Interface225'
if(Test-Path -LiteralPath $target){throw 'Never overwrite existing UI assets'}
$assets=Get-Content -LiteralPath (Join-Path $run 'ui-assets.json') -Raw|ConvertFrom-Json
if(@($assets.PSObject.Properties).Count -ne 7){throw 'Exactly seven accepted UI assets required'}
$signs=Get-Content -LiteralPath (Join-Path $run 'sign-assets.json') -Raw|ConvertFrom-Json
$native=Get-Content -LiteralPath (Join-Path $lab 'Automation/Evidence/Interface227-20261029/native-review.json') -Raw|ConvertFrom-Json
$before=Get-Content -LiteralPath (Join-Path $run 'production-before.json') -Raw|ConvertFrom-Json
if(@($signs.PSObject.Properties).Count -ne 23 -or !$native.passed -or !$visual.signsApproved){throw 'All 23 native and real-view signs must be approved'}
$signBackup=Join-Path $out 'signs-before-install'
if(Test-Path -LiteralPath $signBackup){throw 'Existing sign backup must be inspected'}
$sourceRoot=[IO.Path]::GetFullPath($state.host)
if(!$sourceRoot.StartsWith([IO.Path]::GetFullPath((Join-Path $env:TEMP 'WayfarerRuntimeBuild'))+'\')){throw 'Wrong source host'}
$stage=Join-Path $lab 'Automation/Staging/main226-interface'
if(Test-Path -LiteralPath $stage){throw 'Existing staging must be inspected'}
foreach($row in $assets.PSObject.Properties){
    if(!$row.Name.StartsWith('Content/Wayfarer/Runtime/Interface225/') -or !$row.Name.EndsWith('.uasset') -or $row.Name.Contains('..')){throw 'Asset outside fixed UI set'}
    if((Get-FileHash -LiteralPath (Join-Path $sourceRoot $row.Name)).Hash -ne $row.Value){throw 'Native UI input changed'}
}
foreach($row in $signs.PSObject.Properties){
    if($row.Name -notmatch '^Content/Wayfarer/Runtime/FreightArt132/Signs/SIGN_[A-Za-z0-9_]+\.uasset$'){throw 'Outside fixed sign set'}
    if((Get-FileHash -LiteralPath (Join-Path $sourceRoot $row.Name)).Hash -ne $row.Value){throw 'Reviewed sign input changed'}
    $original=$before.PSObject.Properties[$row.Name]
    $destination=Join-Path $lab $row.Name
    if($original){if(!(Test-Path -LiteralPath $destination) -or (Get-FileHash -LiteralPath $destination).Hash -ne $original.Value){throw 'Original sign changed since CPU verification'}}
    elseif(Test-Path -LiteralPath $destination){throw 'New sign path now occupied'}
}
$lease=[IO.File]::Open((Join-Path $lab 'Automation/headless.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
try{
    if(@(Get-Process|Where-Object {$_.ProcessName -in @('UnrealEditor','UnrealEditor-Cmd')}).Count){throw 'Editor running; preserve project'}
    New-Item -ItemType Directory -Path $signBackup|Out-Null
    $signOriginals=@{}
    foreach($row in $signs.PSObject.Properties){
        $destination=Join-Path $lab $row.Name
        if(Test-Path -LiteralPath $destination){
            $backupPath=Join-Path $signBackup $row.Name
            New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($backupPath)) -Force|Out-Null
            Copy-Item -LiteralPath $destination -Destination $backupPath
            $signOriginals[$row.Name]=(Get-FileHash -LiteralPath $backupPath).Hash
        }else{$signOriginals[$row.Name]=$null}
    }
    $signOriginals|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $signBackup 'manifest.json') -Encoding utf8NoBOM
    foreach($row in $assets.PSObject.Properties){
        $relative=$row.Name.Substring('Content/Wayfarer/Runtime/Interface225/'.Length)
        $destination=Join-Path $stage $relative
        New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($destination)) -Force|Out-Null
        Copy-Item -LiteralPath (Join-Path $sourceRoot $row.Name) -Destination $destination
        if((Get-FileHash -LiteralPath $destination).Hash -ne $row.Value){throw 'Staged UI mismatch'}
    }
    Move-Item -LiteralPath $stage -Destination $target
    foreach($row in $signs.PSObject.Properties){
        $destination=Join-Path $lab $row.Name
        Copy-Item -LiteralPath (Join-Path $sourceRoot $row.Name) -Destination $destination -Force
        if((Get-FileHash -LiteralPath $destination).Hash -ne $row.Value){throw 'Installed sign mismatch; preserve backup for recovery'}
    }
}finally{$lease.Dispose()}
$old=Join-Path $lab 'Automation/Evidence/runtime-candidate.json'
Copy-Item -LiteralPath $old -Destination (Join-Path $out 'runtime-candidate-before-install.json')
& (Join-Path $PSScriptRoot 'Install-RuntimeCandidate.ps1') -BuildStatus ('Automation/Evidence/Interface226-20261029/'+$cpu.runName+'/build-status.json')
$candidate=Get-Content -LiteralPath $old -Raw|ConvertFrom-Json
@{task='MAIN226';installed=$true;assetCount=7;assets=$assets;signAssetCount=23;signAssets=$signs;signBackup=$signBackup;runtime=$candidate;personalSaveAccessed=$false;rollback='Editor closed: restore backed-up runtime binaries and sign assets only when current hashes match this receipt; remove matching newly introduced assets. Never restore campaign data.'}|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $out 'installed.json') -Encoding utf8NoBOM
Write-Output 'MAIN226 reviewed UI assets and runtime installed; campaign data not accessed.'
