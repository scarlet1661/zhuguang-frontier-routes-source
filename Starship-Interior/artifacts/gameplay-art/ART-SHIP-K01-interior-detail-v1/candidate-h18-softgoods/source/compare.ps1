# Side-by-side sheets at original pixel size (no scaling): every panel is the same pixel rectangle of a 1920x1080 frame.
# Client frames are read from the main developer's evidence folder and only cropped; they are not edited.
param([string]$Out = 'renders\compare')
Add-Type -AssemblyName System.Drawing
$package = Split-Path $PSScriptRoot -Parent
$lab = Join-Path (Split-Path (Split-Path (Split-Path (Split-Path (Split-Path $package -Parent) -Parent) -Parent) -Parent) -Parent) 'Starship-Unreal-Lab'
$client = Join-Path $lab 'Automation\Evidence\K01Interior1032\tour-M02R2-H08R3DHab14F-C02\haven\1080'
$target = Join-Path $package $Out
New-Item -ItemType Directory -Force $target | Out-Null
$sheets = @(
  @{ name = 'berth'; rect = @(20, 420, 1240, 640); panels = @(
       @{ file = (Join-Path $client 'berth.png'); label = '客户端实拍 berth（基线 Hab14F）' },
       @{ file = 'renders\before\berth.png'; label = '作者 CPU 预览 · 同机位 · 基线床品' },
       @{ file = 'renders\after\berth.png'; label = '作者 CPU 预览 · 同机位 · H18 床品' }) },
  @{ name = 'pillow'; rect = @(0, 520, 1240, 560); panels = @(
       @{ file = (Join-Path $client 'pillow.png'); label = '客户端实拍 pillow（基线 Hab14F）' },
       @{ file = 'renders\before\pillow.png'; label = '作者 CPU 预览 · 同机位 · 基线床品' },
       @{ file = 'renders\after\pillow.png'; label = '作者 CPU 预览 · 同机位 · H18 床品' }) },
  @{ name = 'port-wall'; rect = @(1000, 440, 900, 400); panels = @(
       @{ file = (Join-Path $client 'port-wall.png'); label = '客户端实拍 port-wall（基线）' },
       @{ file = 'renders\before\port-wall.png'; label = '作者 CPU 预览 · 同机位 · 基线床品' },
       @{ file = 'renders\after\port-wall.png'; label = '作者 CPU 预览 · 同机位 · H18 床品' }) },
  @{ name = 'from-hold'; rect = @(0, 540, 720, 400); panels = @(
       @{ file = (Join-Path $client 'from-hold.png'); label = '客户端实拍 from-hold（基线）' },
       @{ file = 'renders\before\from-hold.png'; label = '作者 CPU 预览 · 同机位 · 基线床品' },
       @{ file = 'renders\after\from-hold.png'; label = '作者 CPU 预览 · 同机位 · H18 床品' }) },
  @{ name = 'foot-corner'; rect = @(320, 100, 1280, 900); panels = @(
       @{ file = 'renders\before\foot-corner.png'; label = '作者 CPU 预览 · 床尾角 · 基线床品' },
       @{ file = 'renders\after\foot-corner.png'; label = '作者 CPU 预览 · 床尾角 · H18 床品' },
       @{ file = 'renders\clay\foot-corner.png'; label = '作者 CPU 预览 · 床尾角 · H18 灰模' }) },
  @{ name = 'pillow-mouth'; rect = @(320, 100, 1280, 800); panels = @(
       @{ file = 'renders\before\pillow-mouth.png'; label = '作者 CPU 预览 · 枕头近景 · 基线' },
       @{ file = 'renders\after\pillow-mouth.png'; label = '作者 CPU 预览 · 枕头近景 · H18' },
       @{ file = 'renders\clay\pillow-mouth.png'; label = '作者 CPU 预览 · 枕头近景 · H18 灰模' }) },
  @{ name = 'head-sheet'; rect = @(320, 100, 1280, 900); panels = @(
       @{ file = 'renders\after\head-sheet.png'; label = '作者 CPU 预览 · 床头角床单收褶 · H18' },
       @{ file = 'renders\clay\head-sheet.png'; label = '作者 CPU 预览 · 床头角床单收褶 · H18 灰模' }) },
  @{ name = 'duvet-edge'; rect = @(320, 100, 1280, 900); panels = @(
       @{ file = 'renders\after\aisle-edge.png'; label = '作者 CPU 预览 · 过道侧垂边 · H18' },
       @{ file = 'renders\after\binding-close.png'; label = '作者 CPU 预览 · 包边近景 · H18' }) },
  @{ name = 'sheet-finish'; rect = @(0, 520, 1240, 560); panels = @(
       @{ file = 'renders\after\pillow.png'; label = '作者 CPU 预览 · 床单用 Ivory1036（本包交付）' },
       @{ file = 'renders\sheet-in-twill\after\pillow.png'; label = '作者 CPU 预览 · 床单改用 Twill1036（仅对照，未交付）' }) }
)
$font = New-Object System.Drawing.Font('Microsoft YaHei', 15)
$small = New-Object System.Drawing.Font('Microsoft YaHei', 11)
$bar = 64
$record = @()
foreach ($sheet in $sheets) {
    $x, $y, $w, $h = $sheet.rect
    $count = $sheet.panels.Count
    $canvas = New-Object System.Drawing.Bitmap (($w + 6) * $count - 6), ($h + $bar)
    $graphics = [System.Drawing.Graphics]::FromImage($canvas)
    $graphics.Clear([System.Drawing.Color]::FromArgb(24, 26, 28))
    $graphics.TextRenderingHint = 'AntiAlias'
    $index = 0
    $inputs = @()
    foreach ($panel in $sheet.panels) {
        $path = if ([IO.Path]::IsPathRooted($panel.file)) { $panel.file } else { Join-Path $package $panel.file }
        $image = [System.Drawing.Bitmap]::FromFile($path)
        if ($image.Width -ne 1920 -or $image.Height -ne 1080) { throw "not 1920x1080: $path" }
        $left = ($w + 6) * $index
        $graphics.DrawImage($image, (New-Object System.Drawing.Rectangle $left, $bar, $w, $h), (New-Object System.Drawing.Rectangle $x, $y, $w, $h), [System.Drawing.GraphicsUnit]::Pixel)
        $graphics.DrawString($panel.label, $font, [System.Drawing.Brushes]::Gainsboro, [single]($left + 8), [single]6)
        $graphics.DrawString("原尺寸裁切 x$x y$y ${w}x$h，未缩放", $small, [System.Drawing.Brushes]::Gray, [single]($left + 8), [single]38)
        $image.Dispose()
        $inputs += [ordered]@{ file = ($panel.file -replace [regex]::Escape($lab), 'Starship-Unreal-Lab'); sha256 = (Get-FileHash $path -Algorithm SHA256).Hash.ToLower() }
        $index++
    }
    $file = Join-Path $target ($sheet.name + '-compare.png')
    $canvas.Save($file, [System.Drawing.Imaging.ImageFormat]::Png)
    $graphics.Dispose(); $canvas.Dispose()
    $record += [ordered]@{ sheet = ($Out + '\' + $sheet.name + '-compare.png').Replace('\', '/'); rect = $sheet.rect; panels = $inputs }
}
$json = $record | ConvertTo-Json -Depth 6
[IO.File]::WriteAllText((Join-Path $target 'sheets.json'), $json, (New-Object Text.UTF8Encoding($false)))
Write-Output "COMPARE DONE $($record.Count)"
