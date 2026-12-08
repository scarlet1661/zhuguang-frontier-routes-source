# 项目协作入口

当前分工：Codex 负责项目整合与验证；Claude Code 读取限定代码、游戏截图并输出独立审查；DeepSeek 通过官方API读取限定玩法源码，审查运输经济与冷链取舍。审查结果是建议，不会自动修改或发布游戏。

## 使用

第一次使用：双击项目根目录的“登录Claude并审查.vbs”。它隐藏启动后台脚本，调用 Claude 官方的 claude auth login --claudeai；浏览器授权需要本人完成。成功后自动开始本次驾驶界面审查。已有登录时会直接审查。不要关闭登录网页直到完成。浏览器授权如失败或仅显示手动代码，请告知 Codex 登录未完成，不要在聊天里发送授权码或令牌。

之后双击“后台审查驾驶界面.vbs”。不打开控制台，不移动鼠标、不发送系统键盘事件。脚本有进程锁，重复启动不会重复调用。版本发现会优先复用已配置的桌面内置 Code，原路径失效时在官方桌面缓存中寻找更新版本。

结果入口：artifacts/collaboration/latest.json 指向本次目录和状态。成功目录中有 claude-review.md、manifest.json 和 status.json。blocked_auth 表示后台 CLI 未登录，complete 表示收到真实 Claude 报告，并且已记录至少 3 张截图及两份主要界面源码的成功读取。incomplete_evidence 表示收到文字报告但证据不足，不能当作完整视觉审查。不会把准备好的提示词称为审查结果。模型失败时保留最终 response.json 元数据用于诊断，read-evidence.json 记录实际成功读取的文件名，不自动重试收费请求。

命令入口（PowerShell 7；可由 Codex 隐藏运行）：
- scripts/collaboration.ps1 -Action Doctor：只检查程序和官方登录状态，不调用模型。
- -Action Prepare：生成材料副本，不调用模型。
- -Action Review：已登录时审查，未登录就记录阻塞。
- -Action LoginThenReview：本人主动选择后，打开官方登录网页，成功后审查。

## 材料与权限

驾驶界面审查只发送 flight_ui.gd、hud.gd、flight.gd、typography.gd 和 10 张独立测试存档截图。不会整目录扫描或带入正常存档、其他项目、账户文件、密钥、聊天记录。每次副本都有 SHA256 清单。驾驶审查 evidence.json 与经营审查 gameplay-evidence.json 分别校验对应源码和截图；源码或图像变化时脚本会拒绝复用过期证据，先重新截图，再由开发者更新此清单。

CLI 开启 restricted、只提供 Read、禁止 MCP 工具、禁止交互权限请求、关闭本次会话持久化与 hooks。Read 被限定在审查工作目录；没有 Bash/Edit/Write 或浏览器工具。不会更改用户全局 Claude 设置或绕过权限。桌面应用与独立 CLI 的登录状态可能不同；使用官方 CLI 登录，不提取桌面令牌。

单次默认最多 8 轮、300 秒，Claude 客户端估算成本阈值 2 美元。这个阈值不是实际账单的硬上限，订阅登录也可能消耗套餐额度。无自动重试、无定时任务。配置位于 collaboration/local.json（本机文件，已排除 Git），不自动改变 Claude 默认模型。

## DeepSeek 密钥

在项目根目录的 .local-secrets/deepseek.env 中，填到等号后：

DEEPSEEK_API_KEY=你的密钥

不要加引号，不要把密钥贴到聊天里。此目录仅当前 Windows 用户和 SYSTEM 可访问，已排除 Git；游戏打包使用明确资源清单，不包含该目录。不要主动将密钥文件加入其他备份或上传包。已按用户授权启用 deepseekEnabled=true。scripts/deepseek-review.ps1 只在请求进程中读密钥并放入 Authorization 头；不会写入报告、提示词或材料包。手动触发才调用，无定时请求。

## 官方依据

- https://code.claude.com/docs/en/headless
- https://code.claude.com/docs/en/cli-reference
- https://code.claude.com/docs/en/authentication
- https://api-docs.deepseek.com/



## 已完成的首次图文审查

2026-10-17 已通过官方授权并完成实际审查，读取全部 5 张截图和 4 份源码。报告位于 artifacts/collaboration/20261017-180754-b762c4/claude-review.md；同目录 verified-findings.json 保存 Codex 对结论的核对。游戏运行时代码和存档没有改动，意见没有自动应用。准备入口现在把 manifest 中确切的文件名传入提示词，Read 无需猜测图片路径。最新运行结果始终以 latest.json 为准。



## v0.23 图文复审完成

本轮完成两次真实 Claude 复审，最后一次读取10图4源码，报告：artifacts/collaboration/20261017-182107-8413e1/claude-review.md。四项主要UI目标获确认；最后的到站操作提示按其意见修正，由 Codex 在最终客户端验证，不再额外请求模型。具体区分见同目录 verified-findings.json。该次 evidence.json 指向 artifacts/helm-v23/release/ 下的测试截图；当前清单随最新发布验证更新；下一次按需审查会使用这些材料。没有持续模型进程或定时调用。

