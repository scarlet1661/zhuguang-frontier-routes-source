# 《逐光》桌面派工

当前只向个人 Claude Desktop Code「逐光 · 主工程开发」发制作和审图单。独立 ClaudeProfile 已退出，不能在桌面离线时改用静默端。Gemini 沿用其独立入口，当前暂停。学校账号不在工作流内。

## Claude 桌面工单

自动派发范围为 Codex 核定的队列。已接单的桌面会话若在系统报 ENOTFOUND 后空闲，收件器只看对应会话末条错误及时间，核实连接恢复后按原单续办一次。未确认收件、权限提示、限额、普通空闲都不重发。依旧保留同一单号和原交付，第二次网络中断由主开发核查。已运行的旧收件进程可由主开发执行 desktop_inbox.py resume-dns 做相同检查，新代码随收件器下次正常启动生效。

由 Codex 核定完整工单，执行 `orders.py enqueue <工单.json>` 或 `dispatch-personal`。桌面模式由 Automation/WorkRelay/desktop/enabled 选择，制作和互审共用 jobs 队列，一次只派一个 ID。每张 Claude 单只放一个完整步骤，交付路径相对 Starship-Interior。检查项支持 manifest、json、sha256，已通过的单沿用回执。交付不齐的旧命令行单先核对旧状态和文件，再用 `desktop_inbox.py resume <工单.json>` 接手，限定相同指纹的 needs-review 单。

新单入队无需登录 CLI。主工程聊天从启动钩子运行 desktop_inbox.py start，已打开的旧会话可从该聊天运行一次同一指令。脚本只使用会话自身提供的本机收件通道，核对账号、项目、固定会话和自动审查模式。桌面关闭时工单保留。等待只看本地文件，不产生模型调用。桌面自身的权限确认和用量限制照常生效。暂停新派发使用 desktop/PAUSE，全局 PAUSE 也有效。

用 `desktop_inbox.py status` 核对当前会话、收件进程和队首。会话启动中没有 status 时等到 idle，收件与交稿命令会检查收件进程。获确认的旧桌面进程确实退出后，在原聊天空闲时只补未完项。desktop-queued 是在排队，desktop-sending 是未确认的写入，desktop-sent 是已写管道，desktop-working 需要桌面作者实际 ack。结束按单调用 finish，清单或字段不符不会结案。遇阻使用 blocked。送达不明时先核对桌面会话，禁止重复派单。实际采用由主开发在客户端验收后决定。

制作进展和实拍审图意见都在「逐光 · 主工程开发」会话展示。审图用 `art_review.py ZG-编号 "问题" 原图 候选图`，入队返回 2，已有可复用回执才返回 0。对照 Automation/WorkRelay/art-reviews 中的原图指纹、实际回复和会话，未取到回复不能算互审通过。静态美术审查不能代替运行时实测。

## 状态与额度

### DeepSeek 技术审阅

从工程根目录运行 `Tools/Invoke-DeepSeekReview.ps1 -Action Consult -OrderId ZG-DS-002` 可复用已完成的首单。新问题使用新编号。把技术决策写成可独立回答的问题，具体资产、坐标、实拍与工程文件留在本地核对。主开发对照工程证据采纳或驳回建议。用 `-Action Status` 或常规 `progress.py` 读取回执，两者查进度时均不调用模型。回执、实际模型和用量位于 `Automation/Evidence/DeepSeek/orders/<工单号>/`。

### 额度与旧回执

Claude 默认 Fable 5.2，限额以服务回执为准。桌面模型与预算不符时停在队列，不擅自改变桌面模型或开启额外付费。旧会话回执仍可核对。Gemini 固定到已有《逐光》会话，不改 AI Credit Overages。
