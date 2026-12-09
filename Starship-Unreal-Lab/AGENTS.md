# 逐光 Unreal 游戏工程

新阶段、设计取舍与桌面发布按主题查[用户长期约定与设计意向](Docs/用户长期约定与设计意向.md)。三个协作者的按消息检查、批量派工和账号分工见[工作区协作约定](../AGENTS.md)。

## 公开版本

玩家可见标题采用「逐光：边境航线 主版本.次版本.修订号」，更新名另列。从 0.1.0「整装出港」开始，修改私有头文件 WayfarerPublicRelease.h 中的产品名、版本和更新名，同步桌面标题、游玩说明、发布回执与 Epic 工程封面。Epic 库的工程名固定为「逐光：边境航线」。MAIN 编号用于内部工单与验收追溯。

- **实机验收优先于辅助美术出图**　成组的原生导入与客户端拍摄用 `Tools/Workflow/resource_budget.py` 的 `acceptance_session()` 包住全程，包括两档机位之间的间隔。只在需要引擎的阶段申请；制作源模型、等待选择或等待作者交付时释放。Claude 通过已有 Blender 入口独立出图，逐张完成后自动让位并从下一张续作。

- **切换项目时发布上一项（用户约定，2026-11-28）**  用户明确指示开始另一项《逐光》工作时，同步把上一项已选且通过隔离验收的优化更新到实际桌面版，保留存档和最近可用回退。复用已有实拍，只核合并后新增的风险。若用户单独指定暂留隔离或还有未通过项，记录具体对象和原因。

- **普通权限后台验收（2026-11-27）**  在独立测试档中后台导入、烹制、构建和无窗口实拍时，遇到与本任务无关的 Windows 授权进程，记录后继续。当前任务自身需提权或前台交互时再请用户处理。保留用户停止文件、独立存档和现有系统审批。可复用 `Tools/K01Bedding/service_wall_b3_client.py` 的 `background_scope`。

- **GPU 验收政策更新（用户明确授权，2026-11-14）**：必要实拍照常进行，不再以其它游戏运行或 GPU 未连续空闲作为阻塞；GPU/进程负载仅记录，不自动中止。此条覆盖下方历史空闲门禁。保留独立合成档、普通权限、RenderOffScreen 零 OS 窗口/输入、网络与授权检查、显式停止文件；不关闭用户程序，不覆盖正在使用的本项目程序或资产。静态对照可限帧运行；先复用当前候选与已通过证据。

开工或交接先运行 `python Tools/Workflow/start.py refresh`，看[本轮开发入口](Docs/开发入口.md)再按需打开共享日志。索引不代替个人存档保护、独立验收或用户对新玩法的确认。所有新清理入口共用 `Tools/Workflow/CleanupScope.ps1` 的作用范围、链接与活动进程检查；先给计划，再按同一清单执行。

- 共享 Markdown 写入使用 `Tools/Workflow/shared_markdown.py`：明确编码一次为 CRLF，按预期旧字节检查并原子替换，只改目标段。禁止将 `read_bytes().decode()` 的 CRLF 文本直接交给 Windows 默认 `write_text()`，也禁止对全文件反复替换 `\n → \r\n`。发现重复 CR 或膨胀空行先保留原始副本、对照 HEAD 与未提交内容修复；不得用 HEAD 覆盖工作区。历史正文不做无关格式化。

