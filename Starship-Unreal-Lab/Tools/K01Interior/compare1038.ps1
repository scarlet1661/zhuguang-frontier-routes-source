$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../Automation/Evidence/K01Interior1032')).Path
$out=[IO.Directory]::CreateDirectory((Join-Path $root "review/H19-H22")).FullName
. (Join-Path $PSScriptRoot 'inspection_pair.ps1')
function Get-HabView($key,$id) {
    Join-Path $root "$key-M02R2-H08R3DHab14F18K$id-C02/haven/1080"
}
New-InspectionPair 'surfaces' (Get-HabView tour '') (Get-HabView tour '19B') 'H18K' 'H19 B' @(
 @('galley','灯光和几何保持一致。比较柜门漆面的高光和金属台面拉丝的方向。',@(@(199,7,345,125),@(159,221,397,66))),
 @('seated','坐下看餐桌。比较釉面杯碗的反光与屏幕边框、按键的反光。',@(@(468,338,222,107),@(194,142,289,180)))
)
New-InspectionPair 'lights' (Get-HabView tour20A '19B22B') (Get-HabView tour20B '19B22B') 'H20 A' 'H20 B' @(
 @('galley','压低原有点光源的亮度。吊柜下缘重新分得出折面，水槽的翻边也清楚了。',@(@(201,94,342,79),@(382,213,172,66))),
 @('port-wall','床底灯只照脚边，床下柜门保留分缝，床头阅读灯仍照向枕边。',@(@(431,297,317,103),@(410,177,77,80)))
)
New-InspectionPair 'bed' (Get-HabView tour20A '19B') (Get-HabView tour20A '19B22B') '原床品' '新床品初装' @(
 @('berth','个人 Claude 制作的枕套与枕芯分开装配。被沿按床垫轮廓下垂，右端留出帘脚。',@(@(33,275,207,107),@(244,269,500,164))),
 @('pillow','从床头检查被面、缝线和床尾垂边。此时枕头和被面还偏薄。',@(@(186,252,396,184),@(601,259,150,170)))
)
New-InspectionPair 'loft' (Get-HabView tour20B '19B22B') (Get-HabView tour20B '19B22C') '新床品初装' 'H22 C' @(
 @('berth','增加枕芯中央的厚度，四角自然收薄。抬起被面填充层，保留受重力下垂的软边。',@(@(36,272,215,113),@(255,270,424,147))),
 @('from-hold','回到通道看卧铺轮廓。枕芯和枕套一起变形，床垫上的支承面不动。',@(@(4,257,116,64),@(120,238,132,70)))
)
$a=Get-HabView appliancefit220B '19B22C'
$b=Get-HabView appliancefit220B '19B22C21C'
New-InspectionPair 'galley' $a $b 'H22 C' 'H21 C' @(
 @('belt-back','吊柜下沿。移除穿出灯裙的旧管件，保留两扇门之间的开启缝。',@(@(334,90,120,112),@(184,206,410,60))),
 @('high-open','冷藏柜。保留原有内胆和门架，沿搁板压出金属包边，背面回风口有了固定边框。',@(@(281,12,144,57),@(265,233,252,53)))
)
New-InspectionPair 'inside' $a $b 'H22 C' 'H21 C' @(
 @('rail-open','上柜打开后，沿层板前缘检查折回边，后方补上层板承托角条。',@(@(135,175,334,92),@(499,162,268,87))),
 @('lug-open','从铰链一侧看固定座和止口。门封留在柜体一边，原来架上的碗碟保持原位。',@(@(228,150,92,107),@(282,260,295,58)))
)
$a=Get-HabView appliancefit220B '19B22C21C'
$b=Get-HabView appliancefit220C '19B22C21C22DEF'
New-InspectionPair 'cold-liner' $a $b '旧内胆' '新内胆' @(
 @('high-open','冷藏柜开门。压低层板反光，门衬压出两道浅筋，外圈密封条沿圆角收口。',@(@(252,44,271,245),@(547,59,211,284))),
 @('liner-open','从炉台侧看门架。检查卷边、压筋和端头，内胆两侧保留调整层高的导槽。',@(@(421,107,154,141),@(205,17,193,155)))
)
