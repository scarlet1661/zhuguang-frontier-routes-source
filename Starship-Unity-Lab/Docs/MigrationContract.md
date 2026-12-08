# MAIN-082：完整 Unity 迁移契约

## MAIN-120 本地问题报告

游戏中按 **F8**，或 **Esc → 报告问题**。现场暂停后在截图上点选问题位置，写一句描述，点击“保存报告”，再“复制报告信息”粘贴给 Codex / Claude。截图未取得时会明确提示，仍可保存坐标报告；如需图片，在 Unity 的 Game 画面内重新按 F8。没有自动上传，也不会打开系统窗口。报告关闭后恢复原航行/装卸；报告期间失焦则留在暂停状态，需用户继续。

编辑器报告写入 `Starship-Unity-Lab/BugReports/BUG-…/`，独立玩家版写入 Unity persistentDataPath 下的 BugReports 子目录，实际路径由复制信息提供。包含 report.json、说明.txt、可用时的原截图 screenshot.png 和点选后的 marked.png。原图保留；标记是左下原点0–1坐标。camera/player/flight 坐标、碰撞源ID/路径、最多12个渲染包围盒候选用于定位，候选可能被遮挡，不能当精确可见面命中。截图仅来自游戏渲染，不获取桌面内容。

实现位于 Runtime/Application/BugReport.cs、UI/GameUIBugReport.cs；GameRoot.InputBlocked 和 Player.ReportModal 负责临时冻结/鼠标状态。报告不调用 Pause/Checkpoint，不读SaveStore、不复制campaign；只序列化诊断白名单，无完整经济账目/账号。输出目录成功整组重命名后才显示“已保存”；失败保留编辑、可重试，重复保存同一报告不新建。测试从既有 RuntimeVerification 调用，必须传入合成目录，禁止用真实存档或报告测试。GPU截图/实际界面仍需Play人工确认。

## MAIN-112 URP 渲染迁移

Unity 6000.6.6f1 自带的 URP 17.6.0 为当前管线，Graphics 与全部 Quality 档引用 `Assets/Wayfarer/RenderPipeline/WayfarerURP.asset`，配套 `WayfarerRenderer.asset` 使用 Forward+。保留1.0渲染比例、HDR、4xMSAA；逐像素主光/附加光与阴影、探针混合/盒投影。附加阴影图集4096，分档128/256/512以容纳现有点光源；没有修改场景的灯光节点/位置/颜色/强度。显示器与GameView实际尺寸仍由用户控制。

95份原 Standard 独立材质已增量改为 URP/Lit，GUID、原颜色/贴图/金属/光泽/发光参数保留并逐份核对。`_Color/_MainTex/_Glossiness` 映射到 `_BaseColor/_BaseMap/_Smoothness`；发光材质必须同时保留 `_EMISSION` 与非黑的 Emissive GI 标记，否则 URP 导入器会清掉发光关键字。BakedEmissive 仅用于保留原可见发光，不会自动烘焙场景。不要调用旧 LabBuild 重新生成当前资产。

IndustrialFinish、CanopyGlass、DoubleSidedPBR、WorldLabel、InstrumentText 保留原属性/GUID与旧 Built-in 后备分支，新增 URP 首选分支。工业磨损/织物算法沿用；金属接入 URP PBR、反射和灯光。玻璃预乘透明、双面、不写深度、不投不透明影；两种文字继续 ZTest LEqual / ZWrite Off，世界标签背面剔除、镜像仪表双面。WorldTextPresentation/InstrumentPresentation 通过 `RenderPipelineManager.beginCameraRendering` 维护动态图集及绑定，并在 Release 注销。

固定迁移队列 `Tools/Send-UrpCommand.ps1` 只接受 inspect/migrate/persist/repair_keywords/verify，复用原 BusyReason，不操作场景或输入。写操作需要最新plan哈希及备份，不调用 Save Project；dirty材质仅在完整序列化值与磁盘副本经URP自身校验后的结果完全相同时接受，否则拒绝。配置落盘只精确替换管线引用字段。迁移后日常只用 inspect/verify，migrate 拒绝覆盖已有管线。

