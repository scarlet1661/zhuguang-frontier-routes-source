"""Bounded single-vessel NPC haul: author contract and implementation baseline."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(L/'Tools'))
from Session370.capture import write, sources
from Workflow.shared_markdown import insert_before

E = L/'Automation/Evidence/Haul507'
if (E/'baseline.json').exists():
    raise SystemExit('MAIN507 already prepared; do not replace the baseline.')
write(E/'baseline.json', dict(sourceHashes=sources(), installedVersion=505,
    personalSaveAccessed=False, scope='One idle owned ship, one fixed round trip, no offline progression.'))
write(L/'Docs/ArtContracts/ART-UI-18-npc-haul-main507.json', dict(
    task='MAIN507', status='Engineering interface being implemented; no native snapshots yet',
    main='After UI17 P2 closes, reuse F2 yard/fleet for one bounded NPC haul interaction.',
    package='ART-UI-18-npc-haul-v1/staging-p0',
    rules=dict(route='haven_relay_roundtrip_v1', origin='haven', via='relay', returnPort='haven',
        cargoUnits=8, cargoOwnership='Entrusted cargo; never taken from player hold or duplicated into it.',
        dispatchFeeCR=150, settlementCR=650, netCR=500, arrivalsRequired=2,
        clock='Existing market arrival cycle; idle/load/offline time never advances it.',
        limit='One job; same-port idle healthy owned vessel, never active ship.',
        returnAndClaim='After two player arrivals, claim at haven; release reservation in same committed settlement.',
        cancellation='Cancel quote before dispatch. Once dispatched finish this single trip; no auto renewal.',
        scope='Contract logistics abstraction, no physical NPC flight, combat, new captain model or offline simulation.'),
    input=dict(source='FWayfarerShipyardPanel::Read', fields={
        'haul':'WFNpcHaul::Status(State): active, phase, target, id, remaining, origin, via, fee, payout, net, latest',
        'quote':'Session.HaulQuote(action,target): event, revision, afterCredits',
        'guard':'Read.reason, Read.feedback and Read.canConfirm; do not infer from messages',
        'fleet':'Existing fleet.ships and fleet.active; label reserved ship from haul.target',
        'commands':'fleet:haul / fleet:haul-collect -> shipyard:confirm; shipyard:cancel cancels only quote'}),
    states=['select','quote','dispatch-failed','outbound','returning','ready','collect-failed','settled'],
    backup='Same package: occupied/other-port/damaged/insufficient-credit/read-only causes and double-click/reopen ownership.',
    evidence='All missing native fields hidden and listed; synthetic values explicitly outside player card.',
    limits=dict(attempts=2,framesPerResolution=3,resolutions=[720,1080],newModels=0,newTextures=0,longClips=0),
    protected=['All frozen packages','Engine source and evidence','Unity','Personal saves']))
block='''## MAIN507 · 闲置第二艘船单次代运（Codex，2026-11-13）

用户已选“用闲置第二艘船做有限NPC代运”。工程开始最小完整流程：启明→远望→启明、委托方货物8U，派遣费150 CR、返港实收650 CR、净收入500 CR；以现有两次玩家到站周期推进，无离线收益/自动续单。只用同港完好闲置船，同期最多一单；派出与结算原子写盘，拒写不扣款、不占船、不重复付款。代运期间不能切换该船；船员仍是现装轮机员，不改成代运驾驶员。候选未发布，桌面/编辑器保留MAIN505。

给Claude（完整提示词已先发聊天）：先完成MAIN506 UI17 P2收口，再按ART-UI-18-npc-haul-main507.json复用F2船坞/船队做选择、派遣报价、拒写重试、运输/返航、待结算、结算拒写与完成全阶段。只读工程快照，不自行推进或计算；缺帧明示，不伪造实拍。备用核五种受阻原因和重复输入/重进归属。最多两试、两档各三图，无新模型/贴图/长片，冻结后停止。工程接口与独立档快照随后补在同一契约，不要求作者等待时反复出包。

旧核心回归只读调查：矿港断言仍固定旧schema9/11与旧收入1330，现装风险补贴后实测1540；航行失败尚未定根因，保留原始失败，不改断言凑通过。本轮不把这一调查扩成全套旧测试重写。

'''
for p in (L/'Docs/ArtRequests.md', L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p, '## MAIN506 · UI17 P1绑定验收', block, identity='## MAIN507 · 闲置第二艘船单次代运')
print('MAIN507 baseline and author contract written; no personal data accessed.')
