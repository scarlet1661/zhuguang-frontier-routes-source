# 逐光 Unreal 游戏工程

<!-- K01-FIRST-HAUL-20261213 BEGIN -->
**当前阶段强制执行**　开始、换手或压缩恢复时完整读取 [工作区 AGENTS.md 的首趟货运临时要求](../AGENTS.md)。必须包括第 8–14 条与七节复盘。启动、压缩恢复或换手如未看到原文，先在主工程执行 `C:/Users/A/AppData/Local/Programs/Python/Python313/python.exe -I -S -B -X utf8 Tools/Workflow/first_haul_context.py --read`，再核对当前交接和实拍。长期货运、清晰多泊区、弱化门字、红隼内外同档、货物锁固、量子航行逐项保留。整组体验优先，撤掉失败设计，禁止为局部细节反复构建或迁就协作者交付。达成原目标后和上级临时段一起移除本段。
<!-- K01-FIRST-HAUL-20261213 END -->

检索对方历史后，使用 `read_project_turn(source,time,role,offset)` 分页读取玩家原话或对方公开答复，避免把截断的摘要误作完整约定。

Codex 与个人 Claude 桌面 Code 共用 `Docs/开发交接/当前.md` 顶部有标记的共享交接段。每次换手先读该段并核对工作树；交还时原位写回负责者、关键选择及原因、已验结果和证据路径、待决或失败事项及下一步。对方会用这些事实继续工作，详细原话再查对应的项目对话。

跨端查主开发对话：用 `recall_project_history` 指定来源 `claude`，或在工程根目录运行 `py -3.13 -B -X utf8 Tools/Workflow/opencode/recall.py claude "关键词"`。只检索桌面绑定的「逐光 · 主工程开发」，不含其他聊天。Claude Code 已有原生只读子代理 `project-review`，用于工程验收；美术互审仍走独立作者。

本项目的 Claude 仅指个人账号。当前工作、桌面基线、待验问题和证据入口共用 Docs/开发交接/当前.md；交班时更新同一页。每条项目消息按 ../AGENTS.md 取一次协作者增量；OpenCode 用 get_project_contributor_status。遇到变动再取细项。旧聊天按关键词用 recall_project_history，日志先定位故障行。已有文件片段足以判断时直接使用本轮上下文。

开工或交接用 python Tools/Workflow/start.py refresh 建索引，按任务查 Docs/开发入口.md。新阶段、设计取舍、派工、发布查 Docs/用户长期约定与设计意向.md 对应主题。未完成的依赖、原图、玩家既定要求和证据以原件为准。编译测试优先用 project_dev_check，功能交付或发布前用 project-review；美术与Claude 双向互审。OpenCode 工具和历史检索细则见 Tools/Workflow/opencode/入口.md。

个人存档、Unity/Godot 对照版及用户未提交改动受保护。使用独立合成档、普通权限、后台无窗口及原有停止和占用检查，禁止自动操作玩家桌面、整船重导或以旧灰模覆盖现装。NullRHI、CPU 和离线数据只能支持对应结论。真实客户端验收优先于辅助渲染。验证范围跟随实际变更，复用未受影响的验收。

专项执行前按主题查 [Unreal 开发与验收约定](Unreal开发与验收约定.md) 的对应条目，原条款持续适用：

- 变更计划、测试、清理或共享日志：MAIN394、plan.py、CleanupScope、shared_markdown。开工先确定影响路径，保护证据、工作树、可恢复输入与回退。构建只使用独立临时目录。
- 资源制作、玩家可见文案或协作者派工：先读 Docs/文案评审/玩家界面文案必读.md、美术任务另读 Docs/美术资源与优化清单.md。按项目约定使用同机位实拍与原图，CPU 预览注明来源。
- 编辑器、导入、碰撞、着色器、补光与实拍：查对应工具名、编辑器占用、普通权限后台验收、GPU 验收政策更新。不得与已加载的同一资产争写。调度遵守 acceptance_session 和玩家停止指令。
- 正式版、迁移、旧夹具和发布：遵守公开版本、planned_release、实际快捷方式与保存恢复约定；选定并通过隔离验收后才接入桌面。标题为「逐光：边境航线 0.1.0」，更新「整装出港」，MAIN 仅在内部使用。旧编号专项在 Unreal历史验收.md 按编号或工具名找原条款。涉及历史授权时核对当时范围。
