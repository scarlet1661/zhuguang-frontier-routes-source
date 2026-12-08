Add-Type -AssemblyName System.Drawing

$work = "C:\Users\A\.gemini\antigravity\brain\e7e31391-1ce7-4dd2-bb89-eba22d6ba060\scratch\opt25\flank_quarry"
$data = Get-Content (Join-Path $work "section_data.json") -Raw | ConvertFrom-Json
$outPath = Join-Path $work "renders\flank-quarry_section.png"

$W = 1280
$H = 920
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::ClearTypeGridFit
$g.Clear([System.Drawing.Color]::FromArgb(247, 246, 242))

# Fonts
$fTitle = New-Object System.Drawing.Font("Microsoft YaHei", 14, [System.Drawing.FontStyle]::Bold)
$fSub   = New-Object System.Drawing.Font("Microsoft YaHei", 10, [System.Drawing.FontStyle]::Bold)
$fLbl   = New-Object System.Drawing.Font("Microsoft YaHei", 8.5, [System.Drawing.FontStyle]::Regular)
$fLblB  = New-Object System.Drawing.Font("Microsoft YaHei", 8.5, [System.Drawing.FontStyle]::Bold)
$fSmall = New-Object System.Drawing.Font("Microsoft YaHei", 7.8, [System.Drawing.FontStyle]::Regular)

# Brushes & Pens
$brInk   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(32, 34, 38))
$brMuted = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(110, 112, 118))
$brPanel = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 255, 255))
$pBorder = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(190, 192, 196), 1.2)
$pGrid   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(232, 232, 234), 1.0)
$pAxis   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(180, 182, 188), 1.0)

# Draw title
$g.DrawString("砾环侧腹采场 · 远近机位共用平面与侧剖图", $fTitle, $brInk, 24, 14)
$g.DrawString("坐标单位：站点米 (m)  |  改造侧：北侧 (+Y，画面左侧)  |  南侧 (-Y) 厚岩肩、全部设备、中央进港通路与可停泊位坪保持原状", $fSmall, $brMuted, 24, 40)

# Panel rectangles (shared horizontal X axis: X from +430 on left to -450 on right -> span 880 m)
$px0 = 60; $pw = 1190
$p1y0 = 68; $p1h = 372   # Plan view (XY)
$p2y0 = 472; $p2h = 382  # Side section (XZ)

$g.FillRectangle($brPanel, $px0, $p1y0, $pw, $p1h)
$g.DrawRectangle($pBorder, $px0, $p1y0, $pw, $p1h)
$g.FillRectangle($brPanel, $px0, $p2y0, $pw, $p2h)
$g.DrawRectangle($pBorder, $px0, $p2y0, $pw, $p2h)

# Shared X mapping: +430 -> px0, -450 -> px0 + pw
$xMax = 430.0; $xMin = -450.0
function MapX([double]$x) {
    return [float]($script:px0 + ($script:xMax - $x) / ($script:xMax - $script:xMin) * $script:pw)
}
# Panel 1 Y mapping: +330 (top, North / Image-Left) -> -290 (bottom, South / Image-Right)
$yMax = 330.0; $yMin = -290.0
function MapY([double]$y) {
    return [float]($script:p1y0 + ($script:yMax - $y) / ($script:yMax - $script:yMin) * $script:p1h)
}
# Panel 2 Z mapping: +265 (top) -> -165 (bottom)
$zMax = 265.0; $zMin = -165.0
function MapZ([double]$z) {
    return [float]($script:p2y0 + ($script:zMax - $z) / ($script:zMax - $script:zMin) * $script:p2h)
}

function Draw-SegsXY($segs, $pen) {
    foreach ($s in $segs) {
        $x0 = MapX $s[0][0]; $y0 = MapY $s[0][1]
        $x1 = MapX $s[1][0]; $y1 = MapY $s[1][1]
        if ($x0 -ge $px0 -and $x0 -le ($px0 + $pw) -and $x1 -ge $px0 -and $x1 -le ($px0 + $pw) -and
            $y0 -ge $p1y0 -and $y0 -le ($p1y0 + $p1h) -and $y1 -ge $p1y0 -and $y1 -le ($p1y0 + $p1h)) {
            $g.DrawLine($pen, $x0, $y0, $x1, $y1)
        }
    }
}

