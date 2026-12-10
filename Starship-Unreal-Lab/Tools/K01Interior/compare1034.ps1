param([string]$Zone='H08R2')
$ErrorActionPreference='Stop'
$lab=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$root=Join-Path $lab 'Automation/Evidence/K01Interior1032'
$before=Join-Path $root 'appliance-M02R2-H07R2-C02/haven/1080'
$after=Join-Path $root "appliance-M02R2-$Zone-C02/haven/1080"
$out=[IO.Directory]::CreateDirectory((Join-Path $root "review/$Zone")).FullName
. (Join-Path $PSScriptRoot 'inspection_pair.ps1')
New-InspectionPair 'cabin' $before $after 'H07 R2' $Zone @(
 @('room','通道站姿。吊柜把手收向中缝，烤箱和水槽柜嵌在同一个下柜里。',@(@(163,47,437,108),@(243,316,315,123))),
 @('body','柜体正面。看烤箱与水槽柜之间的分缝、门边折返和拉手安装座。',(,@(223,146,500,264)))
)
New-InspectionPair 'cooktop' $before $after 'H07 R2' $Zone @(
 @('hob','电磁炉。两组灶区各有定位线和触控刻度，锅仍落在左侧灶圈上。',(,@(112,42,621,380))),
 @('fascia','烤箱面板。左侧是加热模式，右侧是 1–8 档，两个旋钮能独立转动。',(,@(64,90,661,191)))
)
New-InspectionPair 'oven' $before $after 'H07 R2' $Zone @(
 @('oven-half','烤箱半开。门背压条和玻璃一起翻下，金属网架留在内胆里。',(,@(118,77,492,354))),
 @('oven-open','烤箱全开。上层网架由侧轨支承，底部放接油盘，后壁是热风循环护网。',(,@(115,82,487,294)))
)
New-InspectionPair 'cupboards' $before $after 'H07 R2' $Zone @(
 @('both','吊柜。原来的两扇固定门可以向外开，层板前沿有挡杆，碗和罐分层收纳。',(,@(114,36,565,258))),
 @('sink-open','水槽下柜。门向左开，排水弯、两路供水和清洁用品托篮分开布置。',(,@(167,78,427,355)))
)
$controls=Join-Path $root "controls8-M02R2-$Zone-C02/haven/1080"
New-InspectionPair 'dials' $controls $controls '起始位' '转两档' @(
 @(@('back0','mode2'),'左旋钮。指针从起点转过两格，右旋钮保持原位。',(,@(276,109,237,244))),
 @(@('heat0','heat2'),'右旋钮。从起点转到第 2 档，刻度和面板固定，旋钮单独转动。',(,@(281,108,239,239)))
)
