param([string]$Zone='H07R2')
$ErrorActionPreference='Stop'
$lab=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$root=Join-Path $lab 'Automation/Evidence/K01Interior1032'
$before=Join-Path $root 'utensil-M02R2-H06R3-C02/haven/1080'
$after=Join-Path $root "utensil-M02R2-$Zone-C02/haven/1080"
$b=Join-Path $root 'fitting-M02R2-H06R3-C02/haven/1080'
$a=Join-Path $root "fitting-M02R2-$Zone-C02/haven/1080"
$out=[IO.Directory]::CreateDirectory((Join-Path $root "review/$Zone")).FullName
. (Join-Path $PSScriptRoot 'inspection_pair.ps1')
New-InspectionPair 'galley' $before $after 'H06 R3' $Zone @(
 @('hab-80-port','通道站姿。保留原来备餐和卧铺之间的空间，观察整组器具在正常距离下的轮廓。',(,@(37,141,319,119))),
 @('sink-detail','走到备餐台前。锅柄从锅侧抬起，汤勺和锅铲往右移，水龙头朝槽内弯回。',@(@(109,121,329,128),@(466,85,160,136)))
)
New-InspectionPair 'pot' $b $a 'H06 R3' $Zone @(
 @('lid-detail','锅盖改成双脚提梁，盖沿落在卷口上。锅柄从两处铆接座汇入隔热握把。',@(@(107,15,254,140),@(368,158,336,142))),
 @('grip-above','从上看，锅底落在原灶圈内，手柄与后方罐架分开。',(,@(182,85,404,154)))
)
New-InspectionPair 'mixer' $before $after 'H06 R3' $Zone @(
 @('tap','保留原进水口，重做阀体、转动接缝和向上挑起的扳柄。',(,@(226,78,356,293))),
 @('rack','沥水杆两端收进弹性套，左右按槽沿的高度分别落脚。',(,@(71,134,672,196)))
)
New-InspectionPair 'wall' $before $after 'H06 R3' $Zone @(
 @('utensils','挂钩绕过横杆，下接握柄。铲面弯向前缘，三道圆端长孔贯穿铲面。',(,@(170,82,228,291))),
 @('canisters','三个罐盖沿口有防滑纹，提环放平收在盖面，保留前挡杆。',(,@(180,64,437,269)))
)
New-InspectionPair 'inlet' $b $a 'H06 R3' $Zone @(
 @('valve-side','侧看扳柄与阀轴的连接，底座收进原台面。',(,@(265,117,365,268))),
 @('aerator','低机位看出水嘴。外套筒下沿向内回折，里面是两层交错的滤网。',(,@(215,44,251,249)))
)
