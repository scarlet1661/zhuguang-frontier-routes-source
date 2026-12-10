# Before / after sheets from renders\before and renders\after, with the changes circled on the after frame
# (positions and wording from renders\marks.json, written by h02_marks.py). System.Drawing, no window.
# Keep this file UTF-8 with BOM (Windows PowerShell 5.1 reads the Chinese literals otherwise as ANSI).
param([string]$Package = (Split-Path $PSScriptRoot -Parent))
Add-Type -AssemblyName System.Drawing
$out = Join-Path $Package 'renders\compare'
New-Item -ItemType Directory -Force $out | Out-Null
$marks = Get-Content (Join-Path $Package 'renders\marks.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$font = New-Object System.Drawing.Font('Microsoft YaHei', 22)
$small = New-Object System.Drawing.Font('Microsoft YaHei', 15)
$pen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 255, 196, 0), 3)
$back = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(190, 20, 22, 24))
$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$quality = New-Object System.Drawing.Imaging.EncoderParameters(1)
$quality.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]90)
foreach ($entry in $marks.frames.PSObject.Properties) {
    $name = $entry.Name
    $before = Join-Path $Package "renders\before\$name.png"
    $after = Join-Path $Package "renders\after\$name.png"
    if (-not ((Test-Path $before) -and (Test-Path $after))) { "missing $name"; continue }
    $left = [System.Drawing.Image]::FromFile($before); $right = [System.Drawing.Image]::FromFile($after)
    $bar = 150; $gap = 8
    $sheet = New-Object System.Drawing.Bitmap(($left.Width + $right.Width + $gap), ($left.Height + $bar))
    $g = [System.Drawing.Graphics]::FromImage($sheet)
    $g.Clear([System.Drawing.Color]::FromArgb(24, 26, 28))
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias
    $g.DrawImage($left, 0, $bar, $left.Width, $left.Height)
    $g.DrawImage($right, $left.Width + $gap, $bar, $right.Width, $right.Height)
    $g.DrawString("改前（只有底本）· $name · 作者 CPU 预览", $font, [System.Drawing.Brushes]::Gainsboro, 16, 8)
    $g.DrawString("改后（底本加 H02 新件）· $name · 作者 CPU 预览", $font, [System.Drawing.Brushes]::Gainsboro, ($left.Width + $gap + 16), 8)
    $area = New-Object System.Drawing.RectangleF(($left.Width + $gap + 16), 52, ($right.Width - 32), 94)
    $g.DrawString("$($entry.Value.caption) 黄圈和圈旁文字是作者标注，不在模型上；改动多的机位只圈最大的 14 处。", $small, [System.Drawing.Brushes]::Khaki, $area)
    $note = New-Object System.Drawing.RectangleF(16, 52, ($left.Width - 32), 94)
    $g.DrawString('底本按 import-manifest.json 生成。图中的厨房、铺位、餐区墙和柜体是清单里的旧件，客户端现在装的是之后替换的新件（本包没有它们的网格，只留了避让盒）；明暗是作者灯，以主开发回装后的实拍为准。', $small, [System.Drawing.Brushes]::Silver, $note)
    $ox = $left.Width + $gap; $oy = $bar
    $placed = @()
    # a frame that sees many changes gets its 14 largest circled; the sentence above still names every zone
    $shown = @($entry.Value.marks | Sort-Object { $_.rx * $_.ry } -Descending | Select-Object -First 14)
    foreach ($mark in $shown) {
        $rx = [Math]::Min($mark.rx, $right.Width / 2); $ry = [Math]::Min($mark.ry, $right.Height / 2)
        $g.DrawEllipse($pen, [single]($ox + $mark.cx - $rx), [single]($oy + $mark.cy - $ry), [single](2 * $rx), [single](2 * $ry))
        $size = $g.MeasureString($mark.label, $small)
        $tx = [Math]::Max($ox + 4, [Math]::Min($ox + $mark.cx - $size.Width / 2, $ox + $right.Width - $size.Width - 4))
        $ty = $oy + $mark.cy + $ry + 4
        if ($ty + $size.Height -gt $oy + $right.Height) { $ty = $oy + $mark.cy - $ry - $size.Height - 4 }
        if ($ty -lt $oy) { $ty = $oy + 4 }
        for ($try = 0; $try -lt 16; $try++) {          # keep labels from landing on each other
            $clash = $false
            foreach ($box in $placed) { if (($tx -lt $box[0] + $box[2]) -and ($tx + $size.Width -gt $box[0]) -and ($ty -lt $box[1] + $box[3]) -and ($ty + $size.Height -gt $box[1])) { $clash = $true } }
            if (-not $clash) { break }
            $ty += $size.Height + 2
            if ($ty + $size.Height -gt $oy + $right.Height) { $ty = $oy + 4 }
        }
        $placed += , @($tx, $ty, $size.Width, $size.Height)
        $g.FillRectangle($back, [single]$tx, [single]$ty, $size.Width, $size.Height)
        $g.DrawString($mark.label, $small, [System.Drawing.Brushes]::Gold, [single]$tx, [single]$ty)
    }
    $g.Dispose(); $left.Dispose(); $right.Dispose()
    $sheet.Save((Join-Path $out "$name-before-after.jpg"), $codec, $quality); $sheet.Dispose()
    "sheet $name $($shown.Count) of $(@($entry.Value.marks).Count)"
}