验收分层：95份参数审计、URP384项原生检查、原有几何/通行/UI检查及打包592项合成运行已通过；额外打包检查确认管线、光照设置与玻璃/字体Shader存在。所有运行使用Null图形设备，不代表玻璃反射、动态闪烁、实际深度遮挡或灯光观感已验收。证据见 `../Starship-Interior/artifacts/urp-migration-v112/`。游戏/经济/碰撞/存档协议未改，真实存档未访问；CL-111驾驶舱资源与a19ae8c保持一致。

## MAIN-097 世界文字遮挡与字体生命周期

实体TextMesh统一使用WorldLabel深度材质；实时仪表使用InstrumentText，两者均ZTest LEqual/ZWrite Off，HUD仍为屏幕UI。当前船/世界/设施/货物预制体直接维护，不再绑定GUI/Text Shader。运行中新建货箱必须经WorldTextPresentation.Register登记，原有字形尺寸按字号同比保留；字体图集变化、LateUpdate与现有相机onPreCull恢复材质绑定。不得为文字另开覆盖相机或禁用墙体遮挡。

原生Editor合成检查负责字体纹理/字形边界和Shader导入，Null候选检查负责新货箱/材料回退及装卸流程；均不能代表GPU遮挡观感已验收。PreviewScene检查须显式Release临时字体材质/事件，静态相机与字体事件只在Play/运行中注册，避免销毁预览后访问旧TextMesh。游戏视图禁用低分辨率预览的修复只操作既有GameView，不打开或聚焦窗口；窗口大小仍由用户决定。

## MAIN-092 贸易、供需与升级一致性

GameUI保留市场完好参考价，同时显示在船药品品质与按实际质量计算并取整的首件售价。药品买入预估差价明确按新货完好品质估算；已有受损库存时，QuoteDetail预览加权混装后品质，避免将参考差价误认作实际回报。无预览写入、不改变价格/库存/货损/升级/存档规则。

CommerceVerification接入原无窗口候选入口：24/28/32U物理装满与货位/仪表、三档设备显隐/隔热/可靠性、报价时效/写锁保护、三站批量拆单成本、到港预测一致/不重复刷行情、温室供应跨界与恢复、药品实际混装和价格显示。192134包346/346、原生UI80/80已通过并更新桌面；修复前负向证据及旧文案断言错误保留。验证全用合成档，未访问个人存档，GPU和人工体验仍未验收。

## MAIN-091 航行与冷链维修事务

GameRoot.Act对可执行的授权动作先调用Flight.Checkpoint，再提交Session.Act，与原Godot终端边界一致，避免新维修状态关联旧航行位置。检查点失败拒绝动作、安全停车，保留备件与钱；恢复后可重试并从驾驶位一键继续导航。非法/只读动作不额外保存。存档结构、热模型、故障概率和收费不变。

VoyageVerification通过现有nographics候选入口、专用合成档验证医疗泵故障/风机故障/平静航次、自营冷货电池耗尽及受损出售，执行公共E/终端/导航/物理装卸路径。终端面板暂停航行与计时是原设计，离座行走继续巡航。包含写锁失败、重试、合成重载、货损不回升与费用只收一次。185725候选210/210并已更新桌面；修复前负向报告和首轮测试自身目标断言错误保留。GPU与人工操作未验证，个人存档未访问。

## MAIN-090 舱内交互与装卸复查

GameRoot.NearbyStation保留Godot最近1.25m水平距离、0.7m高度约束，InteractionHint/Interact/Act共享实际目标；桥台与接驳通信只在voyage.legacy启用。E恢复外部返回/入座/离座/终端/后部照明开关，警示锁定与普通照明切换分开；CabinStatus和CabinReflections共用EmergencyLighting，后者仍禁止Null/编辑器检查提交渲染。RemoteServices/Travel保留暂停与模态门禁，内部终端必须站立且靠近。

新InteractionVerification接入既有packaged verifier：完整旧终端链、灯光/交互、混装买入/部分卖出、保存失败不提交或启动装卸、忙碌时不重复交易。合成期初金额必须沿用Economy/TransitVerification的legacy_paid×1010规则，保留两次错误夹具报告，不放宽账目校验。181031运行包127/127、原生UI80/80，桌面已更新；未改CargoPresentation运动/几何或个人存档，GPU仍待人工验收。

## MAIN-089 现有体验补齐与验收边界

本轮仍由主控执行，旧 worktree 与定时暂停。对照旧版功能逐项核对，不把旧模型生成器、专项测试脚本或 Godot 编辑器工具当成必须重写的玩家功能。

