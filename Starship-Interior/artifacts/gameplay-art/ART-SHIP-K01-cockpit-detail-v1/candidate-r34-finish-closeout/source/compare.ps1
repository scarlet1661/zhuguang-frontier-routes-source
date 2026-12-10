# Side-by-side R33 / R34 sheets from the package renders (System.Drawing, no window). Save as UTF-8 with BOM.
param([string]$Package = (Split-Path $PSScriptRoot -Parent))
Add-Type -AssemblyName System.Drawing
$out = Join-Path $Package 'renders\compare'
New-Item -ItemType Directory -Force $out | Out-Null
$titles = [ordered]@{ pilot = '正座'; whole = '站姿进舱'; rear = '回头'; feet = '低头'; windscreen = '风挡上框'; 'deck-aft' = '后甲板'; visor = '遮阳板'; 'visor-edge' = '遮阳板板面与包边'; compass = '罗盘与自差卡'; lamp = '地图灯'; cover = '检修盖'; 'strip-low' = '压条截面（低角度）'; 'fascia-port' = '左舷托台下立面'; 'fascia-starboard' = '右舷托台下立面'; 'footwell-wall' = '脚舱后壁'; card = '自差卡近景'; 'lamp-close' = '地图灯透镜近景'; overhead = '舱顶（沿用机位）'; wall = '右舷侧壁（沿用机位）'; 'door-low' = '门边低位（沿用机位）'; 'overhead-seat' = '舱顶·正座抬头'; 'overhead-entry' = '舱顶·进舱抬头'; 'rear-port' = '后隔框·左舷门边'; 'rear-starboard' = '后隔框·右舷门边'; 'wall-starboard' = '右舷侧壁中段'; 'deck-tread' = '甲板踏区'; 'axe-close' = '应急斧近景' }
$font = New-Object System.Drawing.Font('Microsoft YaHei', 22)
$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$quality = New-Object System.Drawing.Imaging.EncoderParameters(1)
$quality.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]90)
foreach ($name in $titles.Keys) {
    $before = Join-Path $Package "renders\r33-before\$name.png"
    $after = Join-Path $Package "renders\r34-after\$name.png"
    if (-not ((Test-Path $before) -and (Test-Path $after))) { "missing $name"; continue }
    $left = [System.Drawing.Image]::FromFile($before); $right = [System.Drawing.Image]::FromFile($after)
    $bar = 56
    $sheet = New-Object System.Drawing.Bitmap(($left.Width + $right.Width + 8), ($left.Height + $bar))
    $g = [System.Drawing.Graphics]::FromImage($sheet)
    $g.Clear([System.Drawing.Color]::FromArgb(24, 26, 28))
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias
    $g.DrawImage($left, 0, $bar, $left.Width, $left.Height)
    $g.DrawImage($right, $left.Width + 8, $bar, $right.Width, $right.Height)
    $g.DrawString("R33 改前 · $($titles[$name]) · 作者 CPU 离线预览", $font, [System.Drawing.Brushes]::Gainsboro, 16, 10)
    $g.DrawString("R34 改后 · $($titles[$name]) · 作者 CPU 离线预览", $font, [System.Drawing.Brushes]::Gainsboro, ($left.Width + 24), 10)
    $g.Dispose(); $left.Dispose(); $right.Dispose()
    $sheet.Save((Join-Path $out "$name-r33-r34.jpg"), $codec, $quality); $sheet.Dispose()
    "sheet $name"
}
