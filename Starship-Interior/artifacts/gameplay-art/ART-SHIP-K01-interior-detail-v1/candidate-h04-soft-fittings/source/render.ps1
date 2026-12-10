# One Blender run per picture; each run waits while a client or Unreal process holds the machine.
param([string[]]$Views = @(), [string[]]$Modes = @('after','clay','before'), [int]$Width = 1920, [int]$Height = 1080,
      [int]$Samples = 96, [string]$Out = 'renders')
$package = Split-Path $PSScriptRoot -Parent
$table = Join-Path $package 'cameras.json'
if (-not $Views.Count) { $Views = ((Get-Content $table -Raw -Encoding UTF8 | ConvertFrom-Json).frames.PSObject.Properties.Name) }
$record = Join-Path $package 'logs\render.log'
foreach ($view in $Views) {
    foreach ($mode in $Modes) {
        $result = & (Join-Path $PSScriptRoot 'go.ps1') -Blend (Join-Path $package 'K01-HAB-H04.blend') -Script (Join-Path $PSScriptRoot 'h04_photo.py') `
            -Log 'render-frame' -MaxWaits 440 -Rest @($table, (Join-Path $package $Out), "$Width", "$Height", "$Samples", $mode, $view)
        $made = Test-Path (Join-Path $package "$Out\$mode\$view.png")
        Add-Content -Path $record -Encoding utf8 -Value ("{0} {1} {2} {3}x{4} {5}spp made={6} {7}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $mode, $view, $Width, $Height, $Samples, $made, ("$result" -replace ' -> .*',''))
    }
}
Write-Output 'RENDER LOOP DONE'
