# ART-UI-17 supply agreement source-p1 (Claude, MAIN505 backup): read-only check of the final receipt, the history rows and the committed progress
# on the recorded native state, plus the card differences against the current engineering F2 source. No new page, no save field.
# Usage: python sa1_ownership.py <游戏 root> <work dir>
import sys, os, json, hashlib
ROOT, W = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
RT = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private'); D = jl(os.path.join(W, 'supply-p1.json'))
RUN = os.path.dirname(D['frames']['final-settled']['source'].replace('/', os.sep)); FS = os.path.join(RUN, 'final-settled.json'); FL = os.path.join(RUN, 'final-ledger.json')
def at(f, s):
    t = open(os.path.join(RT, f), encoding='utf-8').read(); assert s in t, ('anchor moved: read it again', f, s); return '%s:%d' % (f, t[:t.index(s)].count('\n') + 1)
st = jl(FS); led = st['economy']['ledger']; rows = [r for r in led if r['kind'] == 'contract']; sm = jl(FL)
bonus_rows = [r['id'] for r in rows if (r.get('terms', {}).get('supply', {}) or {}).get('completion_bonus', 0) > 0]
supply_rows = [(r['id'], r['order'], r['delta'], r['terms']['supply']['batch']) for r in rows if 'supply' in r.get('terms', {})]
other_rows = [(r['id'], r['order'], r['delta']) for r in rows if 'supply' not in r.get('terms', {})]
assert bonus_rows == ['BR-004'] and st['receipt']['completion_bonus'] == 450 and st['receipt']['net'] == 2135 and sm['latest']['completion_bonus'] == 450
assert sm['completed']['freightNet'] == 2135 and sm['completed']['cashDelta'] == 2135 and not any(r['kind'] not in ('contract', 'market_open', 'frontier_open', 'outer_market_open', 'market_tick') for r in led)
A = {'ledgerReceiptReward': at('WayfarerWorkbench298.inl', 'TEXT("履约奖励　%d CR"),I(Bill,"completion_bonus")'), 'ledgerReceiptLatestOnly': at('WayfarerWorkbench298.inl', 'S(Bill,"id")==S(M(Summary,"latest"),"id")'),
     'helmReceipt': at('WayfarerView.cpp', 'TEXT("\\n其中履约奖励 %d CR")'), 'businessBill': at('WayfarerBusiness.cpp', 'if(C->CompletionBonus>0)Set(Result,"completion_bonus",C->CompletionBonus);'),
     'supplyCompleted': at('WayfarerContractProgression.cpp', 'int32 SupplyCompleted('), 'deliveryGate': at('WayfarerContractProgression.cpp', 'int32 Completed('), 'freightKind': at('WayfarerBusiness.cpp', 'if(Kind==TEXT("contract"))Freight+=Delta;'),
     'f2RewardRow': at('WayfarerWorkbench298.inl', 'I(Supply,"batch")==3?TEXT("其中履约奖励"):TEXT("完成三批奖励")'), 'f2BatchRow': at('WayfarerWorkbench298.inl', 'TEXT("已完成 3 / 3")'), 'f2Delivery': at('WayfarerWorkbench298.inl', 'TEXT("查看交付   F1")')}
