# 逐光：边境航线 · Unity

**工程当前 MAIN-117 / CL-114 P1b（含9611d7d返修）**：191件生活区降顶已安装，共面接缝修复已通过Envelope；Presentation34/Transit63/Corridor13及两门132姿态检查通过。只换两件可见网格，Prefab/灯位/碰撞/交互/动画/存档不变。可在Wayfarer场景Play查看，GPU观感待用户确认。桌面仍182959，未重新发布。证据 `../Starship-Interior/artifacts/habitat-install-v117/fix/checkpoint.json`，原始失败报告保留。不要重复移灯或继续P2。

**Unity工程已安装 MAIN-116 维修区降顶（P1a）**：在 `Assets/Wayfarer/Scenes/Wayfarer.unity` 点击 Play，走到维修区查看新顶、两根顶部管线和2.40m净高门楣。后台通行/封闭性/交互已通过，实际灯光观感待用户确认。其它舱室、碰撞和存档未改；桌面仍启动182959，不包含本次待目视验收内容。检查点 `../Starship-Interior/artifacts/maintenance-install-v116/checkpoint.json`。

**当前 MAIN-114** 已验收 CL-113，桌面及 Unity.vbs 更新为 **Candidate-20261021-182959**。侧窗下角的亮缝改为裁去穿入驾驶舱的外部推进器网格，不再加压条；原碰撞、玻璃、材质、灯光及玩法保持。39项差异/证据核验通过，候选三次原始无窗口检查各592/592；用户Play确认墙面平整、亮缝消失，主控未执行逐项GPU操作。存档和旧包保留，详见 `../Starship-Interior/artifacts/cockpit-seam-acceptance-v114/checkpoint.json`。以下为历史沿革。

MAIN-113 已验收 Claude CL-112 驾驶舱材质/灯光并发布 **Candidate-20261021-172226**：窗框/内衬和屏幕壳磨损与走廊配方统一，主灯改朝下聚光，调整补光以减少顶板与屏面光斑。模型、碰撞、玩法、玻璃/文字着色器不变。已审查源码差异、资源哈希与原始 Appearance51/URP384/UI92/几何34/通行38/封闭性报告，候选三次运行各592/592通过。共享日志记录用户Play认可；主控未进行逐项GPU实机验收，详细边界见总日志。桌面及 Unity.vbs 均已更新，旧包/Godot备用与个人存档保留。检查点：`../Starship-Interior/artifacts/cockpit-acceptance-v113/checkpoint.json`。

MAIN-112 已迁到 **URP 17.6.0 / Forward+**，保留 Claude CL-111 的驾驶舱模型、材质参数和灯光修改。95份旧材质完成参数核对，工业漆/玻璃/实体字体已适配；原玩法、碰撞和存档保持。当时桌面及 Unity.vbs 启动 **Candidate-20261021-164028**（当前见 MAIN-113）。URP384、UI92、Presentation34、Transit38、Corridor13、封闭性以及独立合成存档运行592项通过；构建0错误/504项既有警告。GPU玻璃反射、灯光与动态闪烁尚未人工验收。编辑器仍打开 `Assets/Wayfarer/Scenes/Wayfarer.unity`，手动点击 Play 查看；美术查看场景保留。接手先读 CLAUDE.md 与 Docs/MigrationContract.md 的 MAIN-112；证据在 `../Starship-Interior/artifacts/urp-migration-v112/checkpoint.json`。

MAIN-111（历史版本）已验收并发布 Claude CL-110：两处浅色面板标签改为深色字，舰内导览按全屏内容区等比例适配。当时桌面与 Unity.vbs 启动 Candidate-20261021-050347，当前见 MAIN-112。已核验本版原始 UI92/92、几何34/34、通行38/38及三次无窗口运行各592/592；构建0错误，既有Sentis/碰撞预烘焙警告保留。用户Play确认见总日志；主控未执行GPU或逐分辨率实机复验。碰撞、玩法及存档未改，旧包和Godot备用保留。

MAIN-110 已验收 Claude CL-103～109 的 HUD、船务表格、实体终端屏、屏幕底色和保存短暂占用重试，并修复终端 E 键双监听导致的退出重开风险。当时桌面和 Unity.vbs 启动 Candidate-20261021-044005（当前见 MAIN-111）；本轮实际 UI85/85、无窗口运行592/592通过，构建0错误/0警告。用户Play确认见共享日志，主控未执行GPU/逐分辨率实机验收。存档未动，旧包/Godot备用保留。

