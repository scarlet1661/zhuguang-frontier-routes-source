# Retire only the known program files of this turn's failed test package.
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$out=Join-Path $lab 'Automation/Evidence/World279-20261101'
$old=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/World279-test-20261031-182805-0c5b8b53/Windows'))
$replacement=[IO.Path]::GetFullPath((Join-Path $lab 'Builds/World279-test-20261031-182805-0c5b8b53-r2/Windows'))
$record=Get-Content -LiteralPath (Join-Path $out 'revision1/static.json') -Raw|ConvertFrom-Json
$new=Get-Content -LiteralPath (Join-Path $out 'static.json') -Raw|ConvertFrom-Json
$failed=Get-Content -LiteralPath (Join-Path $out 'scene/star279-first.json') -Raw|ConvertFrom-Json
$passed=Get-Content -LiteralPath (Join-Path $out 'scene-r2/star279-reload.json') -Raw|ConvertFrom-Json
if($record.root -ne $old -or $new.root -ne $replacement -or !$record.testOnly -or !$new.testOnly -or !$passed.passed -or $failed.passed){throw 'Unexpected receipt'}
foreach($p in @(Get-CimInstance Win32_Process)){
    foreach($value in @($p.ExecutablePath,$p.CommandLine)){
        if($value -and $value.IndexOf($old,[StringComparison]::OrdinalIgnoreCase) -ge 0){throw 'Failed candidate is in use'}
    }
}
$files=@()
foreach($entry in $record.hashes.PSObject.Properties){
    if($entry.Name -match '(^|/)(PlayerData|Saved|Automation|\.\.)(/|$)'){throw 'Invalid program whitelist'}
    $file=[IO.Path]::GetFullPath((Join-Path $old $entry.Name))
    if(!$file.StartsWith($old+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Outside named candidate'}
    for($p=$file;$p -ne $lab;$p=[IO.Path]::GetDirectoryName($p)){
        if((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Linked source'}
    }
    if((Get-FileHash -LiteralPath $file).Hash -ne $entry.Value){throw 'Original file changed'}
    $files+=Get-Item -LiteralPath $file
}
if($files.Count -ne 30){throw 'Program whitelist changed'}
[long]$size=($files | Measure-Object Length -Sum).Sum
foreach($f in $files){Remove-Item -LiteralPath $f.FullName -Force}
@{root=$old;files=$files.Count;bytes=$size;failedEvidenceRetained=$true}|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $out 'retired-r1.json') -Encoding utf8
Write-Output ("Retired verified failed test program: {0:N1} MiB" -f ($size/1MB))
