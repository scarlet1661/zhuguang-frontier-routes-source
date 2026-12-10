# Build QA contact sheets from untouched full-frame Shipping captures.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$lab = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$root = Join-Path $lab 'Automation/Evidence/K01Interior1030'
$before = Join-Path $lab 'Automation/Evidence/ShipInteriorSurvey1209/shots/haven/1080'
$after = Join-Path $root 'fit2-M02R2-H03R2-C02/haven/1080'
$first = Join-Path $root 'fit-M02R2-H03-C01/haven/1080'
$out = [IO.Directory]::CreateDirectory((Join-Path $root 'review')).FullName
. (Join-Path $PSScriptRoot 'inspection_pair.ps1')
New-InspectionPair 'habitat' $before $after 'R34' 'H03 R2' @(
 @('hab-80-port','厨房吊柜上沿嵌入百叶，台沿加金属收边。水槽与枕边之间加了扶手，墙顶的黑斑已消退。',@(@(52,20,252,65),@(350,27,116,226))),
 @('hab-250-port','卧铺增加三格软袋，右端给书架留了一点照明，保留床头灯的暖色光池。',@(@(300,89,218,78),@(496,202,115,99)))
)
New-InspectionPair 'mess' $before $after 'R34' 'H03 R2' @(
 @('hab-250-starboard','桌面上方装入带端座的阅读灯，桌下的承力肋接回舱壁。气闸内门加了两侧嵌件。',@(@(275,112,260,78),@(521,100,211,274))),
 @('hab-fwd-look-aft','从驾驶舱门口看向船尾，顶板、门楣、过道地板和两侧壁面一起装配。',@(@(113,3,571,90),@(213,300,366,142)))
)
New-InspectionPair 'hold' $before $after 'R34' 'C02' @(
 @('hold-500-starboard','货位牌由两只挂座接回肋架，两侧加了折边。下方留出货位和地轨。',@(@(379,100,202,107),@(170,170,135,180))),
 @('hold-500-port','同一货载下，左舷墙板补固定件，货箱上能看到随装载状态变化的束带。',@(@(498,161,288,260),@(57,61,163,193)))
)
New-InspectionPair 'review' $first $after 'H03' 'H03 R2' @(
 @('berth-near','同一枕边近景，调整了袋边、袋口和书架照明。',@(@(217,95,305,101),@(564,190,221,164))),
 @('loaded-starboard','在同一批 18 U 测试货下，牌面补挂座，并修正测试账本。空余容量应为 6 U。',@(@(376,106,201,109),@(31,174,266,217)))
)
