import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Session370.capture import write,sha
from Workflow.shared_markdown import insert_before,replace_section

sources=['WayfarerSession.cpp','WayfarerWorkbench298.inl','WayfarerEconomy.cpp','WayfarerCatalog.cpp','WayfarerContractProgression.cpp']
write(L/'Docs/ArtContracts/ART-UI-17-supply-agreement-main504.json',dict(task='MAIN504',owner='Claude',promptDeliveredInChat=True,
    main=dict(output='ART-UI-17-supply-agreement-v1/staging-p0',source='ART-UI-17-supply-agreement-v1/source-p0',
        scope='Existing F2 contract page only. Three separately transported and settled batches, final completion reward. Between batches other business allowed. No timer, auto-acceptance, offline income or new keys.',
        states=['browse terms','accept current batch','in transit','delivery saved','delivery failed/retry','all three completed'],
        fields='Planned only; unset ports, quantity, payment, reward and engine fields must be null and hidden. No rule substitute or save writer. Synthetic tools outside player card.',
        visual='Current batch, amount, route, current payment, final reward and primary action; no premature cash receipt or duplicate prose.',
        limits=dict(attempts=2,imagesPerResolution=3,resolutions=[720,1080],models=0,icons=0,longClips=0,gpu=False)),
    backup='Same package, read-only placement and interface-gap map for batch settlement, committed completion and final reward on existing contract/ledger pages. No new page.',
    sources={n:sha(L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'/n) for n in sources},
    stop='Missing runtime fields remain explicit gaps; complete layout/state proposal, do not invent monetary values or gameplay. Freeze once delivered; cleanup only own reproducible discarded renders.',
    protected=['frozen author packages','formal Unreal','Unity','personal saves']))
block='''## MAIN504 · 设备材质增量验收与长期供货方案（Codex，2026-11-13）

MAIN503设备六LOD已交，工程只验UV0/切线边界、私有绑定、普通60cd设备视距与LOD颜色；不重跑MAIN502大厅/贸易航行。实拍通过前不更新桌面/编辑器，作者包只读，既有MAIN502仍可玩。作者事后制定的CPU对比阈值不当作通过门槛。

给Claude（完整提示词已先发聊天）：MAIN504主项复用F2委托页做三批长期供货完整交互方案；分批运输结算、末批奖励、批间可另做生意，无计时/自动接单/离线收入。未定地点/货量/金额/接口null隐藏，卡外合成，最多两试、两档各三图；备用同包结算/进度/奖励的账本归属及缺口。契约supply-agreement-main504；不新模型/图标/长片，MAIN503不重做。工程先补合同接口，不把设计方案写成已开放玩法。

个人档完全不访问，Unity/冻结包保持；后台普通令牌，无窗口/OS输入，GPU仍须空闲门禁。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN503 · 工业港后台设备材质阶段',block,identity='## MAIN504 · 设备材质增量验收与长期供货方案')
replace_section(L/'Docs/总体策划.md','**MAIN492当前状态','**MAIN484历史状态',
'''**MAIN502当前状态（2026-11-13）**：桌面与编辑器已发布MAIN502。寂静中继恢复和持续补给、红隼两类专长、可制造冷链模块/跃迁核心、雪鸮建造与冷链冗余均已接入；MAIN499普通两档三进程验证制造核心、工业港往返、实际步行/交易拒写重试与重进，MAIN502复用玩法证据并通过大厅/导向/货梯实拍。阶段1–4的首条闭环已贯通；证据见Review502/review.json及Review499/normal/journey720.json、journey1080.json。航行验证使用加速模拟，不代替自然节奏手动体验。阶段5开始限定为一份三批长期供货的方案与实现，NPC代运尚未开放，不一次启动完整公司系统。

**MAIN492历史状态（2026-11-12）**：当时核心和跨星系原生验证通过，普通实拍/发布待验、桌面483；此缺口已由MAIN499/502关闭。旧证据保留，不能按此历史段重复发布。

''')
print('MAIN504 contract/shared handoff recorded; planning status updated to actual MAIN502.')