- 涉及玩家可见界面、文案或美术样板，开工和验收前必须读[玩家界面文案必读](Docs/文案评审/玩家界面文案必读.md)。工程接入与作者出图使用同一门槛。
- 美术验收与派工同时读[美术资源与优化清单](Docs/美术资源与优化清单.md)。回执按“阻断小修 → 当前主要任务 → 一个依赖齐全的次要项”安排；等待工程补拍时推进可独立完成的候选，不重复制作已有资源。任务占用仍记共享日志，冻结包不改。
- **Claude 持续工作规划（用户要求，2026-11-06）**：每次收到 Claude 回复，允许并应先适量思考后续任务的价值、依赖与工作量，尽量一次安排可连续推进的完整阶段：必要小返修后立即接主要任务，并提前准备一个可独立开展的备用项。先给可执行提示词，再继续本方工作；按最新交付调整，避免只派零碎回填、等待 GPU 或长片而闲置。依赖不足时先盘点其它已授权事项、补可完成的契约或准备工作；确无有益任务再说明缺口，不靠重复出包、无意义精修或猜接口凑工作量。细则见美术清单。
- **玩家验收入口为桌面「逐光：边境航线」。** 每轮有玩家可体验的更新，须用同一普通客户端通过实际游玩路径与画面验收，更新桌面入口指向的正式程序，核对版本、快捷方式目标和原存档参数。验收失败或桌面程序正在使用、不能安全替换时保留可用版，记录待发布项；其它游戏不阻塞验收。纯文档和未接入的作者样板不触发封包。分发包按单独要求更新。
- **小返修直接处理（用户授权，2026-11-10）**：边界明确的文案、按钮状态、布局、简单SVG与材质参数问题，Codex可自行修复并留证，不必每次退回Claude等待。先核对作者占用与已交身份，冻结包只读；改动放工程层或独立增量目录，不覆盖作者源。只复测受影响的路径；涉及造型方向、大范围重做或未定玩法时仍先明确边界。

- **Claude 派工告知（用户要求，2026-11-09）**：每次决定 Claude 的下一步内容，先在当前聊天简短说明主要任务、备用项和范围变化，再写共享文档；不能只更新 MD 而不告知用户。需要Claude制作时直接在聊天给出可复制的完整提示词，不只给文件链接或询问是否需要提示词。已有任务没有变化时不反复派工。

- **MAIN394 精简验收必读**：[开发与验收精简方案](Docs/开发与验收精简方案.md)。开工用 `Tools/Workflow/plan.py <全部变更路径> --task MAIN号 [--release] [--test-only]`；发布计划需基线、影响审查和截图预算。局部 UI 不自动跑整趟货运/维修/航行；事务加拒写/重试/重进，导航加接管/起降，存档格式/核心/未知/里程碑才完整回归。充分通过即停止，不能以测试或截图数量代替进度。
- MAIN394 起新普通发布使用 `Tools/Workflow/planned_release.py`；共用封包和安装器校验冻结计划与当前客户端原图。一个完整回执可覆盖多个检查；不重复 VerifyClient 与已包含的 UI297/current。改验收器才补对应反例。图形门禁、独立档和程序白名单回退不变；纯工具文档不编译/封包游戏。文案若参与按名点击，同步验证命令绑定。
- GPU 空闲任务使用 `Tools/Workflow/gpu_queue.py submit --version 288 --height 1080`（发布包航行）或另加 `--lane dock-timing --view cockpit`（同路线独立计时）；再执行 `drain`，明确需要等空闲时使用 `drain --wait`。同一版本/内容/机位去重，新版只取代未开工的旧任务。工作进程意外退出留 review，先对照实测回执再 adopt 或 retry。其它游戏运行不阻塞；显式停止、进程与数据保护仍须遵守。

- 用户要求每轮简报附几张能说明本轮变化的图片，每张用短句说明改了什么，优先同版游戏内实拍。保留无窗口/输入和独立档要求；尚未实拍时明确未拍新图，不以旧截图、CPU设计图或隔离诊断冒充本轮完整游戏实拍。图需标注版本和验收范围。

历史专项的授权、固定夹具、验收与例外见 [Unreal 历史验收](Unreal历史验收.md)。复用旧工具、阶段或证据前，按 MAIN 编号或工具名检索对应条目，核对当时的适用范围和现行要求。