OUT = {'schema': 'ui17-supply-ownership/2', 'readOnly': True, 'native': {'final-settled.json': sha(FS), 'final-ledger.json': sha(FL)}, 'sourceHashes': {f: sha(os.path.join(RT, f)) for f in sorted({v.split(':')[0] for v in A.values()})}, 'anchors': A,
 'facts': {'reward450': 'appears once: the BR-004 contract row (delta 2135, terms.supply.completion_bonus 450) and its receipt; batches 1 / 2 carry completion_bonus 0; there is no separate reward or payment row',
           'contractRows': {'agreement': supply_rows, 'otherBusinessBetweenBatches': other_rows},
           'window': {'freightNet': sm['completed']['freightNet'], 'cashDelta': sm['completed']['cashDelta'], 'note': '2135, not 2585: the reward is inside the batch-3 net, never added on top'},
           'progress': {'supply.completed': 3, 'completedDeliveries (existing gate)': 4, 'rule': 'SupplyCompleted counts sequential committed belt_supply_1/2/3 rows (%s); the delivery gate counts every contract row incl. the ordinary BR-002 (%s); the page reads both, adds nothing' % (A['supplyCompleted'], A['deliveryGate'])}},
 'placement': {'finalReceipt': 'ledger 结算单 of BR-004 (latest only, %s): 报酬 1755 / 履约奖励 450 / 服务费 −70 / 实收 2135 - the reward line is an addend, so the lines sum (%s)' % (A['ledgerReceiptLatestOnly'], A['ledgerReceiptReward']),
               'history': 'all four contract rows stay in the existing history; no new ledger page or kind',
               'committedProgress': '委托页 only (供货批次 row / 三批已完成); the ledger shows money, not progress',
               'f2Completion': 'this card: 本批实收 2135 + 其中履约奖励 450 from business.latest (the committed receipt), never from the offer preview'},
 'observations': [{'id': 'O1', 'where': A['helmReceipt'], 'what': 'the helm receipt text puts 其中履约奖励 450 above 报酬 +1755 · 服务费 −70 … 净收入 2135; correct, but its component line does not show the 450 as an addend the way the ledger receipt does - engineering may align the two'}],
 'differences': [
  {'id': 'D1', 'what': 'rows', 'engineering': '去向, 储运, 航线风险 (+ premium sentence), 报酬, 服务费 on the F2 detail', 'card': 'P0 minimum kept: 供货批次, 货量, 路线, net, reward'},
  {'id': 'D2', 'what': 'reward row position', 'engineering': 'reward row above the net row (%s)' % A['f2RewardRow'], 'card': '其中履约奖励 directly below the net it is part of'},
  {'id': 'D3', 'what': 'completion', 'engineering': '供货批次 已完成 3 / 3 (%s) + 已结算净收入 2135 + 其中履约奖励 from supply.completionReward' % A['f2BatchRow'], 'card': 'MAIN505 copy: status 三批已完成 + 本批实收 2135 + 其中履约奖励 450, both from business.latest'},
  {'id': 'D4', 'what': 'completed agreement at the origin', 'engineering': 'acceptReason 三批供货已完成。 + disabled 接取委托', 'card': 'status 三批已完成 and the result rows, no disabled button (the same fact once)'},
  {'id': 'D5', 'what': 'batch-3 reward source', 'engineering': 'supply.completionReward', 'card': 'invoice.completion_bonus (contract field rewardIncluded); both 450 in every frame'},
  {'id': 'D6', 'what': 'list row', 'engineering': 'Ⅲ + name + 8 U / net', 'card': 'name only while selected (each number once on the screen)'},
  {'id': 'D7', 'what': 'route', 'engineering': '去向 only', 'card': '路线 北辰补给站 → 砾环采掘点 (catalog fixed origin / destination)'}],
 'gaps': [{'id': 'M1', 'what': 'no native frame of the refused accept', 'use': 'browse frame + the existing FailedAcceptOrder state (native: refusal leaves state unchanged)'},
          {'id': 'M2', 'what': 'no frame with canLoad (accepted, before loading) and none in flight', 'use': 'the 一键装货 / 看装货 F3 branches are not shown or tested here'},
          {'id': 'M3', 'what': 'no batch-2 frames', 'use': 'batch 2 is checked natively (continue-result.json); the card reuses the batch-1 / batch-3 branches'},
          {'id': 'M4', 'what': 'batch 1 browse has offer fields only (initial-offers.json)', 'use': 'route names from the catalog, no dock name in the nav'}]}
json.dump(OUT, open(os.path.join(W, 'ownership-p1.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('SA1_OWNERSHIP ok', supply_rows, other_rows)