MAIN-102 已验收并发布 Claude 的走廊、货舱/生活区侧墙和顶灯盘改动。原碰撞、动画、灯光节点与玩法保持；当时桌面与工作区 Unity.vbs 指向 Candidate-20261021-013719（当前见 MAIN-111）。已核实原生几何/通行/UI及549项无窗口运行报告，GPU动态闪烁和灯光最终观感仍待人工确认。存档未访问，旧包和Godot备用保留，详见共享日志。

MAIN-098（历史基线）后台稳定性基线已完成：维修侧壁与驾驶舱门框的三组共面重叠已消除，原碰撞/节点/动画未变。实际姿态14,016条可见面射线、门梯/装卸PhysX检查、84项字体/UI和549项打包流程通过。GPU动态闪烁/透明排序与人工手感仍待确认，不能据此宣称完整实机验收。Claude 开始美术工作前先读本目录 `CLAUDE.md`；其中列出了可编辑资源、四个接缝网格变体、保护接口和交付流程。当时仅更新Unity工程与隔离候选；当前桌面发布见MAIN-102。

MAIN-096 走廊样板已接入当前工程的 Kestrel.prefab。Blender 可编辑源为 `ArtSource/Corridor/CorridorSample.blend`，Unity 导入为 `Assets/Wayfarer/Art/Corridor/CorridorSample.fbx`，材质在同目录 Materials；主游戏中展开船模型的 CorridorSample 查看。原碰撞、语义节点、交互和存档规则保留。使用说明见 `ArtSource/Corridor/README.md`。当时只更新工程和验证候选；当前桌面发布见 MAIN-102；Blender CPU 前后预览不代表 Unity GPU 实机验收。

Unity **6000.6.6f1**，**URP 17.6.0 Forward+** 渲染管线。现有运输经营玩法已接入并通过无窗口运行检查，后续开发以此工程为主；GPU画面和人工操作仍待验收。桌面“逐光：边境航线”启动 Unity；“逐光：边境航线（Godot 备用）”启动原冻结版。旧存档保留原处，两引擎存档独立。最新验收和发布状态以 `../Starship-Interior/docs/并行开发.md` 为准。

游戏入口是 `Assets/Wayfarer/Scenes/Wayfarer.unity`，引用 `Game/WayfarerGame.prefab`。打开后可直接编辑场景；你手动点击 Play 才会运行。整船仍引用原来的 `Generated/Kestrel.prefab`，三个站点在 `World/OrbitalWorld.prefab`，改装、门梯、货箱与搬运车使用原模型。生成器拒绝覆盖已有场景和资源。

已接入第一/第三人称、驾驶界面、三站自动航行、接单/买卖/升级、冷链维修、温室供需和装卸动画。自动化检查与 GPU 人工体验分开记录；目前不把工程编译成功视为完整迁移验收。以下两个 Lab 场景保留用于美术查看，不作为游戏入口。

直接运行：双击桌面“逐光：边境航线”，或上一级目录的 `逐光 - 边境航线 Unity.vbs`，启动已发布的独立 Unity 运行包。两者均不启动控制台。当前桌面候选为 `Builds/Candidate-20261021-182959/Wayfarer.exe`（MAIN-114），完整无窗口592项检查通过；实际GPU画面和人工操作尚未验收，详见总日志。Godot 备用桌面入口仍可用。

此版修复未开局退出误写存档、受保护存档无法只读进入、打开日志等面板时航行与冷链仍推进、闸门重复加速，以及固定步航行缺少画面插值。插值逻辑已验证，实际GPU流畅度和人工操作仍待体验；开发验收仅使用独立合成存档。

本轮修复了空车回程托叉拖在原货位、卸货入仓时底盘下陷，以及船壳碰撞丢失内侧接触。反向碰撞面仅在运行实例创建，保留人工编辑的原船网格及中空舱室。舷梯两侧上下、门槛/维修通道和32U五货位装卸经过无窗口PhysX验证；详见共享日志及 `artifacts/unity-transit-v83`，不代表GPU观感已验收。

## 存档与操作

Unity 使用独立的 `LocalLow/Wayfarer/逐光：边境航线/campaign-unity.json`，不会自动搜索、读取或修改 Godot 的个人存档。主菜单提供可选的旧版 v8 导入：只有你填写文件路径并明确点击导入时才读取源文件；原文件只读，已有 Unity 进度则拒绝覆盖。该入口不自动迁移个人数据。测试只使用新建合成目录。

V 切换第一/第三人称；WASD 行走，Shift 快走，E 入座/离座或使用设备；驾驶界面一键前往目的地，C/R 同样可出发，X 停车；M 舰内导览，J 日志，F 手电，F12 截图，Esc 暂停。失焦时暂停，回到窗口后需主动继续，后台不会自动抢鼠标。

