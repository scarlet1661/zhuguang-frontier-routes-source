Add-Type -AssemblyName System.Drawing

$work = "C:\Users\A\.gemini\antigravity\brain\e7e31391-1ce7-4dd2-bb89-eba22d6ba060\scratch\opt25\right_shoulder"
$data = Get-Content (Join-Path $work "horizontal_section_data.json") -Raw | ConvertFrom-Json
$outPath = Join-Path $work "renders\right-shoulder_horizontal-section.png"

$W = 1200
$H = 700
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::ClearTypeGridFit
$g.Clear([System.Drawing.Color]::FromArgb(247, 246, 242))

$fTitle = New-Object System.Drawing.Font("Microsoft YaHei", 13.5, [System.Drawing.FontStyle]::Bold)
$fSub   = New-Object System.Drawing.Font("Microsoft YaHei", 9.5, [System.Drawing.FontStyle]::Bold)
$fLbl   = New-Object System.Drawing.Font("Microsoft YaHei", 8.8, [System.Drawing.FontStyle]::Regular)
$fLblB  = New-Object System.Drawing.Font("Microsoft YaHei", 9.0, [System.Drawing.FontStyle]::Bold)
$fSmall = New-Object System.Drawing.Font("Microsoft YaHei", 8.0, [System.Drawing.FontStyle]::Regular)

$brInk   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(30, 32, 36))
$brMuted = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(108, 110, 116))
$brPanel = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 255, 255))
$brRed   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(196, 44, 34))
$brAmber = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(148, 92, 16))
$brTeal  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(0, 112, 140))
$brBlue  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(52, 90, 185))

$pBorder = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(186, 188, 194), 1.2)
$pGrid   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(232, 232, 235), 1.0)

# Header
$g.DrawString("砾环右壁上段 (F1–F3) · 水平剖面（主切高 Z = +102 m，过前肩、内转侧面与退开后壁）", $fTitle, $brInk, 24, 14)
$g.DrawString("单位：站点米 (m)，1:1 等比例  |  下方 +X 为 2 km 进港相机与恒星光来向  |  右方 -Y 为小行星外轮廓，左方 +Y 为洞口方向", $fSmall, $brMuted, 24, 40)

# Plot area: Y from -85 (left, cave mouth) to -315 (right, asteroid outer contour) -> span 230 m
#            X from +405 (top, camera/star side) to +115 (bottom, inside rock) -> span 290 m
# Keep TRUE 1:1 metre scale!
# Let scale = 1.90 px/m => width_Y = 230 * 1.90 = 437? Wait we have 1100 px wide!
# Use Y from -60 (left, cave mouth + crown edge) to -320 (right, outer rim) -> span 260 m
# Use X from +420 (top) to +110 (bottom) -> span 310 m
# Scale = 1.80 px/m -> Y span = 468 px (no, make canvas nicely proportioned!):
# Let's place Y from -50 to -325 (275 m) at 3.2 px/m? No, 310 m * 1.85 = 573 px tall, 275 m * 1.85 = 509 px wide.
# Better: orient X HORIZONTALLY or keep Camera-at-Bottom / Camera-at-Top!
# Wait: orienting Camera at BOTTOM (looking UP toward -X, so LEFT = +Y cave mouth and RIGHT = -Y outer right rim!)
# matches the exact left-to-right visual order of approach-far.png (left=cave, middle=rear wall & side face, right=front shoulder & outer rim)!!
# Let's check:
#   Horizontal axis: Y from -75 (left, cave mouth) -> -315 (right, outer rim) -> span 240 m
#   Wait: 240 m at 2.15 px/m = 516 px; or let's include a slightly wider Y=-40..-330 (290 m) AND put a clean
#   3-height comparison (F1 Z=121 / F2 Z=102 / F3 Z=78) right beside it on the right panel!
#   OH! Two side-by-side 1:1 panels:
#     Left main panel (620x550): Main horizontal section at Z=+102 m (F2), Camera looking UP from bottom (+X at bottom -> -X at top, LEFT=+Y cave -> RIGHT=-Y outer rim!)
#     Right inset panel (460x550): Stacked 3-level contour comparison (F1 Z=+121 m, F2 Z=+102 m, F3 Z=+78 m) showing the natural width variation ("宽窄变化的天然断面") + 734 m out-of-frame summary!

$lx0 = 64; $ly0 = 68; $lw = 630; $lh = 564
$rx0 = 716; $ry0 = 68; $rw = 460; $rh = 564

