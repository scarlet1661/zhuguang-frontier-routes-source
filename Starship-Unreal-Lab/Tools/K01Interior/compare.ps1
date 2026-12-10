# Build QA contact sheets from untouched full-frame Shipping captures.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$lab = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$root = Join-Path $lab 'Automation/Evidence/K01Interior1029'
$before = Join-Path $lab 'Automation/Evidence/ShipInteriorSurvey1209/shots/haven/1080'
$first = Join-Path $root 'first-M01-H01/haven/1080'
$detail = Join-Path $root 'detail-M01-H01/haven/1080'
$after = Join-Path $root 'final-M02R1-H01/haven/1080'
$paired = Join-Path $root 'recheck-M02R1-H02R1/haven/1080'
$fit = Join-Path $root 'installedfit-M02R2-H02R1/haven/1080'
$out = [IO.Directory]::CreateDirectory((Join-Path $root 'review')).FullName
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
        foreach ($d in @($oldDir,$newDir)) {
            $img=[Drawing.Image]::FromFile((Join-Path $d ($row[0]+'.png')))
            if ($img.Width -ne 1920 -or $img.Height -ne 1080) {throw $row[0]}
            $g.DrawImage($img,$x,$y,800,450)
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
New-InspectionPair 'passage' $before $fit 'R34' 'M02 R2' @(
    @('hold-entry-look-aft','货舱看向维修区。原先压在配电柜下方的黑影已经消失，门楣上方仍有两处浅亮带。',@(@(322,142,153,168),@(163,56,464,30))),
    @('aft-850-port','左舷站姿。泵的上方架设管线，左边补进成排套筒，右边加了壁挂柜。',@(@(132,12,476,95),@(72,146,116,67),@(598,122,135,171)))
)
New-InspectionPair 'aft-pump' $paired $fit 'M02 R1' 'M02 R2' @(
    @('aft-sole-port-pump','泵座正面。两侧的折脚托住白色基座，底端螺栓落在踏板上，隔振垫藏在座下。',@(@(169,320,117,105),@(491,320,117,105))),
    @('aft-sole-port-rear','左舷低机位。右侧能看到新增的后压脚，左边两只柜脚保持分开。',@(,@(504,232,151,145)))
)
New-InspectionPair 'aft-wide' $before $fit 'R34' 'M02 R2' @(
    @('aft-850-starboard','右舷站姿。供电柜上方的线槽与两端管路接通，左边隔壁上的灭火瓶落在固定托座里。',@(@(98,122,89,206),@(244,32,346,117))),
    @('aft-800-look-aft','后墙站姿。两侧工具架增加套筒与扳手挂位，配电柜上方保留可读的铭牌和散热格栅。',@(@(8,132,139,247),@(653,132,139,247),@(177,51,445,99)))
)
New-InspectionPair 'aft-junction' $detail $after 'M01' 'M02 R1' @(
    @('aft-gland','柜顶近看。三根线缆弯入接线座，右侧可见压紧螺母，另两处接点被屏幕局部遮住。',@(,@(90,64,578,212))),
    @('aft-bottle','隔壁近看。瓶肩改成收弧，补上压力表、喷管、双压把、软管夹和可解开的束带。',@(,@(242,6,261,432)))
)
New-InspectionPair 'aft-install' $detail $after 'M01' 'M02 R1' @(
    @('aft-overhead','仰视。横管从两侧线槽接出，跨过舱顶，用四组吊架固定。',@(,@(161,69,630,297))),
    @('aft-low','低机位。柜底加了带筋地脚，右侧立管法兰补了四颗固定螺栓。',@(@(13,240,482,131),@(494,215,87,101)))
)
New-InspectionPair 'aft-fix' (Join-Path $root 'final-M02-H01/haven/1080') $after 'M02 初装' 'M02 R1' @(
    @('aft-valve','互审返修。把压把和侧耳翻向外侧，近看不再露出中间的空腔。',@(,@(340,79,293,145))),
    @('aft-overhead','吊座上板恢复实面，管线向左右延伸进两侧线槽。',@(@(457,132,118,121),@(46,253,150,96)))
)
New-InspectionPair 'hab' $before $paired 'R34' 'H02 · 296 件固定件' @(
    @('hab-aft-look-fwd','从货舱朝驾驶舱。观察顶衬分板、灯槽和通道两侧的收边。',@(,@(45,5,712,132))),
    @('hab-fwd-look-aft','从驾驶舱回看。观察后隔墙、门柱附近的固定设备及门前的防滑踏区。',@(,@(217,89,324,273))),
    @('hab-250-starboard','餐桌和气闸。桌面加了局部照明，六件需要跟随滑门的装饰没有固定到舱壁上。',@(@(26,98,394,230),@(431,63,247,282)))
)
