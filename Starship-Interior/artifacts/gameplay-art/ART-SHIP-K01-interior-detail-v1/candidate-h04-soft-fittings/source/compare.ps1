# Side-by-side sheets at original pixel size (no scaling): every panel is the same pixel rectangle of a 1920x1080 frame.
# Client frames are read from the main developer's evidence folder and only cropped; they are not edited.
param([string]$Out = 'renders\compare')
Add-Type -AssemblyName System.Drawing
$package = Split-Path $PSScriptRoot -Parent
$lab = Join-Path (Split-Path (Split-Path (Split-Path (Split-Path (Split-Path $package -Parent) -Parent) -Parent) -Parent) -Parent) 'Starship-Unreal-Lab'
$client = Join-Path $lab 'Automation\Evidence\K01Interior1030\fit2-M02R2-H03R2-C02\haven\1080'
$target = Join-Path $package $Out
New-Item -ItemType Directory -Force $target | Out-Null
$sheets = @(
  @{ name = 'towel-stance'; rect = @(660, 520, 520, 460); panels = @(
       @{ file = (Join-Path $client 'hab-80-port.png'); label = '客户端实拍 hab-80-port（H03R2，旧巾）' },
       @{ file = 'renders\before\towel-stance.png'; label = '作者 CPU 预览 · 同机位 · 旧件（实机读回网格）' },
       @{ file = 'renders\after\towel-stance.png'; label = '作者 CPU 预览 · 同机位 · H04 毛巾' }) },
  @{ name = 'books-stance'; rect = @(1340, 560, 580, 360); panels = @(
       @{ file = (Join-Path $client 'berth-near.png'); label = '客户端实拍 berth-near（H03R2，旧书）' },
       @{ file = 'renders\before\books-stance.png'; label = '作者 CPU 预览 · 同机位 · 旧件（实机读回网格）' },
       @{ file = 'renders\after\books-stance.png'; label = '作者 CPU 预览 · 同机位 · H04 书册与限位' }) },
  @{ name = 'towel-front'; rect = @(560, 140, 800, 900); panels = @(
       @{ file = 'renders\before\towel-front.png'; label = '作者 CPU 预览 · 旧件（实机读回网格）' },
       @{ file = 'renders\after\towel-front.png'; label = '作者 CPU 预览 · H04 毛巾' },
       @{ file = 'renders\clay\towel-front.png'; label = '作者 CPU 预览 · H04 灰模' }) },
  @{ name = 'towel-side'; rect = @(560, 140, 800, 900); panels = @(
       @{ file = 'renders\after\towel-side.png'; label = '作者 CPU 预览 · 侧近景 · H04 毛巾' },
       @{ file = 'renders\clay\towel-side.png'; label = '作者 CPU 预览 · 侧近景 · H04 灰模' }) },
  @{ name = 'books-side'; rect = @(400, 60, 1120, 960); panels = @(
       @{ file = 'renders\before\books-side.png'; label = '作者 CPU 预览 · 旧件（实机读回网格）' },
       @{ file = 'renders\after\books-side.png'; label = '作者 CPU 预览 · H04 书册与限位' },
       @{ file = 'renders\clay\books-side.png'; label = '作者 CPU 预览 · H04 灰模' }) },
  @{ name = 'books-top'; rect = @(400, 60, 1120, 960); panels = @(
       @{ file = 'renders\after\books-top.png'; label = '作者 CPU 预览 · 俯看页口 · H04' },
       @{ file = 'renders\clay\books-top.png'; label = '作者 CPU 预览 · 俯看页口 · H04 灰模' }) }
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