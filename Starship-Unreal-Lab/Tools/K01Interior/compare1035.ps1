param([string]$Zone='H08R3D')
$ErrorActionPreference='Stop'
$lab=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$root=Join-Path $lab 'Automation/Evidence/K01Interior1032'
$before=Join-Path $root 'appliance-M02R2-H08R2-C02/haven/1080'
$after=Join-Path $root "appliance-M02R2-$Zone-C02/haven/1080"
$out=[IO.Directory]::CreateDirectory((Join-Path $root "review/$Zone")).FullName
. (Join-Path $PSScriptRoot 'inspection_pair.ps1')
New-InspectionPair 'front' $before $after 'H08 R2' 'H08 R3' @(
 @('upper','关门看吊柜。门面沿四周浅压收边，拉手附近的擦痕随光线显现。',(,@(105,84,580,209))),
 @('body','水槽柜和上柜沿用同一套烤漆，关门后柜内灯熄灭。',(,@(466,131,260,275)))
)
New-InspectionPair 'open' $before $after 'H08 R2' 'H08 R3' @(
 @('upper-half','左门半开。左侧灯随开度渐亮，右门仍关着。',(,@(107,59,305,253))),
 @('both','两扇门全开。看层板的投影、叠碗的釉边和右侧金属罐的反光。',(,@(128,60,541,251)))
)
New-InspectionPair 'lower' $before $after 'H08 R2' 'H08 R3' @(
 @('sink-open','水槽下柜。灯藏在前沿，观察排水弯和清洁瓶落在背板与托篮上的影子。',(,@(173,57,429,376))),
 @('oven-open','烤箱全开。内胆照明跟随炉门角度，网架和接油盘保留原位。',(,@(119,65,483,295)))
)
$detailBefore=Join-Path $root 'controls8-M02R2-H08R2-C02/haven/1080'
$detailAfter=Join-Path $root "controls8-M02R2-$Zone-C02/haven/1080"
New-InspectionPair 'detail' $detailBefore $detailAfter 'H08 R2' 'H08 R3' @(
 @('left-hinge','柜门内侧。上下两组合页共轴，安装翼分别固定在门背和柜框。',(,@(291,14,178,366))),
 @('left-hinge','原图局部。看门背螺钉的沉孔、合页安装翼与陶碗的釉边。',@(@(55,51,222,203),@(537,22,251,332)),@(750,619))
)

New-InspectionPair 'ware' $before $after 'H08 R2' 'H08 R3' @(
 @('both','左侧原图局部。米白和青釉分开，碗沿有细线，碗底落在圈足上。',(,@(115,160,561,166)),@(315,372)),
 @('both','右侧原图局部。金属罐的翻边、盖下密封圈和搭扣各有不同的反光。',(,@(82,142,557,195)),@(943,370))
)
