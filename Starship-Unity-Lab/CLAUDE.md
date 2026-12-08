# Claude 接手入口：逐光 Unity 美术

## 最新分工：Claude 制作美术，Codex 负责代码与整合

用户要求后续由 Codex 推进代码和验证，缺失美术资源交给 Claude。每次开始先读 `Docs/ArtRequests.md` 的资产契约及共享日志中的同任务ID/文件占用；领取后记录，交付可编辑源、Unity资源、GUID/枢轴变化清单、检查证据与提交SHA。不要顺手改运行玩法、碰撞、存档或公共检查代码；所需代码支持写进共享日志交回 Codex。美术制作仍遵守既有授权，CL-114 方案阶段不自动变成全船替换授权。

单一总日志与保留存档约束同样适用于 Claude；遇到实际版本/契约不一致先记录再协调，不覆盖他人的未提交工作。`Docs/ArtRequests.md` 是给本机 Claude 阅读的工作材料，不表示已自动向 Claude 聊天发送或调用模型。

先读本目录 AGENTS.md、README.md，再读 `../Starship-Interior/docs/并行开发.md` 顶部当前任务和 `Docs/MigrationContract.md`。共享日志是唯一进度账本；Codex 与 Claude 都须记录修改范围、验证、未完成项、提交 SHA 和交接，不另建私人进度日志。当前已由 MAIN-111 验收并发布 CL-110 的两处浅底标签及等比例全屏导览图，承接 MAIN-110 的 UI 和 MAIN-102 的走廊资源；精确基线与证据见 `../Starship-Interior/artifacts/label-map-acceptance-v111/checkpoint.json`。MAIN-098 为此前稳定性基线，原证据保留。

## 当前状态与边界

**工程当前 MAIN-117 / CL-114 P1b（含9611d7d返修）**：191件生活区降顶已安装，共面接缝修复已通过Envelope；Presentation34/Transit63/Corridor13及两门132姿态检查通过。只换两件可见网格，Prefab/灯位/碰撞/交互/动画/存档不变。可在Wayfarer场景Play查看，GPU观感待用户确认。桌面仍182959，未重新发布。证据 `../Starship-Interior/artifacts/habitat-install-v117/fix/checkpoint.json`，原始失败报告保留。不要重复移灯或继续P2。

当前为 **MAIN-114**：已验收 CL-113 `7023c60`（用户确认记录`21f8d8b`），桌面及Unity.vbs启动 **Candidate-20261021-182959**。侧窗下角亮缝由外部推进器n01889穿入内衬导致；仅替换该可见网格，裁去穿入部分，已撤回压条方案。碰撞/玻璃/材质/灯光/玩法不变。39项主控核验通过，候选原始三次运行各592/592通过；用户Play确认与GPU未验细项见共享日志。检查点 `../Starship-Interior/artifacts/cockpit-seam-acceptance-v114/checkpoint.json`；下方MAIN-113为历史发布。

此前 **MAIN-113**：Claude CL-112 `6277082`（确认记录`50b3d71`）已审查接纳，桌面及Unity.vbs启动 Candidate-20261021-172226。两份驾驶舱漆面磨损配方与走廊统一、三盏灯形成朝下主光与补光层次；碰撞/玩法/玻璃/文字资源未改。原生检查和三次候选运行各592项通过；用户Play认可记录见共享日志，逐项GPU边界仍保留。接手检查点为 `../Starship-Interior/artifacts/cockpit-acceptance-v113/checkpoint.json`；下方 MAIN-112 是管线迁移基线，不是当前桌面版本。

MAIN-112 已迁入 **Unity 6000.6.6f1 / URP 17.6.0 Forward+**，接纳 CL-111 驾驶舱 a19ae8c 的原有修改，未覆盖模型、四份 Industrial 材质、碰撞或玩法。桌面与 Unity.vbs 已指向 Candidate-20261021-164028。URP384、UI92、Presentation34、Transit38、Corridor13、封闭性及打包592项自动化通过；GPU观感未验。最新证据为 `../Starship-Interior/artifacts/urp-migration-v112/checkpoint.json`，上方 MAIN-111 为历史入口。

后续材质使用 URP/Lit 或保留 GUID 的 Wayfarer 自定义 Shader。工业漆/织物仍用 Industrial Finish，驾驶舱玻璃仍用 Canopy Glass；不要重新批量转换这些资源。URP/Lit 光泽字段是 `_Smoothness`，工业材质仍为 `_Glossiness`；原 `set_material` 后台命令已适配两者。实体文字保留 LEqual 深度测试及 SRP 相机事件回调，不要换成 Overlay。管线及验证细节见 `Docs/MigrationContract.md` MAIN-112。

Godot 保留冻结备用；不要重新迁移、重新生成整船或读取玩家个人存档。两个旧专项 worktree 和定时任务继续暂停，不自行派活。后台只使用当前编辑器的固定命令队列及既有 batchmode/nographics 验证入口，不操作鼠标键盘，不打开原生、隐藏或离屏图形窗口。

MAIN-097 修正了默认字体穿墙材质、动态货箱字体生命周期和 GameView 低分辨率预览。MAIN-098 进一步移除维修侧壁和驾驶舱门框的三组可见共面重叠，未改碰撞。最终检查与构建结果以检查点为准；无窗口几何/PhysX/流程通过，不等于 GPU 动态闪烁、透明排序或观感已经通过人工验收。不得把“材质已绑定”写成“实际画面已验证”。

