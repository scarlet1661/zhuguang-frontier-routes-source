"""Close UI17 and record UI18's bounded corrections without modifying either package."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Haul507';C=L/'Docs/ArtContracts'
sys.path.insert(0,str(L/'Tools'));sys.path.insert(0,str(L/'Tools/Workflow'))
from Session370.capture import read,write,sha
from Workflow import handoff
from Workflow.shared_markdown import insert_before,replace_section
A=L.parent/'Starship-Interior/artifacts/gameplay-art'

def main():
    probes=read(E/'author-probes.json');assert all(probes['ui17'].values()) and all(probes['ui18'].values())
    assert read(E/'review.json')['installed']
    p17=A/'ART-UI-17-supply-agreement-v1/staging-p2';p18=A/'ART-UI-18-npc-haul-v1/staging-p0'
    sha17='a263a89300dc3d268f0eda3126ad64e69292da1348677026ade05bae625a01f5'
    sha18='1e8f03ef00b71239350830cf4070d0ab1e498aa51d247420ebdf533a42296304'
    reports=[]
    base=dict(task='MAIN508',installed=False,unrealVerified=False,gpuVerified=False,authorFlagsUnchanged=True,
        independentAdapterEvidence=dict(path=str(E/'author-probes.json'),sha256=sha(E/'author-probes.json')),
        engineRelease=str(E/'review.json'),noEngineChangeForThisReview=True)
    r17=dict(base,package=str(p17),packageSha256sums=sha17,
        status='CPU design/adapter closeout accepted; E506-01 closed. Author package is not installed or GPU verified.',
        closed=['E506-01','D1','D2','D3','D4','D5','D6','D7'],blockingAuthorRepairs=[],
        allowedNext='UI17 stop/freeze. Do not make P3 or extra missing-state pictures; proceed only to the already-scoped UI18 corrections, then wait for user.',
        conclusions=['Risk/storage/destination and comparison rows restored before commitment.',
            'Matched final receipt owns 2135 including450; later BR-005 never substitutes its amount.',
            'Historical receipt lookup is not required now: completed status with unmatched money hidden is acceptable.',
            'M1-M4 remain explicit missing source snapshots, not claimed as tested Shipping states.'],
        inspectedFrames={str(p):sha(p) for p in (p17/'frames').rglob('*.png')},
        reusedAuthorCheck=dict(path=str(p17/'supply-p2-check.json'),sha256=sha(p17/'supply-p2-check.json'),result='12/12 author delta checks, P1 unchanged checks not rerun'))
    assert len(r17['inspectedFrames'])==6
    f17=C/'ART-UI-17-supply-agreement-main508-review.json';write(f17,r17)
    decisions={
        'H1':'Do not hide the browsing forecast: keep 预计净收入 for deciding whether to reserve the ship. It is a different page state from confirmation, not duplicate explanation.',
        'H2':'Accept 船况 as a display proposal from this selected vessel condition only. Propulsion health does not prove that issued spares or active work are clear; do not use it as an executable guard. No new damage rules.',
        'H3':'Keep 返港报酬650 beside fee150 and forecast net500 on confirmation, so total incoming cash is not confused with profit. AfterCredits stays authoritative.',
        'H4':'Accept hiding money during outbound/returning in the author P1. Runtime amount remains correct; no extra binary rebuild for this cosmetic change.',
        'H5':'Keep 上趟代运实收 only after committed latest.delta. Collection quote/refusal must use 本次应收; runtime r1 already corrected.',
        'H6':'Keep the general fleet page primary action 换船; 查看代运报价 remains secondary. Do not silently repurpose the existing fleet page.',
        'H7':'Accept one common blocked-cause line. Current engine duplicate display under global blocking is a non-blocking UI follow-up, not a payment or guard defect; batch with the next affected fleet UI change.',
        'H8':'Keep 重试 in the same position; the action-specific failed sentence supplies its context. No extra wording-only revision.'}
    findings=[dict(id='E508-01',file='hp_adapter.js: quote.action == haul_collect; README native frames table',
        metric='Pre-commit money ownership',observed='本次实收650 shown while settlement was refused',expected='本次应收650 until actual committed settlement; 上趟代运实收 only from latest.delta'),
        dict(id='E508-02',file='hp_adapter.js: idle/ready action enabled flags',metric='Missing action-specific eligibility',
        observed='With panel.reason empty and no action quote, dispatch/collect/switch become enabled; a zero-credit synthetic input also enables dispatch.',
        expected='Each unquoted action needs an explicit matching offer.ok===true and no common guard. Absent offer disables action and records a tooling gap; do not infer affordability or eligibility. Quoted confirmation continues to use panel.canConfirm.')]
    r18=dict(base,package=str(p18),packageSha256sums=sha18,
        status='CPU draft reviewed; conditional acceptance with E508-01/02 required before adapter integration. Runtime MAIN507 is independently accepted and keeps actual Session quote guards.',
        decisions=decisions,blockingAuthorRepairs=findings,
        allowedNext='One new source-p1/staging-p1 correcting E508-01/02 and applying H1-H8. Main task: complete existing eight-state binding. Backup: cause ownership/read-only gaps and same-action retry/reopen. Freeze once and stop; no new stage without user direction.',
        inspectedFrames={str(p):sha(p) for p in (p18/'frames').rglob('*.png')},
        reusedAuthorCheck=dict(path=str(p18/'haul-check.json'),sha256=sha(p18/'haul-check.json'),result='16/16 author checks reused; they did not cover the two independent counterexamples'),
        nativeBalanceCR=912,ordinaryBalanceCR=873,balanceDifference='Ordinary independent route first bought 1U water for39 CR; never mix native and ordinary snapshots.')
    assert len(r18['inspectedFrames'])==6
    f18=C/'ART-UI-18-npc-haul-main508-review.json';write(f18,r18)
    # The common receiver performs the one full package integrity scan and records the review.
    for pkg,digest,receipt in ((p17,sha17,f17),(p18,sha18,f18)):
        reg=handoff.record(pkg.resolve(),digest,receipt=receipt.resolve());reports.append(dict(registry=str(reg),receipt=str(receipt),files=read(reg)['total']))
    contract=dict(task='MAIN508',owner='Claude',promptDeliveredInChat=True,base=dict(path=str(p18),sha256sums=sha18),
        review=dict(path=str(f18),sha256=sha(f18)),target='source-p1 / staging-p1',
        main='One complete UI18 closeout of the existing eight states, authoritative money and fail-closed missing action guards; no new gameplay.',
        backup='Same package only: damaged vessel/issued spares/other-port/insufficient credit/common read-only or cargo reason ownership; repeat inputs and reopen retain committed state. Missing native sources stay missing.',
        decisions=decisions,repairs=findings,
        inputs=dict(native=str(E/'snapshots-for-claude.json'),ordinary=str(E/'originals-for-claude.json'),source=str(L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerShipyard463.inl')),
        plannedActionOfferInterface=dict(path='panel.fleetOffers[shipId].dispatch / collect / switch',fields=['ok','message'],
            producer='Future Read snapshot extension from Session.HaulQuote(haul_dispatch/haul_collect,target) and Session.VesselQuote(target).',
            installed=False,nativeSnapshotsAvailable=False,
            missing='Disable that unquoted action and record gap outside player card. Explicit test-only offer probes may test passthrough, but are not native data or player screenshots.',
            commonGuard='panel.reason; quoted action uses existing panel.canConfirm'),
        attempts=2,framesPerResolutionMax=3,newModels=0,newTextures=0,longClips=0,
        stop='Complete this bounded correction once, then stop. User asked to finish current work and will decide the next stage.',
        protected=['Frozen packages','Engine code/evidence','Personal saves','Unity'])
    write(C/'ART-UI-18-npc-haul-main508.json',contract)
    write(E/'author-review-main508.json',dict(task='MAIN508',completed=True,packages=reports,noPackageWrites=True,framesInspected=12,noAdditionalBrowserRun=True,probeEvidence=str(E/'author-probes.json')))
    block='''## MAIN508 · UI17收口，UI18两项绑定小修；本轮结束后待命（Codex，2026-11-13）

只读验收作者MAIN506 UI17 P2（a263a893）与MAIN507 UI18 P0（1e8f03ef），逐文件SHA由handoff登记，六张/包设计图已直接审阅；作者12/12与16/16复用，未重跑旧页面。独立适配器探针见Haul507/author-probes.json。UI17风险、比较行、对应结算单和奖励归属通过，E506-01关闭；M1–M4继续明示缺帧，不再出P3。普通BR-005成为最近单后，只保留三批完成、隐藏不匹配金额可接受，不增加历史查询接口。

UI18 E508-01：hp_adapter.js结算确认/拒写不得称实收，改“本次应收”；工程MAIN507-r1已修并发布。E508-02：缺HaulQuote/VesselQuote时不能仅凭公共reason为空点亮按钮，必须对应动作明确ok才可用，缺字段禁用并列缺口。H1–H8逐项见npc-haul-main508-review；保留浏览净收益、确认返港总报酬、船队换船主动作及原位重试；运输中可隐藏金额，公共受阻原因只写一次。工程当前直接调用真实报价守卫，不存在作者适配器的空字段放行；重复原因仅列下次相关UI变更，不因此再封包。两个作者包均未安装、不称GPU通过，三个标记不改。

给Claude（完整提示词已发聊天）：只做source-p1/staging-p1一次八状态绑定收口，按main508契约修E508-01/02并执行H1–H8；备用同包核原因归属和重复输入/重进。原生912 CR与普通买水后873 CR不可混；panel.fleetOffers为未安装接口，缺时禁用，不能造原生输出。最多两试/每档三图，无新模型贴图长片、不重复已通过检查、不改冻结包。完成即停止待命。

用户已清除长期目标并改为本轮收尾。工程桌面/编辑器MAIN507已发布，六张同版实拍见Haul507/originals-for-claude.json，回执review.json。当前不开始新玩法或美术阶段；后续等用户明确下一步。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        insert_before(p,'## MAIN507 · 闲置第二艘船单次代运已发布',block,identity='## MAIN508 · UI17收口，UI18两项绑定小修')
    replace_section(L/'Docs/美术资源与优化清单.md','MAIN507：','MAIN498：',
        'MAIN508：UI17 P2已只读收口，E506-01关闭，不出P3；UI18 P0已审，按npc-haul-main508仅做一次八状态绑定小修（应收/实收、缺动作守卫不放行），备用同包原因归属，最多两试/每档三图，不扩玩法。桌面与编辑器MAIN507的代运已验收发布，普通原图和原生面板见Haul507。用户本轮收尾后待命，下一阶段需用户指示。冻结包不改。\n\n')
    print('UI17 closed; UI18 E508-01/02 and H1-H8 recorded. No further stage started.')

if __name__=='__main__':main()