- 2026-10-27 用户要求每次推进后自主清理无用产物：将清理检查列为收尾步骤，不另建定时任务。仅删除已结束、无进程占用、可再生成且不再用于当前验收的临时编译/派生缓存；删除前确认绝对路径、无链接、文件未发生变化并留删除清单，完成后记录实际释放量。优先复用 `Tools/Clear-CompletedRuntimeCaches.ps1` 按已完成验收回执定向清理，不能仅凭目录年龄批量删。保留个人/合成存档、Unity备用、Claude源文件/冻结交付、源码与未提交工作、原始失败/成功证据、当前开发与桌面包及必要回退。候选仍待验、用途不明或存在占用则保留并说明；当前编译器共享缓存不例行清空以免增加重建成本。

先读 ../Starship-Interior/AGENTS.md 和 ../Starship-Interior/docs/并行开发.md 顶部当前任务。持续在该共享日志留下实施、失败、验证和交接；Claude 同样遵守。本文件是接口约束，不是新的进度日志。

- 2026-10-23 用户明确授权正式桌面入口切 Unreal、Unity 留备用，并删除 Lab 测试图。KestrelLab 已核无引用并逐字节备份后从 Content 移除；WayfarerPlay 为 EditorStartupMap/GameDefaultMap 和本地后台队列固定目标。下方旧“保留/保护 KestrelLab”条款对应历史阶段，不得据此自动恢复 Lab 或重跑整船导入。工程文件名 WayfarerLab 保留兼容；原始导入/一次性迁移工具不是日常更新入口。个人存档仍不得读取/覆盖/自动导入。发布证据见 Automation/Evidence/play-release-installation.json。

