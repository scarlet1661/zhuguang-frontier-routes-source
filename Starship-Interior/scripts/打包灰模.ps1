$ErrorActionPreference='Stop'
$project=Split-Path -Parent $PSScriptRoot
$info=[Diagnostics.ProcessStartInfo]::new()
$info.FileName=Join-Path $project 'tools/godot/Godot_v4.7.2-stable_win64.exe'
$info.WorkingDirectory=$project
$info.UseShellExecute=$false;$info.CreateNoWindow=$true;$info.WindowStyle=[Diagnostics.ProcessWindowStyle]::Hidden
$info.Arguments='--headless --path . --script scripts/pack.gd --log-file artifacts/airlock-v34/preview-pack.log -- --blockout-preview --pack-output=res://build/port-blockout/Wayfarer.pck'
$process=[Diagnostics.Process]::Start($info)
if(-not $process.WaitForExit(30000)){throw 'Preview pack still running; inspect pack.log'}
if($process.ExitCode -ne 0){throw 'Preview packaging failed'}
$target=Join-Path $project 'build/port-blockout'
Copy-Item -LiteralPath $info.FileName -Destination (Join-Path $target 'Wayfarer.exe')
Copy-Item -LiteralPath (Join-Path $project 'GODOT-LICENSE.txt') -Destination $target
@'
逐光 · 港区结构与材质预览 v0.34

双击 Wayfarer.exe，点击开始登舰，按 V 看整船；右键环绕、滚轮缩放。
沿已确认灰模布局打磨：沿现有墙板的接缝密封、局部补漆、齐平检修口、检查标记与接触磨损。
登船口统一蓝灰漆面、包边、护板、踏步与柔和导向灯；原驾驶、订单、交易、冷链仍可体验。
一键前往目的地仍会自动离站、巡航、停靠，一键卸货结算。

本预览默认启用新港区，不需要命令行参数。
它使用“逐光 · 港区灰模预览”的独立进度，不读写正式版存档。
桌面“逐光 - 太空运输”已更新为 v0.34 正式版；此预览仍使用独立进度。
站区入口仍是陈设，没有新的城市内部或步行探索区。
'@ | Set-Content -LiteralPath (Join-Path $target '灰模预览说明.txt') -Encoding utf8
'Independent preview ready: build/port-blockout/Wayfarer.exe'


