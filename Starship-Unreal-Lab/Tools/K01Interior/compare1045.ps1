$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../Automation/Evidence/K01Interior1032')).Path
$out=[IO.Directory]::CreateDirectory((Join-Path $root "review/H25-H26")).FullName
. (Join-Path $PSScriptRoot 'inspection_pair.ps1')
function Get-ContactView($key,$id) {
    Join-Path $root "$key-M02R2-H08R3DHab14F18K19B22C21C22DEF23E24B$id-C02/haven/1080"
}
New-InspectionPair 'contact' (Get-ContactView use45 '') (Get-ContactView use45 '25AB') 'H24 B' 'H25 B' @(
 @('tap-neck','少量水渍留在龙头底座朝水槽的一侧。远离底座的台面保留拉丝纹。',(,@(148,173,506,201)),@(580,350)),
 @('threshold','甲板凸点的顶面增加磨光，凹处仍偏哑光。正常距离下，走道中间和两边的差别还很轻。',(,@(53,105,692,287)),@(482,606))
)
New-InspectionPair 'cloth' (Get-ContactView folds47 '25AB') (Get-ContactView folds47 '25AB47CD') '原织物' 'H22 重新装配' @(
 @('rail','毛巾两层顺着挂杆垂下，长边补锁边。绕杆处加了 0.09 毫米的径向调整。',(,@(233,52,395,374))),
 @('hooks','帘头改用短挂钩和夹片接回原滑环，帘布在夹片之间收褶。',(,@(66,112,650,218))),
 @('skirt','保留绑带和床的位置，重新分配下摆褶量，检查帘脚与被角之间的距离。',(,@(252,74,272,267)))
)