function Draw-SegsXZ($segs, $pen) {
    foreach ($s in $segs) {
        $x0 = MapX $s[0][0]; $z0 = MapZ $s[0][1]
        $x1 = MapX $s[1][0]; $z1 = MapZ $s[1][1]
        if ($x0 -ge $px0 -and $x0 -le ($px0 + $pw) -and $x1 -ge $px0 -and $x1 -le ($px0 + $pw) -and
            $z0 -ge $p2y0 -and $z0 -le ($p2y0 + $p2h) -and $z1 -ge $p2y0 -and $z1 -le ($p2y0 + $p2h)) {
            $g.DrawLine($pen, $x0, $z0, $x1, $z1)
        }
    }
}

# Grids & Axis ticks
for ($gx = 400; $gx -ge -400; $gx -= 100) {
    $sx = MapX $gx
    $g.DrawLine($pGrid, $sx, $p1y0, $sx, $p1y0 + $p1h)
    $g.DrawLine($pGrid, $sx, $p2y0, $sx, $p2y0 + $p2h)
    $g.DrawString("X=$gx", $fSmall, $brMuted, $sx - 18, $p2y0 + $p2h + 4)
}
for ($gy = 300; $gy -ge -250; $gy -= 100) {
    $sy = MapY $gy
    $g.DrawLine($pGrid, $px0, $sy, $px0 + $pw, $sy)
    $g.DrawString("Y=$gy", $fSmall, $brMuted, 8, $sy - 7)
}
for ($gz = 200; $gz -ge -150; $gz -= 50) {
    $sz = MapZ $gz
    $g.DrawLine($pGrid, $px0, $sz, $px0 + $pw, $sz)
    $g.DrawString("Z=$gz", $fSmall, $brMuted, 8, $sz - 7)
}

# ==================== PANEL 1: XY PLAN VIEW ====================
$g.SetClip((New-Object System.Drawing.Rectangle($px0, $p1y0, $pw, $p1h)))

# Central approach corridor (Y in [-60..60], X > -70) light green tint
$brCorr = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(24, 30, 155, 95))
$g.FillRectangle($brCorr, (MapX 430), (MapY 60), ((MapX -70) - (MapX 430)), ((MapY -60) - (MapY 60)))

# Approach centerline Y = 0
$pRoute = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(200, 215, 55, 45), 1.8)
$pRoute.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
$g.DrawLine($pRoute, (MapX 430), (MapY 0), (MapX 0), (MapY 0))

# Berth pad (X=-70..70, Y=-60..60)
$brBerth = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(55, 45, 165, 200))
$pBerth  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(30, 130, 170), 1.6)
$g.FillRectangle($brBerth, (MapX 70), (MapY 60), ((MapX -70) - (MapX 70)), ((MapY -60) - (MapY 60)))
$g.DrawRectangle($pBerth, (MapX 70), (MapY 60), ((MapX -70) - (MapX 70)), ((MapY -60) - (MapY 60)))

# Natural rock bench footprint (Y=+94..+288, X=+70..+238) highlighted warm olive-amber
$brBenchFill = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(52, 165, 132, 65))
$g.FillRectangle($brBenchFill, (MapX 236), (MapY 275), ((MapX 70) - (MapX 236)), ((MapY 94) - (MapY 275)))

# 009 North deck: embedded zone (Y=94..139) vs exposed edge zone (Y=60..94)
$brDeckEmb = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(90, 95, 115, 145))
$pDeckEmb  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(55, 75, 110), 1.6)
$g.FillRectangle($brDeckEmb, (MapX 139), (MapY 139), ((MapX -102) - (MapX 139)), ((MapY 94.5) - (MapY 139)))
$g.DrawRectangle($pDeckEmb, (MapX 139), (MapY 139), ((MapX -102) - (MapX 139)), ((MapY 94.5) - (MapY 139)))

