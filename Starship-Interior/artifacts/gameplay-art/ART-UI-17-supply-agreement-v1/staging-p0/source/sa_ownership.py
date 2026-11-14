# ART-UI-17 supply agreement source-p0 (Claude, MAIN504 backup): read-only placement and interface-gap map for batch settlement, committed
# completion and the final reward on the EXISTING 委托 page and 账本. Every anchor is a literal searched in the installed source (line numbers computed,
# the build stops if a literal moved). No new page, no save field, no rule stand-in. Usage: python sa_ownership.py <游戏 root> <work dir>
import sys, os, json, hashlib
ROOT, W = sys.argv[1:3]; RT = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def at(f, s):
    t = open(os.path.join(RT, f), encoding='utf-8').read(); assert t.count(s) >= 1, ('anchor moved: read it again', f, s); return '%s:%d' % (f, t[:t.index(s)].count('\n') + 1)
A = {
 'ordersDetail': at('WayfarerWorkbench298.inl', 'void Orders299('),
 'netLabel': at('WayfarerWorkbench298.inl', 'B(Q,"settled")?TEXT("已结算净收入"):TEXT("净收入上限")'),
 'acceptRetry': at('WayfarerWorkbench298.inl', 'TEXT("接单未保存，委托未生效。")'),
 'acceptKey': at('WayfarerWorkbench298.inl', 'FailedAcceptOrder==OrderPreview'),
 'helmDeliver': at('WayfarerWorkbench298.inl', 'TEXT("重试交付"):TEXT("交付并卸货")'),
 'deliverAlert': at('WayfarerClientHUD.cpp', 'TEXT("交付保存失败，货物和余额未变。")'),
 'ledgerFreight': at('WayfarerWorkbench298.inl', 'Row298(Mid,TEXT("委托净收"),CR298(I(Window,"freightNet"))'),
 'ledgerReceipt': at('WayfarerWorkbench298.inl', 'S(Bill,"id")==S(M(Summary,"latest"),"id")'),
 'ledgerNetChange': at('WayfarerWorkbench298.inl', 'TEXT("期间净变动")'),
 'settleWrite': at('WayfarerEconomy.cpp', '{"kind","contract"},{"id",Id}'),
 'sessionSettle': at('WayfarerSession.cpp', 'TEXT("交付完成 · +")'),
 'freightKind': at('WayfarerBusiness.cpp', 'if(Kind==TEXT("contract"))Freight+=Delta;'),
 'completedCount': at('WayfarerContractProgression.cpp', 'if(S(Row,"kind")==TEXT("contract")&&!S(Row,"id").IsEmpty())Deliveries.Add(S(Row,"id"));'),
 'bulkGate': at('WayfarerContractProgression.cpp', 'TEXT("完成 3 趟交付后开放（%d / 3）")'),
 'catalogBatches': at('WayfarerCatalog.cpp', 'List Batches;for(const auto& Batch:C.Batches)'),
 'marketLot': at('WayfarerTradeRoutes.cpp', 'TEXT("本批成本 %d CR\\n应收 / 利润（CR）")'),
}
OUT = {'schema': 'ui17-supply-ownership/1', 'readOnly': True, 'sources': {f: sha(os.path.join(RT, f)) for f in sorted({v.split(':')[0] for v in A.values()})}, 'anchors': A,
 'placement': {
  'batchSettlement': {'委托页': 'detail row 净收入上限 -> 已结算净收入 of the current batch, the same label switch as installed (%s); the settling action stays one button with in-place retry' % A['netLabel'],
                      '账本': 'each settled batch is one kind "contract" ledger row (%s), so it already sums into 委托净收 (%s, %s) and gets a 结算单 when it is the latest receipt (%s)' % (A['settleWrite'], A['ledgerFreight'], A['freightKind'], A['ledgerReceipt']),
                      'message': 'the installed session message 交付完成 · +N CR (%s) stays; the card adds no toast' % A['sessionSettle']},
  'committedCompletion': {'委托页': 'detail row 批次 第 k / 3 批 while a batch is open; status 三批已完成 at the end (this sample)', '账本': 'no place: the ledger page shows money windows, not agreement progress - keep progress on the 委托 page only (one place per fact)'},
  'finalReward': {'委托页': 'row 履约奖励 · 三批完成后 (an amount still to come, never a receipt) until the third batch settles; 已结算履约奖励 only in the completed state',
                  '账本': 'must be written together with the third batch settlement and shown once: either as a line of that batch\'s 结算单 or as its own receipt; a new ledger kind would land only in 期间净变动 (%s), not in 委托净收 (%s)' % (A['ledgerNetChange'], A['freightKind'])}},
 'gaps': [
  {'id': 'G1', 'what': 'no agreement entity or saved progress', 'fact': 'the session holds one contract (order_key / stage); catalog contracts are single trips and their "batches" are cargo item names of ONE trip (%s), not deliveries' % A['catalogBatches']},
  {'id': 'G2', 'what': 'per-batch fields', 'fact': 'name, units, origin / destination and invoice net exist for a normal order (Orders299 %s); an agreement batch needs the same per batch, plus k and 3' % A['ordersDetail']},
  {'id': 'G3', 'what': 'reward field and its write', 'fact': 'no reward amount or ledger kind exists; it must be settled in the same write as batch 3 so a refused write leaves both unpaid'},
  {'id': 'G4', 'what': 'completed-batch count', 'fact': 'a per-agreement count is needed; the only existing count is all contract deliveries (%s)' % A['completedCount']},
  {'id': 'G5', 'what': 'side effect on the industrial bulk gate', 'fact': 'each batch settled as kind "contract" would also count toward 完成 3 趟交付后开放 (%s); engineering decides whether batches count' % A['bulkGate']},
  {'id': 'G6', 'what': 'where the delivery button lives', 'fact': 'installed delivery is the helm plate button 交付并卸货 / 重试交付 (%s) with the HUD alert %s; the sample shows 卸货并结算 / 重试交付 in the F2 detail - keep ONE place, engineering chooses' % (A['helmDeliver'], A['deliverAlert'])},
  {'id': 'G7', 'what': 'accept retry key', 'fact': 'the refused-accept line and 重试接单 are keyed by FailedAcceptOrder == OrderPreview (%s); an agreement batch needs its own key so a retry targets the same batch' % A['acceptKey']},
  {'id': 'G8', 'what': 'receipts', 'fact': 'the ledger shows only the latest receipt (%s); batch 1 / 2 receipts drop out of view after the next settlement unless history keeps them' % A['ledgerReceipt']},
  {'id': 'G9', 'what': 'wording', 'fact': 'the market already uses 本批 for a trade lot (%s); the card keeps 本批 only on the button 接本批 and uses the installed income labels; new words are listed in vocabulary.json newCopy for Codex to settle' % A['marketLot']}],
 'notDone': 'no save field, no rule stand-in, no money values, no new page'}
json.dump(OUT, open(os.path.join(W, 'ownership.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('SA_OWNERSHIP', len(A), 'anchors', len(OUT['gaps']), 'gaps')