## DeepSeek 已接入（v0.24）

双击“后台审查运输玩法.vbs”，或调用 scripts/collaboration.ps1 -Action DeepSeekReview。-Action DeepSeekDoctor 仅验证官方模型列表，不执行模型推理。默认 deepseek-flash、非思考模式、最多6000输出token、材料UTF-8上限180000字节、请求超时240秒；固定官方 api.deepseek.com 地址，不跟随重定向。只发送 economy/cold_chain/mission/flight/commerce_ui/flight_ui 六份源码与审查简报，无模型工具执行权限。

独立进程锁防重复请求，错误只记录状态码/安全原因；不存请求头、密钥或内部推理。最终报告、材料哈希与用量在 artifacts/collaboration/deepseek/latest.json 指向的目录。无自动重试；首轮思考模式额度耗尽且无报告，人工改为非思考模式后一次请求成功，两次真实用量均保留。金额受服务商现价影响，token上限不是现金硬限额。[官方接口说明](https://api-docs.deepseek.com/api/create-chat-completion/)与[价格说明](https://api-docs.deepseek.com/quick_start/pricing/)。

Claude 的新增经营界面审查：scripts/collaboration.ps1 -Action Review -Scope gameplay，发送8份相关源码和7张独立客户端截图。Codex负责核实两者意见、实施与实际验证；模型误报会记录而不直接执行。


### v0.24 最终状态

DeepSeek真实玩法报告：artifacts/collaboration/deepseek/20261017-183112-ba0bcd/deepseek-review.md；Codex逐条核实后实现。Claude最终图文复核：artifacts/collaboration/20261017-184403-024619/claude-review.md，5图6源码，三处后续问题已修复，无新增明确问题。实际客户端与交易持久化418项通过。当前两套evidence清单均指向gameplay-v24/release-final对应截图和当前源码。密钥位置与ACL不变，无后台持续推理。


## v0.25 动态市场协作

本轮DeepSeek先审查设计，再审查实际代码，报告分别在 artifacts/collaboration/deepseek/20261017-184919-6897dc/ 和 20261017-185711-e71220/。Codex采纳边际价格、旧账本回放、跨站去重与需求预告；逐条纠正不符合当前实现的建议。

Claude第一轮图文审查在 artifacts/collaboration/20261017-185845-23734e/，发现到站必然轮换却用旧行情预测的问题。Codex加入只读下一轮供需预测，并验证成本756、到站回款1047、利润291、保本72.4%；最终包461项检查通过。最终复审与核对状态以 latest.json 和 artifacts/market-v25/release-verification.json 为准。

当前材料为7张独立客户端图与8份允许的源码，模型须成功阅读至少6份核心源码与7张图。图文副本哈希与源图逐一核对；模型可能混淆图片名称，Codex核实截图事实后才采纳。DeepSeek并未复审后加的预测改动，该项由Claude和实际回归验证覆盖。


最终Claude复核已完成：artifacts/collaboration/20261017-190434-5d9a41/claude-review.md，读取7图7源码，无新增明确问题。最终运行包461项检查通过，报告与代码哈希对应，当前无模型后台任务。


## v0.26 船舶升级与外观复核
新增 Scope upgrades：8份显式源码与8张真实客户端PNG；Scope hull：3份几何源码和3张对照截图，校验manifest/source哈希、全部图片及6份核心源码成功Read。DeepSeek方案/实现与Claude修复复审均完成，报告见 artifacts/upgrades-v26/release-verification.json；共619项最终验证。未采用简单均价ROI建议；修复确认歧义、满级状态、阶段提示和埋入外壳的整流壳。现有其他scope证据旧时会拒绝审查，需重新截图更新，不能拿旧图冒充当前代码。


## v0.27 可见硬件与自动泊位
新增Scope equipment，显式允许6份源码及12张最终发布包PNG，全部Read成功才视为完整证据，并校验来源哈希；不带个人存档或密钥。DeepSeek本轮材料改为economy/cold_chain/mission/upgrade_art/mission_props/flight/berth_art七份源码，限定180KB；现有密钥配置不变。方案和实现报告均完成，Codex逐条核实，修复隔离灯。
Claude初审发现4项视觉问题，均已修复并终审通过：artifacts/collaboration/20261017-195427-f7a828/claude-review.md。真实客户端656项回归见artifacts/upgrade-art-v27/release-verification.json；原有Scope证据过期会拒绝，不能拿历史截图冒充新代码。当前没有本轮模型请求继续运行。

## v0.28 太空港协作
新增Scope spaceport（5源码/8实际截图）和portlabel（2源码/4实际截图），显式允许、必需Read、源图/代码哈希检查。DeepSeek本轮改为station_art/flight/berth_art/starter_ship/ship_finish/spaceport_verify六份源码；密钥配置位置不变，个人存档不发送。模型意见经截图和实际引擎核对再采纳；坐标系误读未照搬。最终状态与审查范围见artifacts/spaceport-v28/release-verification.json；历史证据过期时会拒绝冒充当前代码。
