# Before / after sheets with the changes circled on the after frame (positions and wording from renders\marks.json,
# written by c01_marks.py). Empty frames: renders\before + renders\after; drawn-load frames: renders\loaded-before +
# renders\loaded-after. System.Drawing, no window.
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
    $drawn = $entry.Value.load -eq 'drawn'
    $folders = if ($drawn) { @('loaded-before', 'loaded-after') } else { @('before', 'after') }
    $before = Join-Path $Package "renders\$($folders[0])\$name.png"
    $after = Join-Path $Package "renders\$($folders[1])\$name.png"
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
    if ($drawn) {
        $titleLeft = "改前（底本加货物替身）· $name · 作者 CPU 预览"
        $titleRight = "改后（再加固定件和随货系固件）· $name · 作者 CPU 预览"
        $noteLeft = '货箱和托盘是运行时生成的，清单里没有；图中的白箱、托盘和箱上的色带是作者按读到的尺寸摆的替身，不交付。装载状态：0 号位 8 箱，1 号位 6 箱，3 号位 4 箱。明暗是作者灯，以主开发回装后的实拍为准。'
    } else {
        $titleLeft = "改前（只有底本）· $name · 作者 CPU 预览"
        $titleRight = "改后（底本加 C01 固定件，空舱）· $name · 作者 CPU 预览"
        $noteLeft = '底本按 import-manifest.json 生成，不含运行时的货箱、托盘、货位牌和状态屏内容。客户端后来替换过的件在本包里只有避让盒。明暗是作者灯，以主开发回装后的实拍为准。'
    }
    $g.DrawString($titleLeft, $font, [System.Drawing.Brushes]::Gainsboro, 16, 8)
    $g.DrawString($titleRight, $font, [System.Drawing.Brushes]::Gainsboro, ($left.Width + $gap + 16), 8)
    $area = New-Object System.Drawing.RectangleF(($left.Width + $gap + 16), 52, ($right.Width - 32), 94)
    $g.DrawString("$($entry.Value.caption) 黄圈和圈旁文字是作者标注，不在模型上；改动多的机位只圈最大的 14 处。", $small, [System.Drawing.Brushes]::Khaki, $area)
    $note = New-Object System.Drawing.RectangleF(16, 52, ($left.Width - 32), 94)
    $g.DrawString($noteLeft, $small, [System.Drawing.Brushes]::Silver, $note)
    $ox = $left.Width + $gap; $oy = $bar
    $placed = @()
    # a frame that sees many changes gets its 14 largest circled; the sentence above still names every zone
    # (in the frames with cargo the crate-borne parts are circled first)
    $shown = @($entry.Value.marks | Sort-Object @{ Expression = { $drawn -and $_.zone -eq 'crate-borne securing' }; Descending = $true }, @{ Expression = { $_.rx * $_.ry }; Descending = $true } | Select-Object -First 14)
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