Add-Type -AssemblyName System.Drawing
function New-InspectionPair($file,$oldDir,$newDir,$oldName,$newName,$rows) {
    $b=[Drawing.Bitmap]::new(1648,60+$rows.Count*521)
    $g=[Drawing.Graphics]::FromImage($b)
    $g.Clear([Drawing.Color]::FromArgb(21,28,33))
    $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $f=[Drawing.Font]::new('Microsoft YaHei UI',15,[Drawing.FontStyle]::Regular)
    $t=[Drawing.Font]::new('Microsoft YaHei UI',17,[Drawing.FontStyle]::Bold)
    $p=[Drawing.Pen]::new([Drawing.Color]::FromArgb(255,195,85),3)
    $border=[Drawing.Pen]::new([Drawing.Color]::FromArgb(150,0,0,0),5)
    $g.DrawString("改前   $oldName   ·   客户端实拍",$t,[Drawing.Brushes]::White,16,14)
    $g.DrawString("改后   $newName   ·   隔离客户端实拍",$t,[Drawing.Brushes]::White,832,14)
    $y=60
    foreach ($row in $rows) {
        $x=16
        $index=0
        foreach ($d in @($oldDir,$newDir)) {
            $key=if ($row[0] -is [array]) {$row[0][$index]} else {$row[0]}
            $index+=1
            $img=[Drawing.Image]::FromFile((Join-Path $d ($key+'.png')))
            if ($img.Width -ne 1920 -or $img.Height -ne 1080) {throw $row[0]}
            if ($row.Count -gt 3) {
                $region=[Drawing.Rectangle]::new($row[3][0],$row[3][1],800,450)
                $g.DrawImage($img,[Drawing.Rectangle]::new($x,$y,800,450),$region,[Drawing.GraphicsUnit]::Pixel)
            } else {
                $g.DrawImage($img,$x,$y,800,450)
            }
            $img.Dispose()
            foreach($rect in $row[2]) {
                $box=[Drawing.Rectangle]::new($x+$rect[0],$y+$rect[1],$rect[2],$rect[3])
                $g.DrawRectangle($border,$box)
                $g.DrawRectangle($p,$box)
            }
            $x+=816
        }
        $g.DrawString($row[1],$f,[Drawing.Brushes]::White,18,$y+17+450)
        $y+=521
    }
    $b.Save((Join-Path $out ($file+'.jpg')),[Drawing.Imaging.ImageFormat]::Jpeg)
    $p.Dispose();$border.Dispose();$g.Dispose();$t.Dispose();$f.Dispose();$b.Dispose()
}
