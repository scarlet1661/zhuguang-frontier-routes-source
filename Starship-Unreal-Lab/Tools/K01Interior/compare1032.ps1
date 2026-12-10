param([string]$Zone='H06R3')
$ErrorActionPreference='Stop'
$lab=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$root=Join-Path $lab 'Automation/Evidence/K01Interior1032'
$before=Join-Path $lab 'Automation/Evidence/K01Interior1031/trim-M02R2-H05R2-C02/haven/1080'
$probe=Join-Path $lab 'Automation/Evidence/K01Interior1031/proberail-M02R2-H05R2-C02/haven/1080'
$after=Join-Path $root "trim-M02R2-$Zone-C02/haven/1080"
$out=[IO.Directory]::CreateDirectory((Join-Path $root "review/$Zone")).FullName
. (Join-Path $PSScriptRoot 'inspection_pair.ps1')
New-InspectionPair 'galley' $before $after 'H05 R2' $Zone @(
 ,@('hab-80-port','通道站姿。吊柜接到顶棚，台面右侧保留原挂杆，手巾绕过挂杆再垂下。',@(@(70,15,251,78),@(330,261,61,122)))
)
New-InspectionPair 'cloth' $probe $after 'H05 R2' $Zone @(
 @('rail-front','新布从圆杆上方绕过，外层比内层长约十厘米。杆座也补上了压环。',(,@(257,65,306,383))),
 @('rail-end','从侧面看布料回折，织边和下摆顺着褶皱走。',(,@(272,56,222,389)))
)
New-InspectionPair 'metal' $probe $after 'H05 R2' $Zone @(
 @('enamel','柜门按原有轮廓覆漆，拉手周围的光泽和大面分开处理。',(,@(117,72,638,283))),
 @('bowl','沿龙头、槽底和沥水区分布水印及擦拭痕迹，切配区保持干净。',(,@(204,72,510,311)))
)

New-InspectionPair 'back' $before $after 'H05 R2' $Zone @(
 ,@('sink-detail','洗剂瓶用固定环锁在后壁，出液嘴朝槽边，和龙头、右手边的挂杆分开。',(,@(640,97,106,126)))
)
$controls=Join-Path $root "controls-M02R2-$Zone-C02/haven/1080"
if(Test-Path -LiteralPath (Join-Path $controls 'verified.json')){
    New-InspectionPair 'wheels' $controls $controls '操作前' '操作后' @(
      @(@('dial-home','dial-page'),'隔离客户端合成输入。瞄准内侧旋钮切换货舱页，已装 18 U，余量 6 U。',(,@(263,7,499,230))),
      @(@('dial-full','dial-night'),'同机位把外侧旋钮调暗两档。只改变墙屏亮度，保留桌面平板和舱内照明。',(,@(316,6,477,230)))
    )
}

New-InspectionPair 'finish' $probe $after 'H05 R2' $Zone @(
 @('enamel','原尺寸局部。把手附近多了擦亮区，大面保留细漆纹，平面和倒角分开受光。',(,@(353,42,394,342)),@(1115,225)),
 @('bowl','原尺寸局部。灯光扫过槽壁，可见横向拉丝和不规则的擦痕。',(,@(199,38,505,309)),@(792,0))
)
