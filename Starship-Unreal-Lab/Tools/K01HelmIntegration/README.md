# 红隼驾驶舱的修改入口

## 整舱源与玩家机位

继续制作时打开[整舱可编辑场景](../../Automation/Evidence/K01HelmIntegration/fit/K01-flightdeck-craft-r22.blend)。[本轮装配清单](../../Automation/Evidence/K01HelmIntegration/craft-r22/assembly.json)记录源文件指纹和各件归属。四块实时显示面沿用原驾驶眼点，门、玻璃和座位交互由红隼船体提供。

| 区域 | 修改入口 |
| --- | --- |
| 仪表台、风挡下沿、屏幕后支承、除雾口 | `craft/glare_detail.py`、`craft/r8_cockpit_returns.py`、`craft/r9_flightstation.py` |
| 左右操作台、握杆与开关、下柜、膝部与脚蹬 | `craft/wing_detail.py`、`craft/r8_cockpit_returns.py`、`craft/r9_flightstation.py` |
| 椅背、肩带、座轨、入口顶衬、后隔框、回风滤芯、侧壁扶手 | `craft/seat_back_detail.py`、`craft/r8_seat_entry.py`、`craft/r9_after_cabin.py`、`craft/r10_entry_handhold.py` |
| 顶灯压槽、顶衬到侧上柜、图袋兜底及束带、耳机托座 | `craft/r11_overhead.py`、`craft/r11_stowage.py`。后者补全右壁内表面，保留原检修孔。 |
| 右舷双出风口 | `craft/r12_service_well.py` 保留原球座中心与口径，在原开口内完成朝舱一侧的板面、折边和密封承口。[正面与四个斜向的检查](../../Automation/Evidence/K01HelmIntegration/craft-r12/well-check.json) |
| 漆面、橡胶、包布和金属 | `native/finish_cabin_r9.py`、`native/finish_cabin_r10.py`；[座面原始织纹尺度](../../Automation/Evidence/K01HelmIntegration/native-r9/seat-fabric-source.json) |
| 两侧工作面、窗柱和顶盖 | `craft/assemble_r19.py` 汇集工作面涂层、压合接缝、顶盖支承和转轴。 |
| 右侧风箱检修盖、航单和脚跟板 | `craft/assemble_r21.py` 恢复检修口到原墙三边之间的面，邻近两侧托盘沿用同种深冲漆。`craft/r20_finishes.py` 将航单沿纸面 UV 排印，两块脚跟板分别按各自滑动方向取粗糙度。 |
| 踏板凹口 | `craft/r22_pedal_deck.py` 接回原踏板的上下卷边。用 Blender 从 R21 场景运行 `craft/assemble_r21.py -- 22` 即可重建。 |
| 光照、屏幕运行及复拍 | [装船和机位工具](../IntegratedDeparture)。`seat_lighting.py` 记录机顶前灯带，`cockpit_views.py` 拍正座、座后、左右、脚舱、顶衬及后隔框。 |

接续部署时以[工程当前版本](../../Docs/当前版本.md)和对应安装回执为准。下面保留旧版装配方法，便于回看曾交付的模型和原机位照片。

## R7 桌面基线

桌面版 R7 的[可编辑装船场景](../../Automation/Evidence/K01HelmIntegration/fit/K01-flightdeck-craft-r7-finish.blend)分为三个新增总成。主屏遮光罩、四只除雾口和风挡脚座在 `craft/glare_detail.py`，左右操纵台在 `craft/wing_detail.py`，椅背和肩带在 `craft/seat_back_detail.py`。从下面的 R6 装船源运行 `craft/assemble.py` 可重新生成三组零件。项目原场景仍可作为改前对照。

增量导入使用 `native/build_detail.py --blend <新源> --out <独立版本目录>`。实机复拍使用 `stage_client.py <该目录>/cooked_patch --trial craft-r7 --port haven --height 1080 --views pilot-workspace-clean over-shoulder-clean brow-detail-clean demist-service-clean walk-in-clean`。改了风挡或屏幕附近的零件，可以用 Blender 运行 `craft/verify_install_fit.py -- <该目录>` 核对原件间隙。

[可编辑装船场景](../../Automation/Evidence/K01HelmIntegration/fit/K01-line-flightdeck-glass-fit.blend) 保留单个零件、父子关系、材质节点和原相机。左右侧台和前窗下角的避让已写在这份源模型上。[原展示场景](../../Automation/Evidence/K01HelmClayOptions/k01-line-cockpit/K01-line-flightdeck.blend) 供同机位比对。修改椅子、侧台等局部时，沿用原对象与材质名称。[对象对应表](../../Automation/Evidence/K01HelmIntegration/native-r6/source-map.json) 记录每个对象进入哪个游戏网格及其三角面范围。[椅面材质表](../../Automation/Evidence/K01HelmIntegration/native-r6/seat-fabric-source.json) 记录织纹的实际尺度、绒面和凹凸。游戏按总成加载，同一总成里的对象仍可在 Blender 单独编辑。

1. 保留当前源文件作回退，在副本上编辑。使用 Blender 的船体厘米坐标。游戏坐标的 Y 方向与 Blender 相反，导出过程负责换算。原风挡玻璃、活动门和进出座位的位置由现有飞船提供。
2. 把环境变量 `K01_NATIVE_OUT` 指向 `Automation/Evidence/K01HelmIntegration` 下的新版本目录。运行 `native/build_native.py --from-blend <修改后文件>` 重新导出并烘制。修正版场景的 `k01_source_root` 指向原始表面贴图库。屏幕四角及材质取自驾驶舱模型，实时内容由 `WayfarerInstrument225.h` 和 `WayfarerKestrelDisplayFace.inl` 绘制在模型的液晶层上。
3. 改动座椅或台面轮廓时，核对 `fit/` 下的视线、入口和玩家碰撞检查。修改 `stage_client.py` 的装配清单生成逻辑，或更新它读取的接触盒。相机和光线相同的实机图用来检查改动范围。
4. `build_client.py` 编译隔离 Shipping 客户端。`stage_client.py <cooked_patch目录> --verify-flightdeck` 在北辰检查进舱、座位、仪表和离港，在启明港保留五张 1080p 原片。仅改局部时可用 `--views` 选择受影响的机位。验收后用 `--sync-editor` 将对应版本的原生资产和装配清单同步回项目，供后续正常构建使用。

R7 发布时使用 `native-r7-finish`，有 41 个总成、四块实时屏和 13 个设备阻挡盒。[该版装配清单](../../Automation/Evidence/K01HelmIntegration/craft-r7/playable/Windows/WayfarerCandidate/Content/Vessels/K01/flightdeck.json)和此前用于比对的 R6 源与实拍均留在原目录。

[正式程序源码选择](../../Automation/Evidence/K01HelmDesktop/production/production-selection.json) 记录沿用的上一版外壳、起落架、货运和桌面存档代码。[安装回执](../../Automation/Evidence/K01HelmDesktop/normal/installed.json) 对应的上一版程序在同目录的 `rollback-1002-program`。驾驶舱已用普通客户端从原舱门进舱、入座并离港，见[北辰离港实拍](../../Automation/Evidence/K01HelmDesktop/normal/shipping/720/departed.png) 和[桌面程序启明港驾驶位实拍](../../Automation/Evidence/K01HelmDesktop/desktop-smoke/haven/1080/pilot-workspace-clean.png)。验证使用独立测试档。