$brDeckExp = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(120, 0, 168, 196))
$pDeckExp  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(0, 118, 148), 2.2)
$g.FillRectangle($brDeckExp, (MapX 139.5), (MapY 94.5), ((MapX -102) - (MapX 139.5)), ((MapY 60) - (MapY 94.5)))
$g.DrawRectangle($pDeckExp, (MapX 139.5), (MapY 94.5), ((MapX -102) - (MapX 139.5)), ((MapY 60) - (MapY 94.5)))

# 008 South deck (untouched)
$brDeckS = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(60, 130, 135, 142))
$pDeckS  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(95, 100, 110), 1.3)
$g.FillRectangle($brDeckS, (MapX 115), (MapY -60), ((MapX -137) - (MapX 115)), ((MapY -139) - (MapY -60)))
$g.DrawRectangle($pDeckS, (MapX 115), (MapY -60), ((MapX -137) - (MapX 115)), ((MapY -139) - (MapY -60)))

# Untouched equipment boxes (orange-gold outlines)
$pEquip = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(195, 125, 25), 1.5)
foreach ($ek in @("000_gantry", "002_crusher", "reuse01", "019_boulder", "010_012_bins", "reuse02_crane")) {
    $bx = $data.boxes.$ek
    $g.DrawRectangle($pEquip, (MapX $bx.x[1]), (MapY $bx.y[1]), ((MapX $bx.x[0]) - (MapX $bx.x[1])), ((MapY $bx.y[0]) - (MapY $bx.y[1])))
}

# Exact 3D mesh slices on Plan View!
$pOrigDash = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(170, 170, 175), 1.4)
$pOrigDash.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
Draw-SegsXY $data.plan_orig_z45 $pOrigDash

$pBenchOut = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(150, 102, 24), 2.3)
Draw-SegsXY $data.plan_bench_z_m20 $pBenchOut

$pModRim = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(40, 44, 52), 2.4)
Draw-SegsXY $data.plan_mod_z45 $pModRim

# Asymmetric setback dimension line (South shoulder X~368 vs North recessed rim X~115)
$pDim = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(205, 48, 38), 2.0)
$yDim = MapY 215
$g.DrawLine($pDim, (MapX 365), $yDim, (MapX 108), $yDim)
$g.DrawLine($pDim, (MapX 365), (MapY 225), (MapX 365), (MapY -140))
$g.DrawLine($pDim, (MapX 108), (MapY 225), (MapX 108), (MapY 145))

# Sightline rays from approach-near (723, -6) and approach-far (2036, -2)
$pSight = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(120, 75, 115, 210), 1.3)
$pSight.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dot
$g.DrawLine($pSight, (MapX 430), (MapY 10), (MapX 110), (MapY 160))
$g.DrawLine($pSight, (MapX 430), (MapY 45), (MapX 139), (MapY 94))
$g.DrawLine($pSight, (MapX 430), (MapY -30), (MapX 139), (MapY -110))

# Plan View labels
$brRed   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(195, 42, 34))
$brTeal  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(0, 108, 138))
$brAmber = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(135, 88, 16))
$brGreen = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(22, 128, 76))
$brBlue  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(55, 92, 185))

