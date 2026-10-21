# 逐光 Unity 开发约定

## 代码与美术分工（2026-10-21 用户明确要求，优先于历史分工）

- Codex 主责代码、既定计划推进、技术接口、自动化检查、整合与发布；不制作模型、贴图、材质配色、灯光布置或装饰。缺失美术资源写入 `Docs/ArtRequests.md`，交给 Claude 制作，不能为赶进度自行用新方块/临时美术代替正式资源。
- Claude 主责已授权范围内的美术制作。先读 `CLAUDE.md`、共享开发日志与上述需求单；涉及碰撞、玩法、存档、动画驱动或公共工具代码，先写明依赖，由 Codex 承接。既有模型/材质/场景资产不因代码工作而重建或覆盖。
- `../Starship-Interior/docs/并行开发.md` 仍是任务状态与文件占用的唯一看板；ArtRequests 仅维护资产规格/交付契约，不另造进度账。每项列问题证据、用途、参考基线、文件范围、尺寸/枢轴/接口、保护项和验收条件。Claude 领取和交付时写共享日志，标明提交、资产清单与实际证据；文件已写入不等于 Claude 已收到或开工。
- 对明确授权的代码计划持续推进实现、验证、修复，不逐小步询问；遇到美术依赖先登记并继续独立代码工作。重大新玩法、个人数据迁移及历史记录中明确待确认的阶段不能用“持续推进”代替授权。旧两个worktree及定时保持暂停，未要求恢复时不新建自动化或自行向外部服务发材料。
- 代码/美术共同涉及的 Prefab 或场景先登记单写者；Codex 在美术交付后验收代码接口/碰撞/流程，合格再发布，不能同时覆盖。持续开发日志、保存保护、无窗口/无输入规则保持有效。

当前 MAIN-112：渲染管线已为 URP 17.6.0 Forward+。模型、场景、碰撞、玩法与存档沿用原项目，不重新生成。自定义工业/玻璃/文字 Shader 保留 GUID 并有 URP 分支，文字须保留场景深度和 SRP 字体回调。后续材质不得重新引入 Standard；细节先读 Docs/MigrationContract.md 的 MAIN-112。CLI 的 set_material 已区分 URP/Lit `_Smoothness` 与工业 `_Glossiness`。历史导出器仅留档，不用于覆盖当前资源。

用户已明确要求完整迁移至Unity，后续开发以本工程为主；迁移完成前Godot保留为冻结回退版。先读 Docs/MigrationContract.md、../Starship-Interior/AGENTS.md 和 ../Starship-Interior/docs/并行开发.md 顶部 MAIN-082；后者仍为唯一总开发日志，Codex 与 Claude 都需持续维护交接证据。下方对照试验范围限制由MAIN-082当前任务卡覆盖，数据与后台保护继续有效。

MAIN-082 当前运行入口为 Scenes/Wayfarer.unity，模型仍以原 Generated/Kestrel.prefab 为权威，不重新生成覆盖。World 与 Game 是迁入的独立资产。Unity 存档独立；可选导入只能由用户在主菜单明确选择文件执行，开发检查禁止使用个人档案。后台队列新增固定的刷新、合成检查、一次性导入/组装及构建操作，仍无任意代码或系统命令入口。Builds 下候选的运行验证通过原 run-unity.ps1 的 -Player 分支，只接受本工程候选路径、-batchmode -nographics 和独立合成目录，不启动第二个编辑器、不触碰输入。旧专项继续暂停。

- 游戏实现以本目录为主；Godot 正式包、入口、project.godot、用户存档及其它 worktree 不动。共享日志仍维护于原总看板。可选旧档导入只由玩家显式操作；开发验证只能用合成文件。
- 编辑 Assets/Wayfarer/Generated/Kestrel.prefab、独立材质和场景。已有 Prefab 后禁止重新 Build 覆盖美术改动；SourceData 为冻结的原始导出。
- 后台首选常驻 Unity 的本地 Automation 文件队列；固定白名单及参数见 Tools/Send-UnityCommand.ps1。资产编辑必须 expectedHash，备份在 Automation/Backups；构建写入新的候选目录。文件坐标为 Unity 本地坐标，米，旋转为归一化四元数。
- 有未保存场景、Prefab 编辑、编译/导入或 Play 时队列等待，不自行保存、关闭用户场景或退出 Play。不要绕过忙碌保护，不启动第二个相同项目编辑器。
- 仅已获准的无窗口检查可启动 Unity：使用 PowerShell 7 的 ProcessStartInfo，-batchmode -nographics，UseShellExecute=false、CreateNoWindow=true、WindowStyle=Hidden。复用 ../Starship-Interior/artifacts/unity-lab-v81/run-unity.ps1。不得用隐藏/离屏图形窗口代替 nographics，不操作鼠标键盘。
- 静态造型、材质近似、碰撞结构、运行流程检查、GPU人工观感分别记录。自定义着色器不是逐像素移植；Lab保留静态查看用途，Wayfarer主场景承担动画、仪表与经营玩法，不能以Lab替代运行验收。
- 不自动恢复定时派活、添加网络服务、下载付费插件或上传模型。不得提交 Library、Automation、日志、构建、密钥、商业参考模型。
