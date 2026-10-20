# MAIN-082：完整 Unity 迁移契约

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

范围是完整现有体验：主菜单/暂停、第一三人称、舱室交互、三站航行与机库、门梯货梯及搬运、订单与贸易、供需及温室恢复、冷链故障维修、升级及视觉效果、日志/提示/存档安全和桌面运行包。新增战斗/多人/复杂驾驶不在范围。

先各自编译及合成检查，再主控逐差异整合、完整路径验证。源Godot规则和已有测试是对照依据，未端口功能必须登记，不以玩具版本冒充完整迁移。不得接触真实存档，测试只合成数据；不启动图形窗口，不输入或抢焦点，不关闭用户运行的Unity。主控当前Unity已打开，只用已配接口安全调度；各独立worktree可以通过获准-nographics入口检查，但不得启动同项目第二实例。完整GPU体验与用户人工操作需单独验收。

## MAIN-084 驾驶与舱内仪表检查入口

`Tools/Send-UnityCommand.ps1 -Operation verify_game_ui` 只在常驻编辑器空闲时使用独立 PreviewScene，测量实际字形边界/行距、驾驶座与生活区仪表网格视线、缩放布局和交互路由。三块屏的权威面为 n00088、n00130（驾驶舱）与 n00210（生活区）；第三块不能用驾驶座视点验收。屏幕文字使用 Resources/InstrumentText.shader，按字体实际包络适配，并跟随字体图集更新，不能再把 characterSize 当作米制字高。新原生字形或布局检查失败时保留原报告。

驾驶UI的模态/暂停门禁由 RunHelmAction 与 GUI.enabled 同时实施；StationActions 由实际面板与专用检查共用，舱内维修不经驾驶门禁。鼠标区域按当前像素位置转换，不能依赖上次 OnGUI 的 Hovering 缓存。测试不调用系统输入；预览场景的 ApplyCursor/OnDisable 禁止改变光标。候选包继续由原 batchmode/nographics runner 测试，实际GPU透明度、字体观感与人工点击体验必须单列未验收。总开发日志维护在原并行开发.md，Claude接手也须续写，不另建平行看板。
