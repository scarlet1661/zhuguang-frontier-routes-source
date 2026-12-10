# Compare native frames at identical FOVs. Do not modify the source frames.
$ErrorActionPreference='Stop'
$lab=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$root=Join-Path $lab 'Automation/Evidence/K01Interior1031'
$before=Join-Path $lab 'Automation/Evidence/K01Interior1030/fit2-M02R2-H03R2-C02/haven/1080'
$probe=Join-Path $root 'probe-M02R2-H03R2-C02/haven/1080'
$after=Join-Path $root 'trim-M02R2-H05R2-C02/haven/1080'
$out=[IO.Directory]::CreateDirectory((Join-Path $root 'review')).FullName
. (Join-Path $PSScriptRoot 'inspection_pair.ps1')
New-InspectionPair 'dining' $before $after 'H03 R2' 'H05 R2' @(
 @('hab-250-starboard','从过道看餐区。墙面屏恢复显示，保留桌上平板和右侧照片。',(,@(276,173,162,110))),
 @('mess-seat','坐下能读到启明港、石脊矿港和当前货量。玻璃下沿嵌入旋钮、散热槽和按键。',(,@(188,150,287,183)))
)
New-InspectionPair 'galley' $before $after 'H03 R2' 'H05 R2' @(
 ,@('hab-80-port','从通道看厨房。三只干货罐收进灶后护栏，水槽上方留出接水和洗涤空间。',@(@(117,208,103,58),@(151,249,182,41)))
)
New-InspectionPair 'worktop' $probe $after 'H03 R2' 'H05 R2' @(
 ,@('sink-detail','近看两块木板和沥水架。脚垫避开水槽凸筋，横杆与切菜区分开。',@(@(244,92,158,112),@(188,200,422,116),@(436,87,80,91)))
)
New-InspectionPair 'seal' (Join-Path $root 'fit3-M02R2-H05-C02/haven/1080') $after 'H05' 'H05 R2' @(
 @('meal-oblique','斜看玻璃下沿，密封条向内多收了一点，遮住面板边缘。',(,@(251,249,339,134))),
 @('sink-detail','沥水架向后挪了 10.2 厘米。左脚和砧板角之间留出台面，前方的板面加了浅导水槽。',(,@(189,201,417,112)))
)

$canvas=[Drawing.Bitmap]::new(1648,581)
$g=[Drawing.Graphics]::FromImage($canvas)
$g.Clear([Drawing.Color]::FromArgb(21,28,33))
$g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$ft=[Drawing.Font]::new('Microsoft YaHei UI',16,[Drawing.FontStyle]::Regular)
$pen=[Drawing.Pen]::new([Drawing.Color]::FromArgb(255,195,85),3)
foreach ($entry in @(
    @('board-check',16,'水槽俯视','架脚落在台面上，离砧板边缘 2.03 厘米。',303,78,132,194),
    @('glass-check',832,'餐桌屏下沿','下沿密封条连续，玻璃内侧不再露出一段亮线。',25,179,762,130)
)) {
    $x=[int]$entry[1]
    $im=[Drawing.Image]::FromFile((Join-Path $after ($entry[0]+'.png')))
    $g.DrawImage($im,$x,60,800,450)
    $im.Dispose()
    $g.DrawString(('H05 R2   ·   隔离客户端实拍   /   '+$entry[2]),$ft,[Drawing.Brushes]::White,$x,13)
    $g.DrawString($entry[3],$ft,[Drawing.Brushes]::White,$x,526)
    $g.DrawRectangle($pen,[int]($x+$entry[4]),[int](60+$entry[5]),[int]$entry[6],[int]$entry[7])
}
$canvas.Save((Join-Path $out 'detail.jpg'),[Drawing.Imaging.ImageFormat]::Jpeg)
$g.Dispose();$ft.Dispose();$pen.Dispose();$canvas.Dispose()
