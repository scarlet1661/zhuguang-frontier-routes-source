# 逐光 Unity 开发约定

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