$g.FillRectangle($brPanel, $lx0, $ly0, $lw, $lh)
$g.DrawRectangle($pBorder, $lx0, $ly0, $lw, $lh)
$g.FillRectangle($brPanel, $rx0, $ry0, $rw, $rh)
$g.DrawRectangle($pBorder, $rx0, $ry0, $rw, $rh)

# Left Panel 1:1 scale: 2.05 px/m
# Y: -55 (left, cave) -> -315 (right, outer rim) => 260 m * 2.15 = 559 px -> center in lw=630
# Actually: scale = 2.05 px/m -> Y span = 630 / 2.05 = 307.3 m -> Y from -40 (left) to -347.3 (right)
# X span = 564 / 2.05 = 275.1 m -> X from +135 (top, deeper into rock) to +410.1 (bottom, camera side)
$scale = 2.05
$yLeft = -45.0
$xTop  = 135.0

function MapY1([double]$y) { return [float]($script:lx0 + ($script:yLeft - $y) * $script:scale) }
function MapX1([double]$x) { return [float]($script:ly0 + ($x - $script:xTop) * $script:scale) }

# Grid for Left Panel
for ($gy = -50; $gy -ge -340; $gy -= 50) {
    $sx = MapY1 $gy
    if ($sx -ge $lx0 -and $sx -le ($lx0 + $lw)) {
        $g.DrawLine($pGrid, $sx, $ly0, $sx, $ly0 + $lh)
        $g.DrawString("Y=$gy", $fSmall, $brMuted, $sx - 18, $ly0 + $lh + 5)
    }
}
for ($gx = 150; $gx -le 400; $gx += 50) {
    $sy = MapX1 $gx
    if ($sy -ge $ly0 -and $sy -le ($ly0 + $lh)) {
        $g.DrawLine($pGrid, $lx0, $sy, $lx0 + $lw, $sy)
        $g.DrawString("X=$gx", $fSmall, $brMuted, 8, $sy - 7)
    }
}

$g.SetClip((New-Object System.Drawing.Rectangle($lx0, $ly0, $lw, $lh)))

function Draw-HorizSegs($segs, $pen) {
    foreach ($s in $segs) {
        $x0 = MapY1 $s[0][1]; $y0 = MapX1 $s[0][0]
        $x1 = MapY1 $s[1][1]; $y1 = MapX1 $s[1][0]
        $g.DrawLine($pen, $x0, $y0, $x1, $y1)
    }
}

# Shade occluded zone behind front shoulder (sightline shadow cone from camera at (2036, -2))
# Ray from (2036, -2) grazing front crest (350, -218): slope dY/dX = (-218 - (-2)) / (350 - 2036) = +0.1281
# At X=184: Y_occluded_edge = -218 + 0.1281 * (184 - 350) = -239.3 m!
# Wait: check sign! As X decreases from 2036 -> 350 -> 184, Y moves from -2 -> -218 -> -239.3 (more negative, i.e., farther right!)
# So everything behind X=350 and Y < -218..-239 is occluded behind the Front Shoulder from the 2 km camera!
$brOcc = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(30, 60, 70, 95))
$occPts = @(
    (New-Object System.Drawing.PointF((MapY1 -218), (MapX1 350))),
    (New-Object System.Drawing.PointF((MapY1 -242), (MapX1 165))),
    (New-Object System.Drawing.PointF((MapY1 -290), (MapX1 165))),
    (New-Object System.Drawing.PointF((MapY1 -285), (MapX1 300)))
)
$g.FillPolygon($brOcc, $occPts)

# Subtle fill under Rear Wall (recessed zone) and Front Shoulder
$brRearFill = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(36, 0, 145, 175))
$g.FillRectangle($brRearFill, (MapY1 -158), (MapX1 135), ((MapY1 -232) - (MapY1 -158)), ((MapX1 186) - (MapX1 135)))

$brFrontFill = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(44, 185, 132, 54))
$frontPoly = @(
    (New-Object System.Drawing.PointF((MapY1 -290), (MapX1 135))),
    (New-Object System.Drawing.PointF((MapY1 -290), (MapX1 305))),
    (New-Object System.Drawing.PointF((MapY1 -218), (MapX1 350))),
    (New-Object System.Drawing.PointF((MapY1 -180), (MapX1 184))),
    (New-Object System.Drawing.PointF((MapY1 -180), (MapX1 135)))
)
$g.FillPolygon($brFrontFill, $frontPoly)