$g.DrawString("平面图 (XY，切高 Z=+45 m 洞沿 / Z=-20 m 岩台；+X 进港来向在左)", $fSub, $brInk, $px0 + 10, $p1y0 + 8)
$g.DrawString("虚线：原北侧洞沿（形成对称石拱）", $fSmall, $brMuted, (MapX 345), (MapY 292))
$g.DrawString("北侧洞沿向后错开 ~240 m（不对称缺口）", $fLblB, $brRed, (MapX 348), (MapY 236))
$g.DrawString("北侧天然岩台 (Y=+94..+288 m)", $fLblB, $brAmber, (MapX 230), (MapY 178))
$g.DrawString("嵌入岩台段 (009 外半)", $fSmall, $brInk, (MapX 132), (MapY 135))
$g.DrawString("保留露出坪边 (~34 m, Y=+60..+94)", $fLblB, $brTeal, (MapX 285), (MapY 80))
$g.DrawLine($pDeckExp, (MapX 162), (MapY 73), (MapX 139.5), (MapY 77))
$g.DrawString("中央进港通路 & 泊位坪 (保持不变)", $fLblB, $brGreen, (MapX 340), (MapY 18))
$g.DrawString("南侧厚岩肩保持悬出 (X≈+370 m)", $fLblB, $brInk, (MapX 355), (MapY -195))
$g.DrawString("← 远景 ~2 km / 近景 ~734 m 视线来向", $fSmall, $brBlue, $px0 + 10, (MapY -52))

$g.ResetClip()

# ==================== PANEL 2: XZ SIDE SECTION ====================
$g.SetClip((New-Object System.Drawing.Rectangle($px0, $p2y0, $pw, $p2h)))

# 1. Original North arch cheek (dashed gray, Y=+170)
Draw-SegsXZ $data.xz_orig_y170 $pOrigDash

# 2. Untouched South overhanging thick rock shoulder & peak crown (warm light tan/gray reference behind!)
$pSouthRef = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(145, 175, 130, 88), 1.8)
Draw-SegsXZ $data.xz_south_y_m140 $pSouthRef
$pCrownRef = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(110, 150, 110, 75), 1.2)
$pCrownRef.DashStyle = [System.Drawing.Drawing2D.DashStyle]::DashDot
Draw-SegsXZ $data.xz_crown_y_m10 $pCrownRef

# 3. Exposed inner approach trough floor (Y=+78 m, dotted blue-slate)
$pTrough = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(150, 0, 128, 158), 1.5)
$pTrough.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dot
Draw-SegsXZ $data.xz_trough_y78 $pTrough

# 4. Highlight thick natural rock bench cross-section at Y=+125 m (Z=-2..-52 m, X=+70..+232 m)
$g.FillRectangle($brBenchFill, (MapX 232), (MapY 0) * 0 + (MapZ -2), ((MapX 70) - (MapX 232)), ((MapZ -52) - (MapZ -2)))
Draw-SegsXZ $data.xz_bench_y125 $pBenchOut

# 5. Revised North flank quarry cut at Y=+125 m (solid dark slate)
Draw-SegsXZ $data.xz_mod_y125 $pModRim

# 6. 009 North deck (embedded in bench top at Y=+125 m) + Exposed cantilevered deck lip & piers (at Y=+78 m)
$g.FillRectangle($brDeckEmb, (MapX 139), (MapZ -2.0), ((MapX -102) - (MapX 139)), ((MapZ -4.2) - (MapZ -2.0)))
$g.DrawRectangle($pDeckEmb, (MapX 139), (MapZ -2.0), ((MapX -102) - (MapX 139)), ((MapZ -4.2) - (MapZ -2.0)))
$g.FillRectangle($brDeckExp, (MapX 139.5), (MapZ -1.3), ((MapX 120) - (MapX 139.5)), ((MapZ -11.5) - (MapZ -1.3)))
$g.DrawRectangle($pDeckExp, (MapX 139.5), (MapZ -1.3), ((MapX 120) - (MapX 139.5)), ((MapZ -11.5) - (MapZ -1.3)))

# Equipment silhouette on 009 (gantry 000 / crusher 002 / truss reuse01 / boulder 019)
foreach ($ek in @("000_gantry", "002_crusher", "reuse01", "019_boulder")) {
    $bx = $data.boxes.$ek
    $g.DrawRectangle($pEquip, (MapX $bx.x[1]), (MapZ $bx.z[1]), ((MapX $bx.x[0]) - (MapX $bx.x[1])), ((MapZ $bx.z[0]) - (MapZ $bx.z[1])))
}

