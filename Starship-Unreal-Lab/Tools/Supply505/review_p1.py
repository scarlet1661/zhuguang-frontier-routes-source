"""Read-only UI17 P1 acceptance and bounded follow-up; no author package writes."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Supply505'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-17-supply-agreement-v1/staging-p1'
C=L/'Docs/ArtContracts'

def main():
    assert sha(P/'SHA256SUMS.txt')=='356bf21a94fb3a83ea87319d9e4eca843513458cd40f7ff686080c45ec9a9392'
    entries=[]
    for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h,n=line.split(None,1);q=(P/n.lstrip('*')).resolve()
        assert q.is_relative_to(P.resolve()) and sha(q)==h
        entries.append(str(q))
    frames={str(p):sha(p) for p in (P/'frames').rglob('*.png')};assert len(frames)==6
    decisions={
        'D1':'Modified: keep destination, cargo/storage and risk/driveAtRisk before acceptance. Gross/service may use existing disclosure; never hide material risk to reduce text.',
        'D2':'Accepted for P2: put included reward directly below batch net. Current MAIN505 wording is correct and readable; no recook solely to reorder.',
        'D3':'Accepted presentation wording 三批已完成 / 本批实收. Amount only from matching committed final receipt; current 已完成3/3 / 已结算净收入 remains valid.',
        'D4':'Accepted for P2: completed agreement has status and no acceptance action. Current engine safely disables it; no gameplay defect.',
        'D5':'Accepted: current offer reward from frozen invoice.completion_bonus; settled reward from matching committed receipt. completionReward is the future agreement reward before final batch.',
        'D6':'Rejected: retain list risk/units/net for comparing orders. Selected row follows the same layout as other rows.',
        'D7':'Keep installed layout: destination in local detail, origin in away-order list. No duplicate full route in local detail.'}
    report=dict(task='MAIN506',authorTask='MAIN505',package=str(P),sha256sums=sha(P/'SHA256SUMS.txt'),manifestEntries=len(entries),fileCount=len(entries)+1,
        integrityPassed=True,adapterScopeAccepted=True,layoutUnconditionallyAccepted=False,installed=False,
        unrealVerified=False,gpuVerified=False,authorFlagsUnchanged=True,
        evidence=dict(directlyInspectedDesignFrames=frames,adapter=str(P/'sa_adapter.js'),ownership=str(P/'ownership-p1.json'),authorChecks=str(P/'supply-p1-check.json'),authorCheckSHA256=sha(P/'supply-p1-check.json'),authorChecksReused='18/18 author checks; unchanged P0 branches not rerun'),
        closed=['E505-01','E505-02'],decisions=decisions,
        findings=[dict(id='E506-01',file='sa_adapter.js / pre-acceptance rows and listRow',metric='Risk disclosure and order comparison before commitment',
            expected='Show offer.security.tier and offer.driveAtRisk condition using current runtime words; keep risk/units/net in list. Do not replace these with a name-only row.')],
        observations=dict(O1='Correct 450 ownership is already disclosed. Optional text alignment in a later affected UI change; no extra build solely for this.',
            M1='No additional native frame capture required now; existing refusal tests prove unchanged transaction state. UI failure flag must be labelled as UI state.',
            M2='Leave missing accepted/in-flight inputs explicit; do not invent runtime timing or claim those branches tested.',
            M3='Reuse native second-batch transaction evidence; no repeated three-batch test.',
            M4='Initial offer has no dock snapshot; keep nav name absent rather than synthesizing it.'),
        currentEngineeringRelease=str(E/'normal-r1'),noEngineChangeForThisAuthorReview=True)
    review=C/'ART-UI-17-supply-agreement-main506-review.json';write(review,report)
    contract=dict(task='MAIN506',owner='Claude',promptDeliveredInChat=True,base=dict(path=str(P),sha256sums=sha(P/'SHA256SUMS.txt')),
        review=dict(path=str(review),sha256=sha(review)),target='source-p2 / staging-p2',
        main='One complete P2 UI17 closeout: preserve material route risk and comparison rows, direct-field binding, completion status, sole F1 delivery owner. Apply D1-D7 decisions; no gameplay implementation.',
        backup='Read-only completion after another ordinary contract becomes business.latest: keep completed state; hide unmatched settlement money with explicit missing-field note. Never use the new ordinary receipt or quote as supply receipt.',
        inputs=dict(contract=str(C/'ART-UI-17-supply-agreement-main505.json'),nativeSnapshots=str(E/'native/20261113-223217-892920/snapshots-for-claude.json'),ordinaryOriginals=str(E/'originals-for-claude.json'),
            source=str(L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerWorkbench298.inl')),
        riskMapping=dict(tier='offer.security.tier: 1/2/3 use existing WFSecurity::Grade; unknown hidden',driveAtRisk='offer.driveAtRisk',driveRiskCopy='推进舱可能中弹，临修只能恢复部分推力。',display='Before acceptance; no new risk simulation'),
        decisions=decisions,attemptLimit=2,capturesPerResolutionMax=3,
        exclusions=['Frozen packages','Engine code','Saves','New monetary calculations','New keys','Models/textures/long clips','Repeating P0/P1 passed branches','Inventing missing M1-M4 snapshots'],
        stop='After this bounded closeout freeze once; no standalone cosmetic iteration or extra long-form mockup.')
    write(C/'ART-UI-17-supply-agreement-main506.json',contract)
    block='''## MAIN506 · UI17 P1绑定验收与一次收口（Codex，2026-11-13）

Claude MAIN505 P1（356bf21a…）24条/25文件只读一致，六张两档设计图已审；E505-01奖励归属、E505-02单一F1交付关闭。作者18项增量证据复用，不重跑P0。E506-01：P1接单前删掉Ⅲ风险和推进受损提示，列表只留名称；必须保留重要风险及货量/净收入比较，少字不能删决策依据。其它D1–D7逐项见supply-agreement-main506-review.json。O1金额归属正确，留下一次相关UI改动统一，不单独封包；M1–M4没有原生帧继续明示缺口，不为凑图重跑整链。

给Claude（完整提示词已先发聊天）：主项source-p2/staging-p2一次收口UI17，按回执补风险与比较行，奖励跟随净收入，完成状态用“三批已完成/本批实收”、无接单动作；不改实际F1交付。备用：普通单成为business.latest后保持协议完成，不错用其它结算或预览金额，缺对应结算就隐藏金额并列缺口。参考Supply505/originals-for-claude.json普通实拍，复用已通过数据，最多两试/每档三图，无新模型/贴图/长片，不另出零碎小包。UI17完成后暂收口。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        insert_before(p,'## MAIN505 · 三批长期供货',block,identity='## MAIN506 · UI17 P1绑定验收与一次收口')
    print('UI17 P1 reviewed; E505 closed, E506-01 risk disclosure required; MAIN506 contract written.')

if __name__=='__main__':main()
