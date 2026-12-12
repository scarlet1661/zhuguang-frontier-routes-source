# 接手入口

个人 Claude 的桌面 Code「逐光 · 主工程开发」同时承担主开发交接和指定的美术制作。以共用交接页和工作树为准。Codex 制作的交 Claude 审，Claude 制作的交 Codex 审。切换负责人、恢复会话或接到项目工单时先重读交接页顶部的共享段；在同一段写回关键选择及原因、已验事实、证据位置与遗留项。

@AGENTS.md

历史搜索返回摘要及 time、role。需要原话时用 `read_project_turn`，长消息按 nextOffset 续读。已打开的会话如果还没刷新 MCP 工具表，可用 `Tools/Workflow/opencode/recall.py claude --time <时间> --role assistant`；查 Codex 时换成 codex。

本项目的 SessionStart 分开加载全局规则、项目约定与当前交接段。UserPromptSubmit 在绑定会话里补读变化的交接、规则路径、回执和 Codex 最近公开对话。若缺项，直接使用 `get_project_handoff(peer="codex")` 或运行 `py -3.13 -B -X utf8 Tools/Workflow/project_handoff.py --peer codex`。历史只作核对依据，当前玩家指示优先。

Claude Desktop 的 Code 本地开发会话以本目录为工作区。接手先读 `Docs/开发交接/当前.md`，获得当前候选、桌面基线、验证和待办；交还时更新原页。Codex 与你共用工作树，同一文件同一时段只有一方写。启动参考全局 `~/.codex/AGENTS.md` 与上级 `../AGENTS.md` 的项目约定，长期决定按主题读 `Docs/用户长期约定与设计意向.md`。旧对话和详细日志按问题检索。

用户作出长期决定时，同轮更新 `Docs/用户长期约定与设计意向.md` 对应条目，区分决定、想法和已被替代的规则。双方交接依靠这份文件；Claude 私有记忆只作补充。要找旧决定，先查对应条目，再按需查本项目的原话及验收记录。

项目 MCP 的 `get_project_contributor_status` 查看协作者状态，`recall_project_history` 按关键词查 codex、claude、opencode 或 webui 记录。前两者可按 role 过滤，传 before 为上页最早的 time 继续查旧决定。MCP 未启用时用本机 Python 3.13 的 `Tools/Workflow/relay/progress.py` 和 `Tools/Workflow/opencode/recall.py codex "关键词"`。Claude 仅使用个人账号。历史文稿保留，学校账号已退出。使用原生 Code 工具改代码和运行项目测试。GitHub 私库、Drive 串流与恢复入口见 `Tools/Workflow/opencode/开发端.md`。OpenCode 专用于外接 API。

请先读本目录 [AGENTS.md](AGENTS.md)，再读[共享开发日志](../Starship-Interior/docs/并行开发.md)的当前状态。此目录是 Unreal 主工程。UI 任务开工和交付前必须读[玩家界面文案必读](Docs/文案评审/玩家界面文案必读.md)。持续维护共享日志，保留用户未提交工作、Unity 备用版和存档。未获明确指令不得重跑整船导入覆盖已编辑资源。
