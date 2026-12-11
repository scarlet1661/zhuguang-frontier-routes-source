$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../Automation/Evidence/K01Interior1032')).Path
$out=[IO.Directory]::CreateDirectory((Join-Path $root "review/H23-H24")).FullName
. (Join-Path $PSScriptRoot 'inspection_pair.ps1')
function Get-HabView($key,$id) {
    Join-Path $root "$key-M02R2-H08R3DHab14F18K19B22C21C22DEF$id-C02/haven/1080"
}
$a=Get-HabView pass43 '23D'
$b=Get-HabView pass43 '23D24A'
New-InspectionPair 'passage' $a $b '原通道' 'H24 A' @(
 @('fwd-foot','驾驶舱门柱脚沿原立柱折回，在踢脚条前收口，通道宽度保持不变。',(,@(241,136,283,190)),@(524,366)),
 @('channel','左舷线槽加了贴顶吊卡，灯条周围有了遮光边。',@(@(209,72,215,317),@(518,19,171,240)),@(386,253))
)
New-InspectionPair 'meal' (Get-HabView meal42 '') (Get-HabView meal42 '23E24A') '原餐桌' 'H23 E' @(
 @('dish','杯壁和碗口重新成形，餐叉搭在碗沿上。米饭、煎蛋与配菜沿用原模型。',@(@(6,49,161,207),@(188,86,471,255))),
 @('support','桌下折撑的转轴加上衬套和销头，支撑杆在桌缘下方收口。',@(@(271,56,194,130),@(642,14,104,165)))
)
New-InspectionPair 'returns' (Get-HabView pass43 '23D24A') (Get-HabView pass43 '23E24B') 'H24 A' 'H24 B' @(
 @('hold-foot','货舱门柱脚下的黑楔改成一块往甲板卷回的端坡，坡面停在原通道外。',(,@(293,145,195,125)),@(510,488)),
 @('fwd-lintel','顶墙交界改成与内衬同色的折弯件，保留天花板下的自然阴影。',(,@(41,69,709,312)),@(607,294))
)

