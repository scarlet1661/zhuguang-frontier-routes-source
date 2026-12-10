# All four picture sets of the C01 package, one after the other (CPU, 1600x900, 64 samples). Finished frames are kept.
param([string]$Package = (Split-Path $PSScriptRoot -Parent), [int]$Width = 1600, [int]$Height = 900, [int]$Samples = 64)
$go = Join-Path $PSScriptRoot 'go.ps1'
$sets = @(@('before', 'K01-HOLD-BASE.blend'), @('after', 'K01-HOLD-C01.blend'), @('loaded-before', 'K01-HOLD-C01.blend'), @('loaded-after', 'K01-HOLD-C01.blend'))
foreach ($set in $sets) {
    & $go -Blend (Join-Path $Package $set[1]) -Script (Join-Path $PSScriptRoot 'c01_photo.py') -Log ("render-" + $set[0]) `
        -Rest (Join-Path $Package 'cameras.json'), (Join-Path $Package 'renders'), "$Width", "$Height", "$Samples", $set[0] -MaxWaits 240
}
'RENDER ALL DONE'