| 原体验 | Unity 对应入口 | 验证与边界 |
| --- | --- | --- |
| 一键航行、三站机库、供需/温室事件、订单/贸易/改装 | FlightController、GameSession、GameUI | 已有完整打包合成往返，新增手动接管后恢复导航；不增加出航步骤 |
| 船壳、内饰、门梯货梯、搬运/固定装置 | Kestrel/World/Fixtures 与 Presentation | 复用 MAIN-083/085 的资产与碰撞证据，本轮不重新生成或改变几何 |
| 任务指引、地图、实体终端 | GameUIExperience、GameUI、InstrumentPresentation | 补回目标位置/物理货量/冷链取舍，M/J 可再次关闭；旧约定检查与维修仍可操作 |
| 市场库存/价格、预计差价、持货成本、账单/账本 | 站点服务与 J 日志 | 只读调用现有经济规则，区分报价/已成交、委托预留/实际在位及已损品质 |
| 可选手动驾驶与离席自动制动 | FixedStep → FlightController.Tick | W/S 调速、A/D 转向、上下俯仰；停靠、未收梯、只读、面板/暂停/行走分别门禁，一键仍为默认 |
| 灵敏度、安全位置、存档失败退出 | 暂停菜单 | 手动调整/恢复；先尝试保存，失败才提供明确的放弃选项；不静默丢弃、不修改存档格式 |
| 原 Godot v8 导入 | 主菜单显式文件选择 | 仅合成文件验证；兼容保留固定市场的有效数据，不为补字段擅自升级个人档案 |
| 截图、焦点与开发诊断 | F12、失焦暂停、日志/后台验证 | 普通截图已迁入；Godot 专属 Shift+F12 渲染对比诊断不复刻到 Unity，不影响运输玩法 |

桌面候选改用普通 standalone 构建（BuildOptions.None），不再默认打入远程开发 PlayerConnection。此变更移除不需要的调试广播，不表示已确认用户 UAC 弹窗根因；不设置 RUNASADMIN、不关闭 Windows 安全功能。候选未通过无窗口验证前不更新桌面。

本轮补修46份原有Standard发光材质的关键词/EmissiveIsBlack标记，保持原颜色、亮度、金属和光泽；固定白名单命令inspect_world_emission/repair_world_emission需哈希和无脏资产，备份后操作。无图形Null设备没有Shader颜色属性元数据，因此打包测试只检查实际绑定/关键词/标记，颜色使用编辑器原生资产核验；不能以HasProperty=false误报材质丢失。最终174731包76/76通过并更新桌面，UI80/80、材质46/46原报告均保留。

着色器仍是已有 Unity 近似，GPU透明/阴影、人工操作和帧率须独立验收。最终报告、候选与已发布状态见总日志 MAIN-089；不能用逻辑检查替代实机画面或宣称两引擎逐像素一致。

## MAIN-085 材质与舱内照明修复

`verify_game_appearance` 在独立 PreviewScene 检查实际游戏嵌套船资产、原金属参数/线性纹理、玻璃贴图、16盏灯、4个舱内反射探针和Shader导入错误，不渲染。`inspect_game_appearance` 返回固定资产集合的 beforeHash；`repair_game_appearance -ExpectedHash ...` 只恢复冻结导出遗漏的字段，逐资产脏状态保护，备份到 Automation/Backups/appearance-*，不会重新生成船Prefab。此操作用于本次迁移修复，不应对后续人工美术修改无条件重跑。

玻璃使用自有原贴图及线性红通道粗糙度，透明双面、背面法线反转，不再丢失粗糙变化或投射不透明窗板阴影。工业材质仅恢复源shader明确声明的13项双面属性，保留现有漆面/金属/织物数值。原10盏投影灯恢复软阴影和逐像素照明，6盏补光仍无阴影；灯色、强度、位置、范围不改。四个原Reflection节点增加局部盒投影探针，原尺寸/强度0.55。

CabinReflections只在正常图形运行且画质启用实时反射时，启动及应急灯状态改变后分帧更新探针；编辑器静态查看、PreviewScene及batchmode/nographics不会提交反射渲染。不是实时逐帧镜面，也未复制Godot所有灯光层/材质效果。实际GPU玻璃排序、阴影偏差、反射与性能仍须单独人工验收。