# Starlight arrows (20 deg elevation from +X left)
$pSun = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(225, 220, 155, 20), 1.8)
foreach ($sx0 in @(410, 320, 230)) {
    $sz0 = 185
    $dx = -130
    $dz = $dx * [Math]::Tan(20 * [Math]::PI / 180)
    $g.DrawLine($pSun, (MapX $sx0), (MapZ $sz0), (MapX ($sx0 + $dx)), (MapZ ($sz0 + $dz)))
}

# Camera sightline vectors from left
$g.DrawLine($pSight, (MapX 430), (MapZ 48), (MapX 139), (MapZ -2))
$g.DrawLine($pSight, (MapX 430), (MapZ 25), (MapX 225), (MapZ -30))

# Dimension arrows on Side Section:
# (a) Asymmetric rim setback X~370 -> X~115
$g.DrawLine($pDim, (MapX 365), (MapZ 135), (MapX 112), (MapZ 135))
# (b) Bench thickness ~50 m (Z=-2 to Z=-52 at X=252)
$g.DrawLine($pBenchOut, (MapX 255), (MapZ -2), (MapX 255), (MapZ -52))
$g.DrawLine($pBenchOut, (MapX 248), (MapZ -2), (MapX 262), (MapZ -2))
$g.DrawLine($pBenchOut, (MapX 248), (MapZ -52), (MapX 262), (MapZ -52))

# Side Section Labels
$g.DrawString("侧剖面 (XZ 纵剖，等比例；主剖面为北侧岩台 Y=+125 m，叠加南侧悬出厚岩肩 Y=-140 m 与露出坪边跌落沟 Y=+78 m)", $fSub, $brInk, $px0 + 10, $p2y0 + 8)
$g.DrawString("南侧厚岩肩悬出轮廓 (Y=-140 m，保持原状)", $fLblB, $brAmber, (MapX 415), (MapZ 235))
$g.DrawString("虚线：原北侧凸出拱腿 (Y=+170 m)", $fSmall, $brMuted, (MapX 310), (MapZ 188))
$g.DrawString("北侧洞沿后退 ~240 m", $fLblB, $brRed, (MapX 315), (MapZ 128))
$g.DrawString("恒星光 (仰角 20°)", $fSmall, $brAmber, (MapX 418), (MapZ 204))
$g.DrawString("北侧退后采壁 (X≈+105..+125 m)", $fLblB, $brInk, (MapX 98), (MapZ 92))
$g.DrawString("设备位不动 (000/002/reuse01/019)", $fSmall, $brAmber, (MapX 96), (MapZ 60))
$g.DrawString("天然岩台厚 ~50 m (Z=-2..-52 m)", $fLblB, $brAmber, (MapX 415), (MapZ -22))
$g.DrawString("下切阴影槽 (Z=-52..-68 m)", $fSmall, $brInk, (MapX 385), (MapZ -72))
$g.DrawString("009 北坪嵌入岩台顶 (Y=+94..+139 m)", $fSmall, $brInk, (MapX 58), (MapZ -14))
$g.DrawString("露出坪边与钢肋 (Y=+60..+94 m，悬于跌落沟 Z≈-26 m 上)", $fLblB, $brTeal, (MapX 220), (MapZ -108))
$g.DrawLine($pDeckExp, (MapX 152), (MapZ -96), (MapX 134), (MapZ -12))

$g.ResetClip()

# Footer legend
$g.DrawString("图例：黑实线=改后北侧岩体/洞沿  |  灰虚线=原北侧石拱轮廓  |  棕线/棕影=南侧保留厚岩肩与北侧 ~50 m 厚天然岩台  |  蓝绿=009 露出人工坪边  |  橙框=现装设备（位置不变）", $fSmall, $brInk, 24, $H - 28)

$bmp.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$bmp.Dispose()
Write-Output "Saved $outPath"
