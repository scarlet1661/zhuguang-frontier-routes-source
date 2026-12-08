"""Record the accepted author proposal and the verified native binding contract."""
import json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Supply505'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section

def main():
    art=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-17-supply-agreement-v1/staging-p0'
    assert sha(art/'SHA256SUMS.txt')=='eb746b901950d9c5fd8a2d25d172e5d3b95317ecedfc108aa7843cd4792f5444'
    native=Path(read(E/'native-current.json')['folder'])
    extra=E/'native/20261113-223217-892920'
    assert all(read(native/(x+'-result.json'))['passed'] for x in ('start','continue','finish'))
    assert read(extra/'presentation-result.json')['passed'] and read(extra/'host-restored.json')['passed']
    old=L/'Automation/Evidence/Interstellar490/native/20261112-154534-313157/core.json'
    failure=lambda r:{k:[c['name'] for c in v['checks'] if not c.get('passed',c.get('pass',False))] for k,v in r.items()}
    assert failure(read(old))==failure(read(extra/'core-regression.json'))
    write(E/'core-baseline-comparison.json',dict(noNewFailures=True,allLegacyChecksPassed=False,
        prior=dict(path=str(old),sha256=sha(old)),current=dict(path=str(extra/'core-regression.json'),sha256=sha(extra/'core-regression.json')),
        knownFailures=failure(read(old)),note='Twelve pre-existing failures remain visible. No assertion was weakened; new supply flow passed separately. Ordinary-client navigation remains required.'))
    frames=extra/'snapshots-for-claude.json'
    references=[native/(x+'-result.json') for x in ('start','continue','finish')]+[native/'existing-contract-regression.json',extra/'presentation-result.json',frames]
    review=dict(task='MAIN505',package=str(art),sha256sums=sha(art/'SHA256SUMS.txt'),contents=24,totalFiles=25,
        verdict='Layout/state proposal accepted. Runtime binding corrections in P1; not installed or GPU verified.',
        reviewedImages=[dict(path=str(p),sha256=sha(p)) for p in sorted((art/'frames').rglob('*.png'))],
        authorChecksReused=dict(path=str(art/'supply-check.json'),sha256=sha(art/'supply-check.json'),claimed='45/45',rerun=False),
        findings=[dict(id='E505-01',file='sa_view.js / completed rows',metric='Reward ownership',expected='Final net already contains 450 CR. Show 本批实收 and 其中履约奖励; do not add it a second time.'),
            dict(id='E505-02',file='sa_view.js / arrived, transit, refused delivery primary actions',metric='Single delivery command owner',expected='Actual delivery/retry stays at F1 helm:deliver. F2 has 查看交付 F1 navigation only when delivery is available; no second act:deliver button.')],
        evidence={str(p):sha(p) for p in references},gameplayStatus='Native transactions passed. Ordinary Shipping, GPU, desktop release pending.',
        authorFrozenFlagsUnchanged=True)
    write(L/'Docs/ArtContracts/ART-UI-17-supply-agreement-main505-review.json',review)
    fields={
        'agreementId':'offer.supply.id; belt_equipment_v1',
        'batch':'offer.supply.batch', 'total':'offer.supply.total', 'completed':'offer.supply.completed',
        'rewardPaid':'offer.supply.rewardPaid','rewardAmount':'offer.supply.completionReward',
        'name':'offer.name','units':'offer.units','net':'offer.invoice.net','rewardIncluded':'offer.invoice.completion_bonus (absent before final batch)',
        'origin':'WFCatalog::FindContract(offer.id)->FixedOrigin; native snapshot origin/originName',
        'destination':'offer.destination / native snapshot destinationName',
        'accepted':'offer.active','settled':'offer.settled','canAccept':'offer.acceptable plus existing remote-service/cargo guards',
        'reason':'offer.acceptReason; accept persistence failure remains FailedAcceptOrder==OrderPreview',
        'canLoad':'Session.Allowed(load) plus existing service/cargo guards','canDeliver':'CanDeliverFromHelm(); only F1 helm:deliver owns transaction',
        'ledgerReward':'WFBusiness::Summary(state).latest.completion_bonus','ledgerIncome':'Summary().latest.net'}
    write(L/'Docs/ArtContracts/ART-UI-17-supply-agreement-main505.json',dict(task='MAIN505',owner='Claude',promptDeliveredInChat=True,
        authorBase=dict(path=str(art),sha256sums=sha(art/'SHA256SUMS.txt')),sourceHashes=sources(),
        inputs=dict(nativeSnapshots=dict(path=str(frames),sha256=sha(frames)),initialOffers=dict(path=str(native/'initial-offers.json'),sha256=sha(native/'initial-offers.json'))),
        main=dict(output='ART-UI-17-supply-agreement-v1/staging-p1',source='source-p1',scope='Stateless native snapshot adapter and current F2 layout; no rules, money computation, saved counters or new command.',fields=fields),
        decisions=dict(route=['outer_hub','belt_mine'],units=8,batches=3,baseGross=1300,service=70,riskPremium=455,
            previewNet=[1685,1685,2135],completionReward=450,rewardIncludedInThirdNet=True,
            progress='Only sequential committed belt_supply_1/2/3 contract rows. Ordinary belt_supply never advances agreement.',
            G1='No independent saved agreement object/counter. Immutable signed supply metadata and committed ledger derive progress.',
            G2='Use OrderOffer snapshot fields; names from catalog, never layoutPreset.',
            G3='Reward shares final contract row and same Persist operation.',G4='SupplyCompleted from committed rows; no browser accumulation.',
            G5='Each successful batch counts once toward existing three-delivery unlock. Ordinary interleaved delivery also counts normally.',
            G6='Delivery and retry only at existing F1 helm:deliver. F2 navigation caption 查看交付 F1, no duplicate payment control.',
            G7='Existing unique order IDs belt_supply_1/2/3 and FailedAcceptOrder/OrderPreview key; no new retry protocol.',
            G8='All rows retained in existing history. Latest receipt shows final reward; no new ledger page.',
            G9='Use 供货批次. Keep 接取委托/重试接单, 一键装货, 查看新订单. Do not promise next-batch acceptance at wrong port.'),
        copy=dict(name='矿带长期供货',batch='第 N / 3 批',done='三批已完成',pendingReward='完成三批奖励',finalNet='本批实收',finalReward='其中履约奖励',
            accept='接取委托',retryAccept='重试接单',deliveryLink='查看交付 F1',delivery='交付并卸货',retryDelivery='重试交付'),
        refresh='Read on session Changed and page/action changes; no timer or polling loop.',
        backup='Same package: final receipt/history/committed-progress ownership, one payment, no new page.',
        limits=dict(attempts=2,imagesPerResolution=3,resolutions=[720,1080],newModels=0,newTextures=0,longClips=0),
        stop='Missing snapshot remains documented gap. No invented values or fake GPU evidence; freeze once delivered.',
        protected=['frozen author packages','Unreal engineering files','Unity','saves']))
    block='''## MAIN505 · 三批长期供货原生通过，UI17接口已给（Codex，2026-11-13）

MAIN504桌面/编辑器保持可用。本轮候选：北辰→砾环三批各8U，前两批净上限1685，第三批2135（含450履约奖励）；批间可接矿料回程，普通矿带补给不追认。三进程独立SaveStore已验证接单/第二批/末批拒写、重试一次、重进、只读与禁止跳批/重复奖励，现有合同冻结与旧档18项通过。航行端点是事务夹具，不称实际航行通过。补读七份原生UI快照并确认每批计入完成趟数；六组旧核心回归仍有12个既有失败，逐项与Interstellar490相同，原始失败保留，不放宽。Shipping/实拍/发布待完成。

UI17 P0身份24条/25文件一致，六张720/1080玩家图已审，布局可用。E505-01末批净收入已含奖励，改为“其中履约奖励”；E505-02交付/重试只留F1航行台，F2仅“查看交付 F1”入口。作者45项已有检查不重复跑，冻结包不改。

给Claude（完整提示词已先发聊天）：按ART-UI-17-supply-agreement-main505.json在source-p1/staging-p1做无状态原生快照绑定；inputs有七份快照与初始报价路径/SHA，G1–G9已逐项定。主项覆盖条款/拒写/结算/完成，备用同包账本归属；最多两试、每档三图，不新资源或长片。缺字段列缺口，不造规则。个人档完全不访问、Unity/作者冻结包不变。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        replace_section(p,'## MAIN505 · 三批长期供货工程接入','## MAIN504 · 设备材质已发布',block)
    print('MAIN505 UI17 review, complete native binding contract and shared handoff written.')

if __name__=='__main__':main()
