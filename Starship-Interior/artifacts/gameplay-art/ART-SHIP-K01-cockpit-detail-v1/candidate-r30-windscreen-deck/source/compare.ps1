# Side-by-side R29 / R30 sheets from the package renders (System.Drawing, no window).
param([string]$Package = (Split-Path $PSScriptRoot -Parent))
Add-Type -AssemblyName System.Drawing
$out = Join-Path $Package 'renders\compare'
New-Item -ItemType Directory -Force $out | Out-Null
$titles = @{ pilot = '正座'; whole = '站姿进舱'; rear = '回头'; feet = '低头'; windscreen = '风挡上框'; 'deck-aft' = '后甲板' }
$font = New-Object System.Drawing.Font('Microsoft YaHei', 22)
$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$quality = New-Object System.Drawing.Imaging.EncoderParameters(1)
$quality.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]90)
foreach ($name in $titles.Keys) {
    $before = Join-Path $Package "renders\r29-before\$name.png"
    $after = Join-Path $Package "renders\r30-after\$name.png"
    if (-not ((Test-Path $before) -and (Test-Path $after))) { continue }
    $left = [System.Drawing.Image]::FromFile($before); $right = [System.Drawing.Image]::FromFile($after)
    $bar = 56
    $sheet = New-Object System.Drawing.Bitmap(($left.Width + $right.Width + 8), ($left.Height + $bar))
    $g = [System.Drawing.Graphics]::FromImage($sheet)
    $g.Clear([System.Drawing.Color]::FromArgb(24, 26, 28))
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias
    $g.DrawImage($left, 0, $bar, $left.Width, $left.Height)
    $g.DrawImage($right, $left.Width + 8, $bar, $right.Width, $right.Height)
    $g.DrawString("R29 改前 · $($titles[$name]) · 作者 CPU 离线预览", $font, [System.Drawing.Brushes]::Gainsboro, 16, 10)
    $g.DrawString("R30 改后 · $($titles[$name]) · 作者 CPU 离线预览", $font, [System.Drawing.Brushes]::Gainsboro, ($left.Width + 24), 10)
    $g.Dispose(); $left.Dispose(); $right.Dispose()
    $sheet.Save((Join-Path $out "$name-r29-r30.jpg"), $codec, $quality); $sheet.Dispose()
    "sheet $name"
}
