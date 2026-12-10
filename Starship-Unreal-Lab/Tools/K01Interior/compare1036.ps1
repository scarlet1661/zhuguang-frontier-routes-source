param([string]$Zone='H08R3DHab14F')
$ErrorActionPreference='Stop'
$lab=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$root=Join-Path $lab 'Automation/Evidence/K01Interior1032'
$before=Join-Path $root 'tour-M02R2-H08R3D-C02/haven/1080'
$after=Join-Path $root "tour-M02R2-$Zone-C02/haven/1080"
$out=[IO.Directory]::CreateDirectory((Join-Path $root "review/$Zone")).FullName
. (Join-Path $PSScriptRoot 'inspection_pair.ps1')
New-InspectionPair 'passage' $before $after 'H08 R3D · 隔离' 'H14' @(
 @('from-helm','从驾驶舱回看。沿用原来的黄线，过道改为分段防滑甲板，检修盖和提手落在各自的板内。',@(@(220,240,247,205),@(128,114,136,119))),
 @('from-hold','从货舱看向驾驶舱。门柱和下部进风格栅一起收边，顶板分缝避开原有照明和检修口。',@(@(282,89,215,247),@(45,15,223,90)))
)
New-InspectionPair 'mess' $before $after 'H08 R3D' 'H14' @(
 @('starboard-wall','从对侧看餐桌区。椅脚加转轴、套管和脚踏，气闸窗加压圈，门面随门扇一起移动。',@(@(271,278,156,161),@(485,53,214,299))),
 @('dining','桌板前沿沿用原有高度，补齐封边、加热板密封边、平板支撑和航线屏上部散热口。',@(@(60,226,486,151),@(286,109,192,44)))
)
New-InspectionPair 'sleep' $before $after 'H08 R3D' 'H14' @(
 @('berth','被子靠床沿自然下垂，枕面、书脊和束帘分别重做，帘脚让开被面。',@(@(33,266,492,165),@(498,137,155,92),@(677,58,117,368))),
 @('pillow','从枕边看被子。织纹随布面起伏，深色格线在折返处跟着弯曲。',(,@(168,221,591,220)))
)
New-InspectionPair 'lockers' $before $after 'H08 R3D' 'H14' @(
 @('hab-m100-starboard','收纳架位于配电盒旁，双层架各有挡杆，原气闸把手和控制器保留。',@(@(438,87,130,196),@(30,43,316,380))),
 @('from-helm','从日常视距看后壁。收纳架和灭火瓶分居门洞两侧，门边留出握持和通行空间。',@(@(80,35,176,225),@(556,61,145,190)),@(425,349))
)

$oldClose=Join-Path $root 'reach36-M02R2-H08R3D-C02/haven/1080'
$newClose=Join-Path $root "reach36-M02R2-$Zone-C02/haven/1080"
New-InspectionPair 'kit' $oldClose $newClose 'H08 R3D · 隔离' 'H14' @(
 @('rack','上层是带提环的软包，下层收两只硬箱。右侧原有急救箱保留，两个安装框之间留有空隙。',(,@(208,18,315,410))),
 @('bracket','瓶身改用石墨蓝，补齐固定箍、压把、软管与壁面背板。',(,@(309,48,242,394)))
)
New-InspectionPair 'edge' $oldClose $newClose 'H08 R3D · 隔离' 'H14' @(
 @('curtain','下摆在床垫外侧收短。被沿绕过床垫圆角向下弯，留出帘脚间距。',(,@(33,121,477,300))),
 @('threshold','从低处看中段检修盖。旧白板和四个螺钉一起撤下，提手与周围的防滑板分开。',(,@(120,60,563,277)))
)
New-InspectionPair 'fittings' $oldClose $newClose 'H08 R3D · 隔离' 'H14' @(
 @('foot','椅脚沿用原宽度，外侧增设轴肩和锁定连杆，前端加包胶脚踏。',(,@(238,157,339,290))),
 @('console','散热口收在屏幕背壳上，避开原屏幕和上方灯架。',(,@(161,133,468,87)))
)

New-InspectionPair 'trusses' $oldClose $newClose 'H08 R3D · 隔离' 'H14' @(
 @('truss-right','右侧。原斜管偏离托臂，重做后接到墙座的双耳和穿销上。',(,@(137,100,306,303))),
 @('truss','左侧。墙上支座与桌板下的承托共用一条中心线，保留原有弧形托臂。',(,@(241,63,357,348)))
)
