# Author previews, one Blender run per image, each run yielding to a running client (go.ps1).
# Frames already recorded in frames.json with a matching hash are kept.
param([int]$Width = 1600, [int]$Height = 900, [int]$Samples = 48, [string]$Out = 'renders')
$package = Split-Path $PSScriptRoot -Parent
$plan = @(
    @{ mode = 'after';  views = @('galley', 'galley-half-open', 'upper-open', 'upper-left-hinge', 'locker-hinge', 'oven-open', 'worktop-seam', 'controls') },
    @{ mode = 'before'; views = @('galley', 'galley-half-open', 'upper-open', 'upper-left-hinge', 'locker-hinge', 'oven-open', 'worktop-seam', 'controls') },
    @{ mode = 'mark';   views = @('galley-half-open', 'upper-open', 'upper-left-hinge', 'locker-hinge', 'oven-open', 'worktop-seam') }
)
foreach ($set in $plan) {
    foreach ($view in $set.views) {
        $rest = @($package, (Join-Path $package 'cameras.json'), (Join-Path $package $Out), "$Width", "$Height", "$Samples", $set.mode, $view)
        $result = & (Join-Path $PSScriptRoot 'go.ps1') -Script (Join-Path $PSScriptRoot 'h21_photo.py') -Log "photo-$($set.mode)-$view" -Rest $rest
        Write-Output "$($set.mode) $view :: $($result -replace '->.*', '')"
    }
}