# Closeout of ZG-K01-HAB-H01-CEILING-DOOR-DECK: the CPU frames the interrupted session never rendered.
# One Blender run per frame, so a client or Unreal process gets the machine between any two frames
# (run.ps1 refuses to start while one runs; go.ps1 then waits in 15 s steps). Nothing existing is rewritten:
# the 7 original pictures stay in renders\before; missing "before" frames go to renders\before-closeout,
# all "after" frames to renders\after. Same settings as the originals: 1920x1080, 128 samples, CPU.
param([string]$Package = (Split-Path $PSScriptRoot -Parent), [int]$MaxWaits = 440)
$go = Join-Path $PSScriptRoot 'go.ps1'
$photo = Join-Path $PSScriptRoot 'ship_photo.py'
$table = Join-Path $Package 'cameras.json'
$names = @((Get-Content $table -Raw -Encoding UTF8 | ConvertFrom-Json).frames.PSObject.Properties.Name)
$jobs = @()
foreach ($name in $names) { if (-not (Test-Path (Join-Path $Package "renders\before\$name.png"))) { $jobs += , @('K01-HAB-BASE.blend', 'before-closeout', $name) } }
foreach ($name in $names) { $jobs += , @('K01-HAB-H01.blend', 'after', $name) }
$combined = Join-Path $Package 'logs\closeout-render.log'
foreach ($job in $jobs) {
    $target = Join-Path $Package "renders\$($job[1])\$($job[2]).png"
    if (Test-Path $target) { continue }
    $result = & $go -Blend (Join-Path $Package $job[0]) -Script $photo -Log 'closeout-frame' -Rest $table, (Join-Path $Package "renders\$($job[1])"), '1920', '1080', '128', $job[2] -MaxWaits $MaxWaits
    $done = Test-Path $target
    Add-Content $combined -Encoding utf8 -Value ("{0:yyyy-MM-dd HH:mm:ss} {1} {2} rendered={3} {4}" -f (Get-Date), $job[1], $job[2], $done, ("$result" -replace ' -> .*$', ''))
    if (-not $done) { Add-Content $combined -Encoding utf8 -Value 'STOPPED: frame not written (client still running after the wait, or a render error; see logs\closeout-frame.err)'; break }
}
'CLOSEOUT RENDER PASS ENDED'