- MAIN-131（2026-10-23）：用户明确授权开始 Unity → Unreal 完整玩法迁移，分阶段验收，覆盖移动/碰撞/门梯、驾驶UI/航行、货运经济/升级、冷链维修、独立保存读档及完整任务流程。运行地图及本地运行时代码已建立，旧 KestrelLab 按最新授权退役，禁止重新整船导入覆盖既有资产。
- Unity保留为可玩对照基线，真实个人存档不读写、不自动迁入。新实现先用独立合成数据验证；桌面已按用户确认切换至验收通过的 Unreal 包；后续发布仍需相应验证。仅在编译和资源验证后启用运行模块，不能让未编译模块破坏已有工程入口。
- Unity、Godot、个人存档和其它未提交工作只读。SourceData 是现有资产的技术快照；不得恢复旧灰模覆盖当前资源。Codex 负责代码、导入、验收；新美术交 Claude。
- 不打开任何原生、隐藏或离屏图形窗口，不操作鼠标键盘，不申请 UAC。自动验证用 Tools/Run-Headless.ps1 的 NullRHI commandlet。用户自行打开本工程后可通过本地队列处理有限操作；禁止网络远程 Python、任意脚本执行或任意磁盘路径。
- 2026-10-23 用户追加要求实际效果预览图：允许 Tools/Render-LightingPreview.ps1 在既有 WayfarerStartupQA 副本执行固定 WayfarerLightingPreview commandlet，使用 RenderOffScreen + AllowCommandletRendering 输出 GPU 纹理。引擎该模式使用 FGenericWindow，不创建原生窗口；保留无鼠标键盘、无 UAC、无个人档、不得保存源地图的约束。仅此固定预览入口例外于 NullRHI，不能推广为打开编辑器或任意脚本执行。预览注明无HUD、与完整Play存在时间抗锯齿/视图历史差异。
- 2026-10-23 用户要求把剩余玩法完整迁入：新增固定 Tools/Verify-PackagedRuntime.ps1 入口验收真实已封包客户端，强制 RenderOffScreen/unattended/独立UserDir，仍只创建无OS句柄FGenericWindow。只接受开发包、32位十六进制任务ID及固定0–5阶段；数据限定Automation/Verification/save_package_<ID>，拒绝任意存档路径。各阶段退出再启动检验装货/故障/维修/卸货/贸易升级持久化，并输出含HUD截图。不是桌面操控或新原生窗口授权；禁止用隐藏窗口替代RenderOffScreen，正式个人存档不读取、不迁移。未验收不得切换正式入口。
- 编辑器运行本工程时不得同时启动修改同项目的 commandlet。Play/脏资产/编辑冲突必须拒绝写入；改前校验目标版本并备份。
- MAIN-131 2026-10-23 玩家要求停止反复授权弹窗：真实开发包已完成6进程/46项恢复与HUD检查，但其引擎Trace监听1985端口，Windows防火墙产生同路径授权记录。RenderOffScreen只能保证游戏无原生窗口，不能据此声称系统不会弹窗。Automation/client-launch-paused.json 保留暂停门禁，禁止继续自动启动客户端；仍可无提权后台编译/静态检查。玩家交付包默认Shipping，明确禁用TcpMessaging/UdpMessaging/TraceUtilities，不修改Windows防火墙、UAC、注册表或引擎安装；不得用关闭安全提示来替代去掉无用监听。Shipping的编译/容器检查不等于已实际运行；开发包通过的截图与恢复验收需保留其原包身份。
- 2026-10-23 20:21 用户明确恢复“继续验收新的 Unreal 候选版，确认不会再弹管理员窗口”，只授权后台无窗口。旧Development暂停标记继续保留；新固定Tools/Verify-ShippingRuntime.py以一次性候选SHA授权仅运行Shipping 0–9阶段，要求静态清单/无Trace监听/模块检查已通过。以CreateProcess(shell=false)普通令牌直接运行内层EXE、RenderOffScreen、独立合成UserDir；不经过bootstrapper、不调用runas、不操作OS输入/剪贴板。每阶段监测权限、进程窗口、IPv4/IPv6 TCP/UDP端点和consent进程，异常立即停止自有测试且不自动重试；随后核验同路径Windows防火墙/UAC事件，不能把无日志当没有错误。支持F8/F12和三舱/全屏导览图的真实Shipping截图；验收入口拒绝编辑器、任意路径及正常存档，普通玩家启动不启用此分支。停止文件Automation/stop-shipping-acceptance只停止自有夹具，不影响用户游戏。
- MAIN-131 玩家返修：BuildRuntime 仅复制源码到全新 ASCII 临时宿主编译，允许编辑器继续打开；Install-RuntimeCandidate 和所有访问本工程的 commandlet 仍保留编辑器占用门禁。不得把编译例外用于安装已加载 DLL 或修改关卡。
- MAIN-131 启动兼容：仅UE5.8.4编辑器内的FUnifiedErrorTest_CreateErrorMessage、FUnifiedErrorTest_CreateErrorMessageWithContext和FStructuredLogFormatTest临时使用en匹配引擎测试的英文常量，OnTestEnd恢复完整文化快照；不得扩展成全局错误静默或禁用自检。DiagnoseStartup是固定NullRHI入口，比较原始/修复和中/英文并记录真实RunSmokeTests结果；diagnostic exit0仅代表采集完成。原编辑器打开时只能在独立副本验证。bridge状态轮询必须先判Play，PIE使用GetGameWorld并保持拒绝写入。
- MAIN-131 光照单位：静态比较图保留旧导入资产；WayfarerGameRuntime 仅在 Game/PIE 世界把带迁移标签的局部灯从 unitless ×1000／非平方反比还原为 sourceIntensity candela／平方反比，再应用 Config/DefaultGame.ini 的 [WayfarerLighting] 可读性增益（CabinIntensityScale、StationIntensityScale，当前舱内8、站点64，已做独立Play采样；合法0.25–64，非法回落16）。单位还原本身不等于渲染亮度对齐：用户已否决增益1的过暗版本。编辑器每次Play重读，独立包读取打包后的GGameIni；固定曝光不变。只换算一次，保留色彩、位置、锥角、范围、阴影、告警；不改比较地图、方向光或模型材质。后续若交付物改为物理灯光单位，先更新并验证这个契约，禁止再套旧乘数。GPU亮度仍需Play验收，不得仅据数值测试宣称解决。
- MAIN-131 2026-10-23 工作舱照明返修：用户明确否决仅增益8的效果，授权适当重做并选择“明亮清晰的工业工作舱”。WorklightEnabled为运行时可回退方案；按已知16灯sourceId分顶灯/作业/装饰/驾驶舱/入口，允许调整强度、光源尺寸、聚光覆盖、间接光与高光贡献，并对第一人称做有限局部曝光与辉光控制。全局固定曝光、原颜色、位置、range、阴影开关、告警绑定、碰撞与玩法不变；18站点灯、比较图、源材质模型保持。旧v2单位契约仍用于legacy配置，新v3只在Game/PIE启动一次配置，拒绝再换算已变物理单位的资源。实际画面未通过前只标候选，禁止拿NullRHI通过称审美完成。
- MAIN-131 阴影兼容收尾：仅三站54件已核实不透明RuntimeWorld可见网格启用Nanite，5个原材质实例增加Nanite usage；不改原材质参数、拓扑、独立碰撞、两张地图或亮度配置。具体白名单与改前/改后SHA见Automation/Evidence/runtime-world-shadow-installation.json。固定三站预览只接受haven/relay/meadow，在现有QA瞬态World切换参考坐标，不迁移/改写个人档；旧原资源回退能复现VSM警告、优化三站15机位无警告，不等于所有视角或硬件保证。不得据此批量启用透明玻璃/文字/未知网格的Nanite。
- 导入命令只用于首次安装；已有人编辑后禁止重新生成整船。后续只定向修改，并记录范围和验证证据。
- MAIN-125：定向模型使用 model_contract → Staging/Models 唯一包 → prepare_model → 审查 → apply_model。原 mesh 不覆盖，材质按槽名保留，只有显式 NoCollision 且不继承模型碰撞的 visual Actor 可换；不自动调整碰撞，不替换文字。单件/厘米/原轴心/包络门禁不等于视觉与净空验收。restore_model 拒绝覆盖目标后续编辑；不能拿整图备份回滚正常工作。
- 固定三模块的 Python 改完后用 Tools/publish_bridge.py 显式发布完整哈希清单，确认 loader-status 的 generation 与发布匹配再发依赖新代码的写入。只改源文件不会热切换。Play/脏资源延后、载入失败保留旧处理器；启动器/插件/C++/渲染配置不在热更新范围。按 README 操作，不能恢复任意代码端点。
- VerifyUpdates 只用既有 NullRHI 入口，在独立 Verification/qa_* 夹具地图验证；会临时写入合成错误源并 finally 原样恢复，仅在本项目编辑器关闭时执行。失败日志/候选留证，禁止将夹具加进 KestrelLab 或以真实玩家资源作可写夹具。
- NullRHI 通过只证明资源/数据/几何检查，不证明 GPU 外观、阴影、透明排序或实际操作体验。明确分开记录。
- MAIN-126：inspect_surfaces 按当前快照和 Evidence/surface-source-contract.json 核对材质图/源纹理元数据/灯光。repair_surface_graphs 只允许已核实的玻璃RGB与布料Pattern色彩空间遗漏，先完整预检、逐资源备份再保存；不得借此批量改色调、灯光或其他美术。首次导入器已同步修正，但完成标记保护保留，不重跑整船。GPU观感仍需独立验收。
- MAIN-127：VerifyShaderCache 是既有 Run-Headless 的固定 NullRHI DDC 分支，限定 WayfarerPlay/WindowsEditor，只生成派生缓存，不保存源包、不消费编辑队列。必须复核日志材质覆盖、SM6目标、错误/回退及完成摘要，DDC退出0本身不足以验收；不添加 AllowCommandletRendering，不借离线编译启动GPU/窗口。已通过且未变更的编译不重复。
- 旧两个专项、定时派活仍暂停，不借新工程恢复。
- MAIN-131 事故防护：2026-10-23 01:26 UAT 清理了误设为日志目录的 Automation/Evidence，旧原始证据不可视为已恢复。不得将 Evidence、Backups、SourceData、Content 或其它持久资料目录交给会自行清空输出的工具（尤其 uebp_LogFolder / UAT package）；构建只用新建独立临时目录。首次导入/转换/导出必须检查实际资产，不得仅凭完成标记缺失重新生成。重建索引须注明来源、时间和历史证据缺失，不能伪造旧验收结果。
