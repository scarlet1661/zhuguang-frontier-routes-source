# 逐光 Unity 对照试验

用户已明确要求完整迁移至Unity，后续开发以本工程为主；迁移完成前Godot保留为冻结回退版。先读 Docs/MigrationContract.md、../Starship-Interior/AGENTS.md 和 ../Starship-Interior/docs/并行开发.md 顶部 MAIN-082；后者仍为唯一总开发日志，Codex 与 Claude 都需持续维护交接证据。下方对照试验范围限制由MAIN-082当前任务卡覆盖，数据与后台保护继续有效。

- 仅修改本目录。Godot 正式包、入口、project.godot、用户存档及其它 worktree 不动。没有存档读取或迁移接口。
- 编辑 Assets/Wayfarer/Generated/Kestrel.prefab、独立材质和场景。已有 Prefab 后禁止重新 Build 覆盖美术改动；SourceData 为冻结的原始导出。
- 后台首选常驻 Unity 的本地 Automation 文件队列；允许的操作仅 status/list_parts/set_transform/set_material。文件坐标为 Unity 本地坐标，米，旋转为归一化四元数。写入必须 expectedHash，备份在 Automation/Backups。
- 有未保存场景、Prefab 编辑、编译/导入或 Play 时队列等待，不自行保存、关闭用户场景或退出 Play。不要绕过忙碌保护，不启动第二个相同项目编辑器。
- 仅已获准的无窗口检查可启动 Unity：使用 PowerShell 7 的 ProcessStartInfo，-batchmode -nographics，UseShellExecute=false、CreateNoWindow=true、WindowStyle=Hidden。复用 ../Starship-Interior/artifacts/unity-lab-v81/run-unity.ps1。不得用隐藏/离屏图形窗口代替 nographics，不操作鼠标键盘。
- 静态造型、材质近似、碰撞结构、自动化检查、GPU人工观感分别记录。自定义着色器不是逐像素移植，舷梯/门/装卸机构保持静态导出姿态；仪表动态内容和经营玩法未迁移。
- 不自动恢复定时派活、添加网络服务、下载付费插件或上传模型。不得提交 Library、Automation、日志、构建、密钥、商业参考模型。
