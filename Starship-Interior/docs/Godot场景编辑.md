# 飞船场景编辑

## 直接查看

打开本目录上一级的 `project.godot`。在 Godot 左下角“文件系统”中双击：

- `res://scenes/ship/kestrel.tscn`：完整飞船，包括外壳、内饰、舱门、舷梯、货梯、灯光、碰撞和升级设备。这就是游戏实际使用的场景。
- `res://scenes/ship/interior_workshop.tscn`：内饰剖视工作台，临时隐藏外壳、顶板及部分近侧墙，方便看清船内。它引用完整飞船，只作查看；这里的隐藏设置不会带进游戏。
- `res://src/main.tscn`：完整游戏入口。场景树中的 `Kestrel` 是同一份飞船实例，不再是运行后才生成的空节点。

在场景树选中节点，把鼠标移到 3D 视图后按 **F** 聚焦。查看船内时优先打开剖视工作台；需要改模型时切回 `kestrel.tscn`。编辑器中的 3D 视图不必运行游戏就能查看网格与材质。

**F5** 运行完整游戏；这会正常使用你的现有存档。**F6** 运行剖视工作台只有静态预览相机，不进入运输任务、不建立玩家存档。完整飞船本体没有玩家或相机，单独 F6 不等同于完整游戏。动态仪表内容需要运行游戏才能刷新，编辑器的静态视图不代表仪表失效。

## 找到要改的部分

| 场景节点 / 搜索词 | 用途 |
| --- | --- |
| `CabinDetail`、`Cockpit`、`ConsoleCenterInsert`、`PilotSeat` | 驾驶舱、座椅、仪表台与内饰 |
| `Habitat` | 生活区常用零件 |
| `Cargo`、`WorkingCompartments`、`CargoBay` | 货舱、货位及设备 |
| `Service` | 维修区常用零件 |
| `HullArmor`、`Canopy`、`PortDrive`、`StarboardDrive`、`ManeuverBanks` | 船壳、玻璃、发动机与喷口 |
| `FlightPressureDoor`、`BoardingPressureDoor` | 驾驶舱门及登船门 |
| `ShipBoarding` | 折叠舷梯、船载货梯和机构舱盖 |
| `LandingMechanisms` | 起落架 |
| `InstalledHardware` | 经营升级后显示的设备 |
| `ExteriorHullCollision`、`CollisionShape` | 外壳碰撞及其他碰撞形状 |

已有有意义的节点名称保留；原匿名节点增加区域/类型前缀和编号，作为查找提示。层级、坐标和可见形状没有因此改变。具体位置以 3D 视图为准。

## 哪些编辑会进游戏

在 `kestrel.tscn` 修改节点的位置、旋转、材质、网格或碰撞，保存后 F5 会加载修改。`scenes/ship/resources/` 中的 `.res` 是真实网格、碰撞、字体或贴图资源，`.tres` 是材质与着色器资源。它们可以在检查器里查看和替换，不是截图或假模型。

- Godot 擅长场景布置、材质、灯光和碰撞编辑。要推拉顶点、重做拓扑，使用建模工具导出原创模型，再替换相应 Mesh；保存的 ArrayMesh 不会自动变成带建模历史的 Blender 文件。
- 共享材质/网格会影响所有引用它的零件。只改一个零件时，先在资源菜单选择“设为唯一”。
- 改变实体尺寸或挪动墙体后，同时检查相应碰撞；可见网格不会自动重烘焙外壳的独立碰撞。不要为了美观删除封闭层或误关碰撞。
- 门、舷梯、货梯、起落架及升级可见性仍由原脚本控制。调整其外观子节点可以；不要随意改运动枢轴、行程、动态节点层级或根节点名称。
- `ship_binding_id`、`ship_runtime_bindings`、`ship_material_id` 是运行绑定。不要删除、手工编辑或复制带绑定的整套机构；新增纯美术零件无需这些字段。复制已有零件时应清除新副本的绑定 ID，不能让两个机构共用一个 ID。
- 不要关闭根节点的 `authored_scene`。正常启动不再执行造型生成器，因此不会把场景编辑冲掉。
- 剖视场景的隐藏覆盖只是工作台视图；别把剖视场景替换成游戏的飞船入口。

桌面游戏是已打包版本，编辑器保存不会立刻改桌面包。完成修改后把场景、依赖资源和开发日志交给 Codex，经过无窗口验证再发布；不要直接覆盖正式包。

## Claude / Codex 接手

先读 `AGENTS.md`、`CLAUDE.md` 和 `docs/并行开发.md` 当前任务，并核对分支及未提交改动。现阶段飞船美术的权威来源是 `scenes/ship/kestrel.tscn` 及其资源；只修改旧 `starter_ship.gd` / `cabin_art.gd` 等构造函数不再改变这份已保存的造型。这些函数保留为迁移基准和动态物件所需的工具，不可自动重新生成覆盖已编辑场景。

迁移导出器 `scripts/ship_scene_export.gd` 仅供明确授权的迁移工作，在获准 headless 入口中输出到全新的隔离测试目录；不是日常美术工作流。当前场景节点命名已进一步整理，重新导出还会丢失这些编辑。

局部编辑应检查受影响碰撞和门梯通路；跨场景或绑定变化需执行 `-EditableShipOnly` 专项及对应完整回归。沿用 `scripts/run-client-checks.ps1`，用 PowerShell 7、`-LogicOnly -Tests smoke:headless_smoke_verify.gd`，输出必须是新的 `artifacts/…` 目录。全流程保留客户端保护，不启动任何图形测试窗口，不读写个人存档。逻辑通过与 GPU/人工观感分别记录。

交付须包含改动场景/资源、基线与提交、实际检查结果和未验证项，并更新已有开发日志。不要把 `.godot` 缓存、正式游戏包、私人存档或商业参考模型提交进仓库。
