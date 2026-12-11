# 《逐光》后台派工

Antigravity 的本地 sidecar 负责等待。队列为空时每 20 秒只枚举已批准的工单，不调用模型。Claude 使用独立的个人账号登录目录与专属会话。Gemini 固定到现有的《逐光》项目和会话。单次登录入口是同目录的 `Claude-Max.cmd`。

## 派发

Claude 的单步工单使用 `orders.py dispatch-personal <工单.json>`。它把工单放入原队列，与常驻进程使用同一把锁。Antigravity 关闭时可直接执行，已完成的同一工单复用回执。需要在项目内制作资产或调用 Blender 的步骤设置 `"autoReview": true`，由 Claude Code 的自动审查决定是否放行，运行回执记录实际权限模式和拒绝次数。

由负责整合的 Codex 将已授权工单交给 `orders.py enqueue <工单.json>`。文件名与 id 一致。使用项目已配备的 Python。入口将工单原样放入当前用户的 `%LOCALAPPDATA%/WayfarerRelay/approved`，同名工单不能覆盖。作者交付目录中的文档不会自行成为工单。

每张工单有唯一的 `id`（例如 `ZG-TL26-017`）和有序的 `steps`。每步包含 `provider`（`claude` 或 `gemini`）、明确的 `prompt` 和 `checks`。Claude 的交付路径相对于 `Starship-Interior`，Gemini 的路径相对于 `交付包/Antigravity-逐光美术`。

每项检查填写 `path` 和 `kind`。冻结包使用 `manifest` 逐行验证 SHA256SUMS；已有基线使用 `sha256` 加 `expected`；结构化回执使用 `json` 加 `fields`。默认要求交付文件是本轮新增或修改的。确实要引用原件时可在对应检查单独设置 `requireChange: false`。派给作者的文本需写明交付路径。把需要用户选图的步骤标成 `playerChoice: true`，预览交齐后会停下并请求选择。用户选定后用新工单继续。每一步都记录真实会话回执，通过本地检查才续派。只有有净收益的工作才入队。

## 状态与额度

### DeepSeek 技术审阅

从工程根目录运行 `Tools/Invoke-DeepSeekReview.ps1 -Action Consult -OrderId ZG-DS-002` 可复用已完成的首单。新问题使用新编号。把技术决策写成可独立回答的问题，具体资产、坐标、实拍与工程文件留在本地核对。主开发对照工程证据采纳或驳回建议。用 `-Action Status` 或常规 `progress.py` 读取回执，两者查进度时均不调用模型。回执、实际模型和用量位于 `Automation/Evidence/DeepSeek/orders/<工单号>/`。

### 美术互审

进度快照同时列出当轮要处置的待办。制作单持有队列锁期间，绑定《逐光》的 Antigravity 助手仍通过自己的发送锁处理 Gemini 单；工作区任务单、已入队、服务已接单分别核对。

Claude 的「逐光 · 美术互审」有独立可续用的会话。用 `python art_review.py ZG-审稿编号 "要核对的问题" 改前.png 候选.png` 从项目内提交同机位图片（编号使用 ASCII 字母、数字和短横线，如 `ZG-ART-E2-01`）。入口直接发送图片，以只读方式取回看图意见，在 `Automation/WorkRelay/art-reviews` 保存实际模型、会话、图片指纹、意见和用量。同单同图复用回执，改图另编一单。Claude 原美术制作会话继续使用原入口。Codex 审 Claude 的新候选，核对双方意见所指的具体位置，再决定返修或交玩家选型。

#### 额度恢复后接回互审

Claude 因额度暂时停审时，主开发继续制作和自查，保留玩家指定的参考、同机位实拍和待核问题。已知重置时间就登记一项本地定时提交，保存工单号、重置时刻、图片指纹和可核实的执行入口。等待只用本机时钟。恢复时由Claude 的独立互审会话直接接回这一批，无需玩家再次提醒。期间若已有更新且已冻结的实机版本，将有效改动汇入最终一批，保留改前图片作比较。

恢复前先查看该工单实际回执。已有成功回信就复用；若记录停在 `submitting` 而缺少回执，先核对原审稿会话，再决定是否补发。恢复后核实回执内的会话、实际模型、图片指纹和非空意见，将可定位的问题交回主开发处理。只有收到真实回信才记作 Claude 已审。

工单状态、实际模型、用量回执和核对结果位于 `Automation/WorkRelay`，普通工单在其中的 `orders/<工单号>`。若派发瞬间意外中断，核对原会话再决定是否补发，防止重复消耗。

Claude 默认 Fable 5.2。确认是 Fable 专有限额且有重置时间时，下次使用 Opus 5.5 High；重置后下一项回到 Fable。账号总限额和 Gemini 限额按已知时间就地等待。服务未给出可识别的重置时间时会留下原因并请求核对，不靠模型轮询探额度。Gemini 固定为 4 Neon Medium，账号的 AI Credit Overages 应保持 Never。额外用量由用户管理，派工程序不更改账号计费设置。

在 `Automation/WorkRelay` 创建 `PAUSE` 可暂停新派发；移除后队列继续。这个开关不会中断正在工作的作者。关闭 Antigravity 时 sidecar 随应用退出，重新打开后由应用重新加载。美术通过、桌面发布与作者工作回执分别记录。

## 账号范围

《逐光》中的「Claude」只指个人 Ultra 账号。学校账号已退出工作流，不再检查、派工、催稿或随登录恢复。保留旧稿和回执，剧情取舍仍由玩家决定。
