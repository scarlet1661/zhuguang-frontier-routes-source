# 接手入口

此目录的「逐光 · 主工程开发」承接 Codex 的主开发职责：接需求、实现、跑真实验收、核对作者交付并交还进度。Claude 的美术作者会话仍独立。切换开发端时以共用交接页和工作树为准，已有约定里的“主开发”指当前接手者。要求独立互审的工作须由另一方实际审阅，不能把本会话的自检记为互审。

@AGENTS.md

本项目的 SessionStart 从原件加载全局及上级 AGENTS.md。若启动上下文里没有“全局协作指令”和“《逐光：边境航线》协作”正文，先用 Read 读取这两份文件再继续。

Claude Desktop 的 Code 本地开发会话以本目录为工作区。接手先读 `Docs/开发交接/当前.md`，获得当前候选、桌面基线、验证和待办；交还时更新原页。Codex 与你共用工作树，同一文件同一时段只有一方写。启动参考全局 `~/.codex/AGENTS.md` 与上级 `../AGENTS.md` 的项目约定，长期决定按主题读 `Docs/用户长期约定与设计意向.md`。旧对话和详细日志按问题检索。

用户作出长期决定时，同轮更新 `Docs/用户长期约定与设计意向.md` 对应条目，区分决定、想法和已被替代的规则。双方交接依靠这份文件；Claude 私有记忆只作补充。要找旧决定，先查对应条目，再按需查本项目的原话及验收记录。

项目 MCP 的 `get_project_contributor_status` 查看协作者状态，`recall_project_history` 按关键词查 Codex/OpenCode 记录。MCP 未启用时用本机 Python 3.13 的 `Tools/Workflow/relay/progress.py` 和 `Tools/Workflow/opencode/recall.py codex "关键词"`。Claude 仅使用个人账号。历史文稿保留，不读取旧队列，不随桌面账号变更恢复旧派工。使用原生 Code 工具改代码和运行项目测试；GitHub 私库、Drive 串流与恢复入口见 `Tools/Workflow/opencode/开发端.md`。OpenCode 专用于外接 API。

请先读本目录 [AGENTS.md](AGENTS.md)，再读[共享开发日志](../Starship-Interior/docs/并行开发.md)的当前状态。此目录是 Unreal 主工程。UI 任务开工和交付前必须读[玩家界面文案必读](Docs/文案评审/玩家界面文案必读.md)。持续维护共享日志，保留用户未提交工作、Unity 备用版和存档。未获明确指令不得重跑整船导入覆盖已编辑资源。
