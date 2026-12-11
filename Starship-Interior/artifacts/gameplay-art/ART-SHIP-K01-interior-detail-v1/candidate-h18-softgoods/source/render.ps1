# Author previews, one Blender run per image, each run yielding to a running client (go.ps1).
# Frames already recorded in frames.json with a matching hash are kept.
param([int]$Width = 1920, [int]$Height = 1080, [int]$Samples = 64)
$package = Split-Path $PSScriptRoot -Parent
$plan = @(
    @{ mode = 'after';  out = 'renders'; views = @('berth', 'pillow', 'port-wall', 'from-hold', 'foot-corner', 'aisle-edge', 'pillow-mouth', 'head-sheet', 'binding-close'); extra = @() },
    @{ mode = 'before'; out = 'renders'; views = @('berth', 'pillow', 'port-wall', 'from-hold', 'foot-corner', 'pillow-mouth'); extra = @() },
    @{ mode = 'clay';   out = 'renders'; views = @('berth', 'pillow', 'foot-corner', 'pillow-mouth', 'head-sheet'); extra = @() },
    @{ mode = 'after';  out = 'renders\sheet-in-twill'; views = @('pillow'); extra = @('sheet=Twill1036') }
)
foreach ($set in $plan) {
    foreach ($view in $set.views) {
        $log = "photo-$($set.out -replace '\\', '-')-$($set.mode)-$view"
        $rest = @($package, (Join-Path $package 'cameras.json'), (Join-Path $package $set.out), "$Width", "$Height", "$Samples", $set.mode, $view) + $set.extra
        $result = & (Join-Path $PSScriptRoot 'go.ps1') -Script (Join-Path $PSScriptRoot 'h18_photo.py') -Log $log -Rest $rest
        Write-Output "$($set.out) $($set.mode) $view :: $($result -replace '->.*', '')"
    }
}