# 1. Original SM_MineRock_Foreground Z=102 m contour (dashed light gray — showing old flat slab + R-under-64 notch!)
$pOrigDash = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(168, 168, 174), 1.6)
$pOrigDash.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
Draw-HorizSegs $data.orig_z102 $pOrigDash

# 2. Untouched rock_mod contour (thin dark slate)
$pRockMod = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(85, 90, 98), 1.8)
Draw-HorizSegs $data.rock_mod_z102 $pRockMod

# 3. Recessed Rear Wall (bold teal)
$pRear = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(0, 118, 148), 2.8)
Draw-HorizSegs $data.rear_z102 $pRear

# 4. Front Shoulder & Inward-Turning Side Face (bold warm amber-brown / dark ink)
$pFront = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(165, 96, 18), 3.0)
Draw-HorizSegs $data.shoulder_z102 $pFront

# Highlight the Inward-Turning Side Face segment with bold crimson accent!
$pSideHi = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(205, 48, 38), 3.4)
$g.DrawLine($pSideHi, (MapY1 -218), (MapX1 350), (MapY1 -180), (MapX1 184))

# Camera sightline rays from bottom (+X=2036, Y=-2) looking UP toward -X
$pSight = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(135, 60, 100, 195), 1.4)
$pSight.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dot
# Ray grazing front shoulder crest (350, -218) -> continues to (175, -240)
$g.DrawLine($pSight, (MapY1 -210), (MapX1 410), (MapY1 -241), (MapX1 170))
# Ray hitting inner crease where rear wall emerges (184, -180)
$g.DrawLine($pSight, (MapY1 -156), (MapX1 410), (MapY1 -180), (MapX1 184))
# Ray hitting visible rear wall midpoint (182, -166)
$g.DrawLine($pSight, (MapY1 -144), (MapX1 410), (MapY1 -166), (MapX1 182))

# Starlight arrows (az -10 deg -> shines from +X, slightly -Y i.e. bottom-right toward top-left!)
$pSun = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(230, 218, 152, 18), 2.0)
foreach ($sy0 in @(-295, -245, -185)) {
    $sx0 = 398
    $dx = -52
    $dy = 52 * (0.1632 / 0.9254)  # +9.2 m toward +Y (left)
    $g.DrawLine($pSun, (MapY1 $sy0), (MapX1 $sx0), (MapY1 ($sy0 + $dy)), (MapX1 ($sx0 + $dx)))
}

# Dimension bracket: ~165 m step-back between Front Shoulder (X~350) and Rear Wall (X~185)
$pDim = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(196, 44, 34), 1.8)
$g.DrawLine($pDim, (MapY1 -115), (MapX1 350), (MapY1 -115), (MapX1 184))
$g.DrawLine($pDim, (MapY1 -108), (MapX1 350), (MapY1 -218), (MapX1 350))
$g.DrawLine($pDim, (MapY1 -108), (MapX1 184), (MapY1 -180), (MapX1 184))

# Labels on Left Panel
$g.DrawString("主水平剖面 (Z = +102 m，过 F2 处，与 2 km 远景左右方向一致)", $fSub, $brInk, $lx0 + 10, $ly0 + 8)
$g.DrawString("洞口侧 (+Y)", $fLblB, $brMuted, $lx0 + 12, (MapX1 210))
$g.DrawString("小行星外轮廓 (-Y，保持原状)", $fSmall, $brInk, (MapY1 -262), (MapX1 325))
$g.DrawString("前肩 (受光连续大面)", $fLblB, $brAmber, (MapY1 -215), (MapX1 292))
$g.DrawString("X ≈ +350 m", $fSmall, $brAmber, (MapY1 -225), (MapX1 308))
$g.DrawString("前肩内转侧面", $fLblB, $brRed, (MapY1 -175), (MapX1 258))
$g.DrawString("(转离恒星光形成暗面，原大宽 ~28 px)", $fSmall, $brRed, (MapY1 -175), (MapX1 274))
$g.DrawString("前肩棱线", $fSmall, $brRed, (MapY1 -212), (MapX1 356))
$g.DrawString("后壁起点(内折缝)", $fSmall, $brTeal, (MapY1 -176), (MapX1 168))
$g.DrawString("退开的后壁 (X ≈ +180..+194 m)", $fLblB, $brTeal, (MapY1 -150), (MapX1 153))
$g.DrawString("后壁外段被前肩遮挡", $fSmall, $brMuted, (MapY1 -236), (MapX1 200))
$g.DrawString("前后错开 ~165 m", $fLblB, $brRed, (MapY1 -60), (MapX1 262))
$g.DrawString("↑ 2 km 进港视线来向 (X=+2036 m)", $fSmall, $brBlue, (MapY1 -138), (MapX1 394))
$g.DrawString("↖ 恒星光 (方位 -10°)", $fSmall, $brAmber, (MapY1 -235), (MapX1 394))
$g.DrawString("灰虚线：原 Z=102 m 轮廓 (含 R-under-64 槽)", $fSmall, $brMuted, $lx0 + 12, (MapX1 372))