迁移补齐（MAIN-089，已发布）：M/J 再按一次关闭面板；舱内显示当前目标，地图标记你和目标的位置。J 日志或停靠服务的“货单与账目”可查看货物、容量、最近结算和交易收支；市场显示库存、买卖参考价与到站差价。报价尚未成交，预计收入不等于到账。

一键航行仍是默认。外部视角或驾驶座可选 W/S 调速、A/D 转向、↑↓ 俯仰，C/R 恢复自动导航；在舱内走动不会控制飞船，离席时手动推力归零。暂停菜单提供鼠标灵敏度和“回到安全位置”；若退出时保存失败，会提供重试或明确放弃未保存进度的选择，原文件保留。

MAIN-090 补回外部视角按 E 返回船内、维修区后部照明开关（E），故障警示不能手动关闭。舱内交互按同层最近终端选择，避免泵组与工程台互抢；交互提示与实际目标共用判断。旧进度保留驾驶舱与接驳通信终端及原交付步骤，普通进度仍用一键装卸。混装3+2U再卖出1U、转运中重复操作、写入失败不成交均经合成流程验证，未改变货箱、经济规则或存档格式。

MAIN-091 修复途中维修未同步保存最新航行位置的问题。离座后继续自动航行，打开维修面板时航行和冷链计时暂停，关闭后恢复。检查点保存失败会暂停航行并保留备件与余额；故障解除后可重试，从驾驶位按 C/R 继续导航。医疗委托、自营药品、泵/风机维修、应急保冷和到站交付已通过合成流程检查。

MAIN-092 校准药品报价提示：区分完好参考价和在船药品实际首件售价；购买新药品时显示与受损库存混装后的品质。24/28/32U实际装载、各档升级效果、三站价格与供需、温室恢复流程均已通过合成验证，未改经济数值或存档格式。

MAIN-093 保存/读档复查：独立合成运行467项通过，其中新增121项覆盖8次完整场景初始化、途中巡航/维修后/装卸中退出与重入。货物、余额、品质、维修费用、有限电池和升级实体均恢复一致；保存失败可重试，备份和旧实例保护通过。没有发现需要修改的生产逻辑，桌面仍保留192134；205857仅为验收候选。未执行GUI关窗重启或GPU验收。

装卸成交会先保存，退出后再进入时按已成交货单完成摆放，不会重新扣款或结算。途中读档先悬停，按“前往目的地”或C继续航行。正常退出经过保存检查；强制结束进程不能保证保存最后一次检查点之后的航行时间。

MAIN-094 修复升级货舱混装时的卸货衔接：委托交付后，自营货箱继续留在原货位，不再被搬到仓库又重新出现。基础24U摆放不变；扩容后，自营标准小箱优先使用上层扩容位，大件委托仍在下层。货物数量、价格和存档格式不变。四种连续委托及一键装卸/自动航行/结算经过独立合成验证。

## 打开与编辑

1. Unity Hub → Add / 从磁盘添加项目，选择这个 `Starship-Unity-Lab` 文件夹，用 6000.6.6f1 打开。
2. 本机默认打开 `Assets/Wayfarer/Scenes/Wayfarer.unity`，Play 入口也是完整游戏。点击顶部 Play，切到 Game 标签，选择“启程”。只是编辑美术时，在 Project 面板打开 `ExteriorLab.unity` 看整船、`InteriorLab.unity` 看内饰剖视，无需 Play。
3. 双击 `Assets/Wayfarer/Generated/Kestrel.prefab` 编辑原船。选中部件按 F 聚焦，Inspector 可改位置、旋转、尺寸和材质。材质资产在 `Generated/Materials`，网格在 `Generated/Meshes`。

`Wayfarer → Start editor in full game` 控制本项目的编辑器启动偏好。开启时只在新编辑器会话启动时切换，脚本重新编译不会打断Lab编辑；未保存场景、Prefab或Play状态会跳过此次启动切换。取消勾选可恢复“记住上次场景”，并清除完整游戏的Play入口覆盖。后台固定命令 `configure_game_scene_entry` 可安全设置并回读这一偏好，不运行游戏、不改场景文件。

**若 Hub 提示“未找到项目，请选择包含 Unity 项目的文件夹”**：本机 Hub 的“扫描目录”入口只搜索下一层子文件夹。这个入口应选择上一级 `C:\Users\A\Documents\ChatGPT\游戏`，让它发现其中的 `Starship-Unity-Lab`。单项目“从磁盘添加项目”才选择 `Starship-Unity-Lab` 本身。已根据本机 Hub 日志及 `scanProjectDirectory` 实现确认这个区别；工程的 Assets、Packages 和 ProjectSettings/ProjectVersion.txt 完整，不需要重新创建或移动项目。

