param([Parameter(Mandatory=$true)][string]$Zone)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../Automation/Evidence/K01Interior1032')).Path
$out=[IO.Directory]::CreateDirectory((Join-Path $root "review/$Zone")).FullName
. (Join-Path $PSScriptRoot 'inspection_pair.ps1')
function Get-HabView($key,$id='H08R3DHab14F') {
    Join-Path $root "$key-M02R2-$id-C02/haven/1080"
}
$a=Get-HabView probe37
$b=Get-HabView probe37 $Zone
New-InspectionPair 'station' $a $b 'H14' 'H18' @(
 @('stow','从气闸看工作台。显示器用双臂固定在后壁，侧面插座带防尘盖，抽屉下方补齐支承。',@(@(316,55,181,141),@(263,194,292,229))),
 @('toward-aft','从过道回看。收纳架与工作台之间加了装配立边，门边把手改成两端折回、留出握持空间的弯管。',@(@(129,46,100,330),@(448,216,42,149)))
)
$a=Get-HabView tour
$b=Get-HabView tour $Zone
New-InspectionPair 'mess' $a $b 'H14' 'H18' @(
 @('hab-250-starboard','餐桌上方。回风格栅和可拆检修盖共用一圈折边，灯座单独固定在舱壁上，右边的照片补了衬底。',@(@(263,45,309,97),@(307,140,210,41),@(426,201,115,75))),
 @('from-hold','货舱往前看。驾驶舱门牌恢复完整，两边的护条、门把和下部通风口顺着门洞安装。',@(@(240,124,102,193),@(464,143,102,173)))
)
New-InspectionPair 'berth' $a $b 'H14' 'H18' @(
 @('berth','床头灯补了环形底座和调光键模型。三只布袋重新做了袋口垂坠和滚边。',@(@(134,171,68,112),@(249,66,229,63))),
 @('pillow','从枕边看，书架挡杆沿书脊下部折回，两只套脚落在搁板上，右边的胶带卷另有一对弹性夹。',@(@(427,142,168,114),@(76,0,240,83)))
)
$a=Get-HabView probeside H08R3DHab14F18A
$b=Get-HabView probeside $Zone
New-InspectionPair 'details' $a $b 'H18 首版' 'H18 修订' @(
 @('monitor','侧看屏幕。后壳分出前后两片，散热槽与紧固件沿侧面排布，转臂在屏幕后方。',@(@(349,93,148,200),@(369,287,85,49))),
 @('below','从台下看。托架统一为深色折板，左边接气闸侧壁，右边接后壁。',@(@(241,187,160,191),@(426,170,256,177)))
)