## 编辑资源与权威位置

| 内容 | 编辑位置与注意事项 |
| --- | --- |
| 完整游戏 | `Assets/Wayfarer/Scenes/Wayfarer.unity` → `Game/WayfarerGame.prefab`。用户手动 Play 才运行；不要从 Lab 启动来代替游戏验收。 |
| 船壳、内饰组合 | `Assets/Wayfarer/Generated/Kestrel.prefab` 是已人工编辑的权威 Prefab。按用户指定范围编辑，不调用 LabBuild/冻结 SourceData 重建。 |
| 原网格、共享材质 | `Assets/Wayfarer/Generated/Meshes`、`Generated/Materials`。共享材质会影响多个部件；局部设计需要独立材质时先检查引用。 |
| 走廊 Blender 源 | `ArtSource/Corridor/CorridorSample.blend`，导入 `Assets/Wayfarer/Art/Corridor/CorridorSample.fbx`，材质在该目录 Materials。先读 `ArtSource/Corridor/README.md` 的集合、米制、轴向与导出说明。 |
| 接缝修复网格 | `Assets/Wayfarer/Art/Stability/n00921.asset`、`n00931.asset` 是维修侧壁；`n01036.asset`、`n01058.asset` 是驾驶舱门框立柱。新增 `n01889.asset` 为侧窗下方推进器穿入面的裁切副本；当前 Prefab 共替换这五处可见网格引用；不要改回旧的重叠网格。碰撞继续引用原网格/形状。 |
| 机库与设施 | `World/OrbitalWorld.prefab`、`World/MissionFixtures.prefab`；货物与搬运模型在同目录其余 Prefab。机构绑定数据为 `World/world-presentation.json`。 |
| 查看场景 | `Scenes/ExteriorLab.unity`、`Scenes/InteriorLab.unity`。内饰查看场景有隐藏外壳覆盖，禁止把整套隐藏状态 Apply 回 Kestrel。 |

## 必须保留的接口

MAIN-110：E 键由 GameRoot.HandleInteractKey 单一入口处理；GameUI.Update 不再监听 E，避免同帧关闭后重开。数字动作仍走 RunScreenAction，字体继续深度测试。不要重新引入双监听；保存重试只能针对既有瞬时IO错误，保留锁和token保护。


- 保留 ShipPart.sourceId/sourcePath、现有层级引用、门/舷梯/货梯枢轴、动画绑定、交互节点与碰撞层。不因替换可见网格删除 Collider 或其旧网格资产。碰撞调整必须作为明确独立范围并重新验证。
- 世界内 TextMesh 使用 `Wayfarer/World Label`，实体仪表使用 `Wayfarer/InstrumentText`；不要绑定 GUI/Text Shader、关闭 ZTest 或另开覆盖相机。屏幕 HUD 的叠加是正常行为。新生货物文字须 Register，预览临时字体组件须 Release。
- 避免让两个可见外观面占同一平面；连接处做实际拼接或明确层差，不用堆板掩盖漏面。保持法线、板厚、玻璃前后关系；不对全船强制双面渲染掩盖缺面。
- 保留工业感、大结构连续、功能分区和通道。避免碎装甲堆砌或过度圆润；不擅自改经济、操作步骤、UI 布局或存档格式。
- Unity 资产编辑遇到 Play、Prefab 模式、编译导入、未保存场景/材质时等待。不得替用户保存、退出、覆盖；保持后台桥的哈希和备份保护。

## 交付与验收

1. 开始前核对当前 Git 基线、未提交改动和日志，登记单一范围/文件所有者。用户未授权的新一轮不要自行开始。
2. 提交实际改动文件及 SHA、模型/材质/灯光具体变化、对碰撞/节点/动画的影响；保留人工改动和 .meta GUID。不要只交截图，也不要上传商业参考模型、存档或密钥。
3. 按影响运行既有固定队列：`verify_envelope` 检查实际闭门停靠/巡航姿态和机库的可见面射线/近共面；`verify_game_presentation` 检查门梯、胶囊通行、船壳双侧接触及满载装卸；`verify_game_ui` 检查实体仪表边界/字体绑定。结果文件必须实际存在并确认成功，不把排队回执当通过。
4. 有运行代码或资产变更需构建时使用 `build_game_player` 新候选；再用原 `../Starship-Interior/artifacts/unity-lab-v81/run-unity.ps1 -Player <候选绝对路径> -Run <新名称>`，只写独立合成数据。未验证的候选不得替换桌面入口。
5. GPU 人工待验项保持清楚：靠近/后退/斜看墙面时文字正确被实体遮挡；缓慢转头时窗角、门框、维修墙和地板无闪烁；驾驶舱/维修区看不到不该暴露的舱外；舷梯边缘与门口往返不卡住。后台禁止输入/窗口时不冒称完成这些操作。

CPU封闭性检查是有限采样，玻璃作为有意透明的边界，不能保证每个像素无缝或覆盖所有相机角度；若玩家有具体截图，保留为独立未解决项。用户确认的范围完成后交由 Codex 验收整合发布，持续维护原共享日志。
