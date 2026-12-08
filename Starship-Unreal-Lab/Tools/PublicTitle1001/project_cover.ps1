$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$root=(Get-Item -LiteralPath "$PSScriptRoot/../..").FullName
$release=Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $root 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPublicRelease.h')
function Read-PublicField([string]$key) {
    $match=[regex]::Match($release,'(?m)^#define WAYFARER_'+$key+' TEXT\("([^"]+)"\)\r?$')
    if(!$match.Success){throw "Missing release field $key"}
    return $match.Groups[1].Value
}
$Name=Read-PublicField 'GAME_NAME'
$Version=Read-PublicField 'PUBLIC_VERSION'
$Update=Read-PublicField 'UPDATE_NAME'
$src=[Drawing.Image]::FromFile((Join-Path $root 'Content/Slate/Wayfarer298/title-hangar.png'))
$canvas=[Drawing.Bitmap]::new(768,768)
$g=[Drawing.Graphics]::FromImage($canvas)
$g.InterpolationMode='HighQualityBicubic'
$g.TextRenderingHint='AntiAliasGridFit'
$g.Clear([Drawing.Color]::FromArgb(15,23,26))
$target=[Drawing.Rectangle]::new(0,0,768,553)
$imageArea=[Drawing.Rectangle]::new(180,0,1500,1080)
$g.DrawImage($src,$target,$imageArea,[Drawing.GraphicsUnit]::Pixel)
$base=[Drawing.Color]::FromArgb(15,23,26)
$fade=[Drawing.SolidBrush]::new($base)
for($row=390;$row -lt 554;$row++){
    $fraction=($row-390)/163.0
    $alpha=[int](255*$fraction*$fraction*(3-2*$fraction))
    $fade.Color=[Drawing.Color]::FromArgb($alpha,$base)
    $g.FillRectangle($fade,0,$row,768,1)
}
$format=[Drawing.StringFormat]::GenericTypographic
$title=[Drawing.Font]::new('Microsoft YaHei UI',88,[Drawing.FontStyle]::Bold,[Drawing.GraphicsUnit]::Pixel)
$caption=[Drawing.Font]::new('Microsoft YaHei UI',49,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
$white=[Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(238,242,239))
$amber=[Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(247,186,87))
$size=$g.MeasureString($Name,$title,1000,$format)
if($size.Width -gt 692){throw 'Game name no longer fits on the cover.'}
$g.DrawString($Name,$title,$white,[Drawing.PointF]::new(42,500),$format)
$g.DrawString("$Version  ·  $Update",$caption,$amber,[Drawing.PointF]::new(48,642),$format)
$dest=Join-Path $root ($Name+'.png')
$canvas.Save($dest,[Drawing.Imaging.ImageFormat]::Png)
foreach($item in @($fade,$caption,$title,$white,$amber,$format,$g,$canvas,$src)){$item.Dispose()}