$g.ResetClip()

# ==================== RIGHT PANEL: 3-HEIGHT WIDTH VARIATION (F1 / F2 / F3) ====================
$g.DrawString("三高度断面对比：宽窄变化的天然断面", $fSub, $brInk, $rx0 + 12, $ry0 + 10)
$g.DrawString("上→中→下三段前肩棱线与内转侧面宽窄自然变化，避免平行直槽", $fSmall, $brMuted, $rx0 + 12, $ry0 + 30)

$levels = @(
    @{ title="F1 上段 (Z = +121 m)：前肩稍收，侧面窄 (~16 px)"; orig=$data.orig_z121_F1; sh=$data.shoulder_z121_F1; rw=$data.rear_z121_F1; top=122 },
    @{ title="F2 中段 (Z = +102 m)：前肩外探，侧面最宽 (~28 px)"; orig=$data.orig_z102; sh=$data.shoulder_z102; rw=$data.rear_z102; top=274 },
    @{ title="F3 下段 (Z = +78 m)：前肩内展，过渡至下颊 (~18 px)"; orig=$data.orig_z78_F3; sh=$data.shoulder_z78_F3; rw=$data.rear_z78_F3; top=426 }
)

$s2 = 1.28  # px/m for sub-panels
foreach ($lv in $levels) {
    $bx = $rx0 + 14; $by = $lv.top; $bw = $rw - 28; $bh = 136
    $g.DrawRectangle($pGrid, $bx, $by, $bw, $bh)
    $g.DrawString($lv.title, $fLblB, $brInk, $bx + 6, $by + 4)

    $g.SetClip((New-Object System.Drawing.Rectangle($bx, ($by + 20), $bw, ($bh - 22))))
    # Map Y from -115 (left) to -315 (right) -> 200m * 1.28 = 256 px (center nicely: start at -70..-330)
    $yl2 = -65.0; $xt2 = 145.0
    function MY2([double]$y) { return [float]($bx + 15 + ($yl2 - $y) * $s2) }
    function MX2([double]$x) { return [float]($by + 24 + ($x - $xt2) * 0.44) }

    foreach ($s in $lv.orig) { $g.DrawLine($pOrigDash, (MY2 $s[0][1]), (MX2 $s[0][0]), (MY2 $s[1][1]), (MX2 $s[1][0])) }
    foreach ($s in $lv.rw)   { $g.DrawLine($pRear,     (MY2 $s[0][1]), (MX2 $s[0][0]), (MY2 $s[1][1]), (MX2 $s[1][0])) }
    foreach ($s in $lv.sh)   { $g.DrawLine($pFront,    (MY2 $s[0][1]), (MX2 $s[0][0]), (MY2 $s[1][1]), (MX2 $s[1][0])) }
    $g.ResetClip()
}

# Verification box at bottom of Right Panel
$vBoxY = 572
$g.FillRectangle((New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(242, 246, 250))), $rx0 + 14, $vBoxY, $rw - 28, 52)
$g.DrawRectangle($pBorder, $rx0 + 14, $vBoxY, $rw - 28, 52)
$g.DrawString("734 m 机位核对：改动像素 = 0 px（完全落在右上画外）", $fLblB, $brTeal, $rx0 + 22, $vBoxY + 6)
$g.DrawString("外轮廓 / 洞口通路 / 左侧与下方 N1–N3 / 全部设备：均保持原状", $fSmall, $brInk, $rx0 + 22, $vBoxY + 28)

# Footer legend
$g.DrawString("图例：棕实线=前肩受光体量  |  红线=前肩内转侧面（暗面转折）  |  蓝绿实线=退开后壁  |  灰虚线=原 MAIN619 带槽轮廓  |  灰影=前肩遮挡区", $fSmall, $brInk, 24, $H - 28)

$bmp.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$bmp.Dispose()
Write-Output "Saved $outPath"
