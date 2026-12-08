# MAIN406 隔离接手

**当前结论（2026-11-08）**：12件同版720p/1080p实拍已完成，各3图。绑定/恢复检查通过，视觉收益未达到明显减轻玩具感的要求，**不接入、不发布**；桌面保留MAIN405。原图索引与结论见`Exterior406/originals-for-claude.json`、`review.json`。下方准备说明为运行方法，不代表仍要重跑。

本轮修复了三个取证问题：暂存`Exterior406_P.pak`时改为`Exterior406.pak`，与utoc/ucas同stem；曝光取`LocalPlayer::CalcSceneView().FinalPostProcessSettings`；两机位留在现装机库Y=-2400 cm墙内并核对实际渲染机位。早期长焦机位在墙外，虽然自动化结束，三张灰屏仍明确拒绝。原失败与输入保留在`compare-combined/180f95f3…/attempt*`；不将它们计入6张有效图或视觉通过。

隔离验收工具，不是已发布的游戏更新。candidate-p0（c162f21a…92db）已冻结接收；8件共13,743三角，12个原生资产已通过NullRHI检查与独立重开。GPU观感尚待实拍，不提前安装。

当前采用**主8件＋备用4件的一次合并对照**。`candidate-engine-joints-p0`（fb094241…2304）4件、2,096三角已通过隔离导入及重开，原12资产SHA未变，未新增贴图；合计12网格、16资产、15,839三角。`joints.py preflight/import --sha <备用包完整SHA>`只允许该4件及已验主包，已完成导入无需重跑。

主包完整SHA仍传给 `compare.py --prepare ... --native-receipt ... --with-joints`、`bundle.py --sha ... --with-joints` 和 `capture.py plan/build/capture --sha ... --with-joints`。合并输出固定在 `Exterior406/compare-combined/<两包身份摘要>/`，cook使用独立OutputDir；旧8件的资产、cook与编译证据保留。新版每档仍为3张，禁止用旧8件回执替代12件实拍。已经完成的prepare/cook/build直接复用，只执行空闲后的capture；不为续作重新生成。

1. `python -B Tools/Exterior406/compare.py --plan` 更新固定取景。720p / 1080p 各只拍三张：斜侧原版、同机位候选、后侧候选。前两张才是一组严格前后对照；后侧只检查收口。源包围盒留边不等于原生机位无遮挡。
2. 收到完整 SHA 后，先运行 `python -B Tools/Exterior406/native.py preflight --sha <完整包SHA>`：只读核对清单全部条目、白名单、槽位与消费文件，不创建宿主。通过后明确执行 `native.py import --sha <同SHA>`，沿用既有普通权限、无窗口及CPU/内存门禁，在 `Automation/Work/Exterior406Assets` 创建资产，再用独立NullRHI进程重开。网格路径固定为 `/Game/Exterior406/Meshes/batch_013_<part>`，不写正式 Content。不覆盖已有或半成品宿主；失败先检查保留日志。只有创建成功而重开未完成时，才用 `native.py reload --sha <同SHA>`，输入和工具身份须完全相同。
   原生检查包括三角预算、两层UV、法线、原点/包络、槽位与私有MI映射、无新增碰撞，以及纹理颜色空间/压缩；创建与重开证据须一致。成功输出 `Automation/Evidence/Exterior406/native/<SHA>/native-assets.json`，含 `candidateManifestSha256`、实际 `reopened: true` 和 `files`（宿主相对路径 → SHA）。所有消费的纹理、材质和网格必须登记，文件存在不算导入通过。
   **材质接法补充**：作者现稿以真实几何倒角和网格法线表现边缘，允许只有BaseColor/ORM；无需补无作用的平坦法线图。若实际交付有DirectX法线图，才按线性、不翻绿接入。BC为sRGB，ORM线性按R/G/B接AO/粗糙度/金属；AO不乘入底色。原锁定契约不改，本条与ArtRequests MAIN406记录此适配澄清，不要求作者重做包。
3. `python -B Tools/Exterior406/compare.py --prepare <完整包SHA> --native-receipt <原生回执>` 生成一次不可覆盖的测试 INL 与输入身份。缺包、缺原生回执或身份不符直接停止。源包、正式插件和已安装程序不写入。
4. `python -B Tools/Exterior406/capture.py plan --sha <同SHA>`只读检查原生重开、生成的INL和MAIN405基线身份；准备不全时在创建测试目录或启动程序之前停止。`capture.py build --sha <同SHA>`复用原Shipping编译宿主，只在宿主覆盖`WayfarerTerminal372Audit.inl`并补必要include，结束恢复宿主源码/程序；不写正式插件。`python -B Tools/Exterior406/bundle.py --sha <同SHA>`仅烹制隔离命名空间并生成独立IoStore/Pak，不改正式容器。
   最后用`capture.py capture --sha <同SHA> --height 720`及`--height 1080`。沿Review381现有无窗口/无输入守卫，但固定使用MAIN405普通包的资源身份，phase 108合成档仅用于外观比较，不复跑货运/维修。每档三张原图，与同包完整回执绑定；有旧版本、不同输入、未恢复组件/相机、曝光差异或截图变化时不复用。本工具的testOnly程序不可发布；正式接入后仍走普通客户端发布验收。候选未正式交付前不启动以上编译/烹制/客户端动作。
5. INL 对选中件切换网格和私有材质，保留原组件 OverrideMaterials，结束或受控失败时恢复原数组；其它静态组件的变换、碰撞、投影、可见性和会话必须不变。强引用避免候选切出后被 GC 回收。相机恢复原位置、视角、曝光设置与 Tick 状态。无 Simulate、存档写入或 OS 输入。
6. GPU 仍须无用户游戏且连续 20 秒 ≤15%。比较前最终原生曝光必须为固定值，前后相同；不改灯光/曝光/AA来替候选遮问题。机位若被港站遮住，先选一个同档无阻挡的停船场景，双方共同修正取景，不只给候选换有利角度。

**验收边界**：`Exterior406/importer-check.json`仅记录合成输入的工具检查，包括两纹理方案、冻结文档变化拒绝、未交付包拒绝和比较输入身份；临时夹具已清理。这不代表C++已编译、UE已导入或GPU通过。现有飞行数值不改。新增原生画面才可据此判断正常视距有无实质改善；通过后另按既有普通发布流程更新桌面。

等待期间的运行器检查见`Exterior406/capture-tool-check.json`：当前基线身份、旧版/个人档路径拒绝、缺原生重开拒绝、三图完成回执与容器边界，只用临时合成文件。可用`python -B Tools/Exterior406/check_capture.py`复测工具变更；工具未变不重复跑。实际原生导入与cook结果在`Exterior406/native/c162f21a…/`，编译与GPU结果分别另记，不沿用合成检查结论。

本轮恢复说明：导入已保存12资产后，检查器获取编辑器Subsystem实例返回空；已按项目既有ConsoleR1工具改用CDO读取。`native.py recover --sha <同SHA>`只允许事先写明的`recovery-plan.json`（原input/失败日志SHA、12资产完整SHA清单）且材质创建器未变；只读检查与独立重开，前后资产SHA须完全相同。失败create日志保留，成功证据为inspect/reload，不伪造create通过、不重导入。该恢复不是普通重复执行入口。