用户明确要求将完整项目迁入Unity，后续更新以Unity为主。目录暂保留Starship-Unity-Lab避免破坏用户已打开的工程路径；对照场景和可编辑Prefab保留。Godot冻结为回退/只读对照，未经用户明确执行存档导入，不读取、复制或写入个人Godot存档。新Unity存档与旧引擎完全隔离。

## 分工与边界

2026-10-20 最新控制：两个专项 worktree 已按用户要求停止；用户随后让主控继续迁移，未授权恢复专项。以下历史分工对应的本轮文件现全部由 MAIN 在主目录接管，原两个 worktree 保持不动。单写者与实际验证以总看板 MAIN-082 最新记录为准。

- GAME-013：Runtime/Domain/**、Editor/Verification/DomainVerification.cs、原玩法交接/经验。逐项移植mission/economy/cold_chain/greenhouse/cargo_standard/cargo_payload数值与状态；只纯C#，不依赖UnityEngine，不操作文件。主控负责持久化IO、相机/航行/UI整合。
- ART-013：Runtime/Presentation/**、Editor/Migration/WorldImport.cs、Editor/Verification/PresentationVerification.cs、Assets/Wayfarer/World/**、SourceData/world*、新增Godot只读导出组件scripts/unity_world_export.gd、原美术交接/经验。保留原船Prefab不覆盖；移植原站点资产和门梯/货梯/装卸/升级视觉机构，复用原网格与稳定sourceId。主控负责公共导入入口/游戏场景组装。
- MAIN：Runtime/Application/**、Runtime/UI/**、Editor/Migration/GameBuild.cs、公共后台接口/验证入口、持久化IO、根说明/看板、集成发布。共享文件只主控修改。

## 运行时公共接口（命名固定，增加辅助方法可以，改变这些签名先报告）

namespace `Wayfarer.Game`，GAME提供：

```csharp
public sealed class ActionResult { public bool Ok; public string Message; }
public sealed class GameSession {
 public Dictionary<string,object> Data { get; }
 public event Action Changed;
 public event Action<string> Notice;
 public GameSession(Dictionary<string,object> initial, Func<Dictionary<string,object>,bool> persist, System.Random random);
 public static Dictionary<string,object> Initial();
 public static bool Valid(Dictionary<string,object> data);
 public ActionResult ChooseDestination(string id);
 public ActionResult SelectOrder(string key);
 public bool Allowed(string action);
 public ActionResult Act(string action);
 public Dictionary<string,object> Quote(string good,int qty,bool buying);
 public ActionResult Trade(Dictionary<string,object> quote);
 public Dictionary<string,object> UpgradeQuote(string key);
 public ActionResult Upgrade(Dictionary<string,object> quote);
 public bool DepartFree(Dictionary<string,object> flight,string destination);
 public bool SaveFlight(Dictionary<string,object> flight);
 public void AdvanceVoyage(double delta);
}
public static class GameJson {
 public static string Serialize(object value);
 public static object Parse(string text);
 public static Dictionary<string,object> Clone(Dictionary<string,object> value);
}
```

Data保留原Godot字典键和单位（米/秒/CR/U），数值接受解析为double/int/long，不混入Unity对象；嵌套Dictionary<string,object>、数组List<object>。GameSession提交前先调用persist，失败不更改Data/发成功事件；Notice只状态通知。随机源可注入用于确定性合成验证。不得以简化重写改变供需、账本、冷链、事件或既有一键流程。补充静态Economy/ColdChain/CargoStandard查询方法按源码PascalCase命名，并在交接列明。

namespace `Wayfarer.Presentation`，ART提供组件：

```csharp
public sealed class ShipPresentation : MonoBehaviour {
 public void Bind(Transform shipRoot);
 public void SetDocked(bool docked, bool instant=false);
 public void Tick(float delta);
 public void SetDoor(string door, bool open); // cockpit / boarding
 public bool BoardingReady { get; }
 public void SetLift(float floorHeight,float gateOpen); // Unity米，floorHeight与原Y相同
}
```

船内固定在局部原点，外部世界随飞船逆姿态变换。Unity坐标相对Godot反射Z；Data.flight.pos仍保存Godot坐标，主控适配，不能双方重复翻转。ART装卸组件可先使用独立Payload DTO和start/end事件，禁止直接改经济Data/读写存档；具体接口先回报后与主控冻结。资产导出/动画不得重建覆盖人工Prefab。三个站点原点转换后haven=(0,0,0),relay=(0,0,6000),meadow=(-4800,0,3000)。

## 验收

MAIN-094：CargoStandard.Plan的委托地址从前端分配、自营地址从已安装容量末端逆序分配。必须保证解除/新增委托预留时已在船自营货物地址不变，否则按货位增减生成的搬运队列会误运自营箱；不得只核验最终库存总数。FlowVerification实际运行四种连续委托，检查承运任务角色/数量、原位余货、自然停靠、重复动作拒绝和存盘。539/539通过，桌面211300；存档格式不变，原24U摆放不变，升级旧档显示按新稳定顺序重建，无个人数据迁移。

MAIN-093补入PersistenceVerification，由既有RuntimeVerification在Null图形设备下调用。其独立合成档位于当次Verification/GUID/reentry内；通过一次性内部回调重新加载Wayfarer场景，执行与正常入口相同的GameRoot.Initialize，再卸载全部新场景组件，禁止用个人存档或在同一GameRoot上重复Bind。当前467/467通过，含121项新检查；生产保存格式、经济和表现逻辑未变，桌面保留192134，205857为验收候选。退出保存门禁/全组件重建属于自动化流程验收，不等于GUI退出重启或GPU验收。

装卸动画是已提交货单的暂态表现，不持久化动画帧/车位；重载用Cargo.Sync重建最终货位，不重放成交。一键航行读档从安全悬停恢复，位置、冷链货损、电池、维修与升级持久化。更改这些边界须先维护合成重入检查，不能以播放完成才写账导致退出丢失已成交货物。

范围是完整现有体验：主菜单/暂停、第一三人称、舱室交互、三站航行与机库、门梯货梯及搬运、订单与贸易、供需及温室恢复、冷链故障维修、升级及视觉效果、日志/提示/存档安全和桌面运行包。新增战斗/多人/复杂驾驶不在范围。

先各自编译及合成检查，再主控逐差异整合、完整路径验证。源Godot规则和已有测试是对照依据，未端口功能必须登记，不以玩具版本冒充完整迁移。不得接触真实存档，测试只合成数据；不启动图形窗口，不输入或抢焦点，不关闭用户运行的Unity。主控当前Unity已打开，只用已配接口安全调度；各独立worktree可以通过获准-nographics入口检查，但不得启动同项目第二实例。完整GPU体验与用户人工操作需单独验收。

## MAIN-084 驾驶与舱内仪表检查入口

`Tools/Send-UnityCommand.ps1 -Operation verify_game_ui` 只在常驻编辑器空闲时使用独立 PreviewScene，测量实际字形边界/行距、驾驶座与生活区仪表网格视线、缩放布局和交互路由。三块屏的权威面为 n00088、n00130（驾驶舱）与 n00210（生活区）；第三块不能用驾驶座视点验收。屏幕文字使用 Resources/InstrumentText.shader，按字体实际包络适配，并跟随字体图集更新，不能再把 characterSize 当作米制字高。新原生字形或布局检查失败时保留原报告。

驾驶UI的模态/暂停门禁由 RunHelmAction 与 GUI.enabled 同时实施；StationActions 由实际面板与专用检查共用，舱内维修不经驾驶门禁。鼠标区域按当前像素位置转换，不能依赖上次 OnGUI 的 Hovering 缓存。测试不调用系统输入；预览场景的 ApplyCursor/OnDisable 禁止改变光标。候选包继续由原 batchmode/nographics runner 测试，实际GPU透明度、字体观感与人工点击体验必须单列未验收。总开发日志维护在原并行开发.md，Claude接手也须续写，不另建平行看板。


### MAIN-122 驾驶舱侧壁接触保护

`Generated/Kestrel.prefab/CockpitWallContacts` 的两份静态MeshCollider引用当前 `CockpitWallReturnLeft/Right` 原网格，封住柜体靠门端部可绕入内饰后的路径。它们是技术碰撞，不是可见美术，不随 `CorridorSample` 视觉重装删除。既有柜体、门、人物、动画均未改。Claude若更改这两块壁板，交接列明网格/变换差异，由Codex重绑接触、验证通道与入座；不得自行移除。复测入口为固定队列 `verify_installed_cockpit_contacts`（须当前Prefab SHA），运行包的独立合成验收同时包含82项接触/通行回归。唯一任务状态仍在共享开发日志MAIN-122。