菜单 `Wayfarer → View` 提供整船、内饰、驾驶舱、生活区、货舱和维修区定位；`Edit original ship prefab` 直接进入原船编辑。这些视角导航只在你手动点击时执行。后台仅在明确设置入口时切换到完整游戏场景，不移动编辑器视角或操作输入。

两个场景实例化同一个 Prefab。改 Prefab 会同步到两者；内饰场景只保留可见性覆盖，不删除遮挡部件。在场景中移动物体形成的是场景覆盖；要影响另一场景，请在 Prefab 模式编辑，或有选择地 Apply 对应覆盖，**不要把 InteriorLab 的整套隐藏覆盖 Apply 回原船**。

Unity 可以编辑部件组合、材质和灯光；逐顶点重塑网格仍适合使用 Blender 等建模工具。这里不是代码在每次启动时重建场景，人工修改会被保留。首次生成器检测到 Prefab 后拒绝覆盖。

## 后台修改接口

你手动打开此工程并保持编辑器运行后，后台文件队列自动工作，不需要切换窗口或开放网络端口。

使用 PowerShell **7** 调用 `Tools/Send-UnityCommand.ps1`：

```powershell
# 查看编辑器是否就绪
./Tools/Send-UnityCommand.ps1 -Operation status

# 返回部件 sourceId、本地变换、材质路径与 Prefab 文件哈希
./Tools/Send-UnityCommand.ps1 -Operation list_parts

# 修改目标部件：使用上一步真实 sourceId/哈希，保留无需修改的变换值
./Tools/Send-UnityCommand.ps1 -Operation set_transform -TargetId '实际ID' `
  -ExpectedHash '刚读取的beforeHash' -Position 0,1,0 -Rotation 0,0,0,1 -Scale 1,1,1

# 修改材质，路径使用 list_parts 返回的真实 .mat 路径
$materialPath = 'Assets/Wayfarer/Generated/Materials/实际文件.mat'
$revision = (Get-FileHash -LiteralPath $materialPath -Algorithm SHA256).Hash
./Tools/Send-UnityCommand.ps1 -Operation set_material -AssetPath $materialPath `
  -ExpectedHash $revision -Color 0.25,0.3,0.35,1 -Metallic 0.6 -Roughness 0.55
```

这些是示例模板，不要把“实际ID/实际文件”直接执行。命令使用 **Unity 本地坐标、米**；Rotation 为四元数 x,y,z,w，恒等旋转是 0,0,0,1。颜色/金属度/粗糙度范围 0..1。后台接口不运行任意 C#、系统命令或远端代码。

接口是 Editor 脚本 `Assets/Wayfarer/Editor/BackgroundBridge.cs`，请求 JSON 原子写入 `Automation/Inbox`，回执在 `Automation/Results`；`editor-status.json` 每约 5 秒更新。脚本默认等回执 20 秒，可用 `-NoWait` 立即返回；超时表示仍排队，不代表执行失败。

编译/导入、Play、打开 Prefab 模式、场景有未保存修改时，编辑命令等待。保存场景并离开 Prefab/Play 后继续。菜单 `Wayfarer → Pause/Resume background edits` 可以暂停/恢复。编辑器关闭时请求留在队列，不自动启动编辑器。

每次写入先比对哈希；版本过期则拒绝。写前资产及 .meta 原样备份至 `Automation/Backups/<请求ID>`。回执注明修改前后哈希和备份路径。重复 ID 不重复执行；中途重载导致不确定结果时标记 interrupted，不自动重试。恢复备份前先检查后续人工编辑，不自动覆盖新工作。

## 对照边界

- 导入原始静态网格、部件层级、基础碰撞结构、灯光与静态标识。Z 轴反射处理两引擎坐标系，长度保持米。
- 基础色、金属度、粗糙度、透明玻璃、发光材质可直接编辑。原程序化漆面/金属/织物映射为 Unity 材质，带部分表面变化；原边缘磨损、微法线与光照算法并非逐像素等价。对照请区分资产造型与渲染差异。
- 两个 Lab 场景保持静态，完整运行入口 Wayfarer 场景接入了门梯、货梯、搬运、动态仪表和经营状态。原始 Godot/GPU 效果不宣称逐像素一致。
- 自动检查验证实际 Unity 导入、持久化、场景引用、几何/碰撞结构和后台修改。已执行真实 PhysX 射线与 CharacterController 上梯、门梯姿态对照，以及打包后的连续运输流程。无窗口环境仍无法确认 GPU 观感、操作手感、界面排版或透明排序；这些需要人工查看。

开发状态与证据维护在 `../Starship-Interior/docs/并行开发.md` 的 MAIN-082。迁移候选在 Builds；未验收候选不覆盖原桌面游戏。
