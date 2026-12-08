#requires -Version 7.0
param([switch]$Restore)
$ErrorActionPreference='Stop'
$lab=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$artScript=[IO.Path]::GetFullPath((Join-Path $lab '../Starship-Interior/artifacts/gameplay-art/ART-FLIGHT-02-cockpit-motion-v1/source/fm_chase_bl.py'))
$exe=[IO.Path]::GetFullPath('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
$dir=Join-Path $lab 'Automation/Evidence/BlenderBudget289'
function Measure-Render($p) {
    $result=@()
    for($i=0;$i -lt 5 -and !$p.HasExited;$i++){
        $cpu=$p.TotalProcessorTime.TotalSeconds
        $t=[Diagnostics.Stopwatch]::StartNew()
        Start-Sleep -Milliseconds 600
        if($p.HasExited){break}
        $p.Refresh()
        $result+=[Math]::Round(100*($p.TotalProcessorTime.TotalSeconds-$cpu)/($t.Elapsed.TotalSeconds*[Environment]::ProcessorCount),2)
    }
    return $result
}
$rows=@(Get-CimInstance Win32_Process -Filter "Name='blender.exe'"|Where-Object {
    $_.ExecutablePath -eq $exe -and $_.CommandLine.Replace('/','\').Contains($artScript,[StringComparison]::OrdinalIgnoreCase) -and
    $_.CommandLine -match '(?:^|\s)(?:-b|--background)(?:\s|$)' -and $_.CommandLine -notmatch '(?:^|\s)(?:-t|--threads)\s+\d+'
})
foreach($row in $rows){
    $p=Get-Process -Id $row.ProcessId -ErrorAction SilentlyContinue
    if(!$p){continue}
    try {
        $null=$p.Handle
        if($p.HasExited -or $p.MainWindowHandle -ne 0 -or $p.Path -ne $exe -or [Math]::Abs(($p.StartTime-$row.CreationDate).TotalSeconds) -gt .01){continue}
        $ticks=$p.StartTime.ToUniversalTime().Ticks
        $record=Join-Path $dir ("live-{0}-{1}.json" -f $p.Id,$ticks)
        if($Restore){
            if(!(Test-Path -LiteralPath $record)){continue}
            $prior=Get-Content -LiteralPath $record -Raw|ConvertFrom-Json
            if($prior.pid -eq $p.Id -and $prior.startUtcTicks -eq $ticks -and $p.ProcessorAffinity.ToInt64() -eq $prior.limitedMask){
                $p.ProcessorAffinity=[IntPtr][long]$prior.originalMask
                Write-Output "Restored original processor mask for $($p.Id)."
            }
            continue
        }
        if(Test-Path -LiteralPath $record){continue}
        [long]$mask=$p.ProcessorAffinity.ToInt64()
        [long]$limit=0;$count=0
        for($bit=[Math]::Min(62,[Environment]::ProcessorCount-1);$bit -ge 0 -and $count -lt 4;$bit--){
            [long]$cpu=[long]1 -shl $bit
            if($mask -band $cpu){$limit=$limit -bor $cpu;$count++}
        }
        if(!$limit -or $limit -eq $mask){continue}
        $stats=@{pid=$p.Id;startUtcTicks=$ticks;script=$artScript;logicalCPUs=[Environment]::ProcessorCount;originalMask=$mask;limitedMask=$limit;beforePercent=@(Measure-Render $p);afterPercent=@();applied=$false}
        if($p.HasExited){continue}
        $stats|ConvertTo-Json|Set-Content -LiteralPath $record -Encoding utf8
        $p.ProcessorAffinity=[IntPtr]$limit
        $stats.applied=$p.ProcessorAffinity.ToInt64() -eq $limit
        $stats.afterPercent=@(Measure-Render $p)
        $stats|ConvertTo-Json|Set-Content -LiteralPath $record -Encoding utf8
        $stats|ConvertTo-Json -Compress
    }finally{$p.Dispose()}
}
