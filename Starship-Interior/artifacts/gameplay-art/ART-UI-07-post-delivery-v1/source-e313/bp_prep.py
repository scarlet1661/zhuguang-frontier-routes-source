# ART-UI-07-POST-DELIVERY (Claude, MAIN312): after the first cold-chain medical run is settled at 远望 - keep the cash and take the next
# order, or compare the insulation / reliability refit. Starts from MAIN312's actual end state: the settled save written by the
# cross-process test (RepairResume312, phase 3 'end': 远望, 2,933 CR, BR-003 net 625 CR), checked against takeover-reopens.json.
# Everything shown is what the engine computes from that save, replayed here from the installed source (each rule asserted with its
# line): upgrade levels from the ledger (Level), UpgradeQuote, UpgradeGain, the next voyage's risk (Forecast / RiskSnapshot /
# WarmRate, with the previous event carried by Fresh), the ledger history (ReadLedgerRows / LedgerCaption), the 账本 page window
# (Summary / FirstIndustrialRun), the settled and refreshed order offers (OrderOffer), and the messages of a refit.
# MAIN313: re-anchored on the bench Codex changed at 17:40 - the quote rows (故障升温 / 常规故障率 / 下一航次故障率), 确认安装 / 重试安装 /
# 取消报价, a failed write that keeps the quote with 改装未保存, the 账本 page's 最近结算 right after a payment and its 改装投入 row,
# the settled order's 已结算净收入, and the history folded behind 展开历史流水.
# Usage: python bp_prep.py <游戏 root> <work dir>
import sys, os, json, re, hashlib, math
ROOT, W = sys.argv[1:3]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
rd = lambda rel: open(lab(rel), encoding='utf-8').read()
sha = lambda b: hashlib.sha256(b).hexdigest()
lineno = lambda text, s: text[:text.index(s)].count('\n') + 1
SOURCE = {}
def need(key, rel, s):
    t = rd(rel); assert s in t, (key, s); SOURCE[key] = [rel, lineno(t, s)]; return t
# ---------- the settled save (MAIN312) ----------
BILL = 'Automation/Evidence/RepairResume312/takeover-reopens.json'
STATE = 'Automation/Evidence/RepairResume312/164517-896843/phase-3.json'
bill = json.loads(open(lab(BILL), 'rb').read()); ph = json.loads(open(lab(STATE), 'rb').read())
D = ph['end']; E = D['economy']; V = D['voyage']
assert bill['passed'] and ph['passed'] and bill['finalCash'] == D['credits'] == 2933 and bill['receipt'] == D['receipt'] and D['receipt']['net'] == 625
assert D['stage'] == 'settled' and D['flight']['dock'] == 'relay' and bill['phases'][-1][-1]['event'] == 'paid-reopened' and bill['phases'][-1][-1]['cash'] == 2933
# ---------- installed rules (asserted) ----------
need('level', SRC + 'WayfarerEconomy.cpp', 'if(S(D,"kind")==TEXT("upgrade")&&S(D,"key")==KeyName)L=I(D,"level");')
need('capacity', SRC + 'WayfarerEconomy.cpp', 'int32 Capacity(const Map& E){return 24+4*Level(E,TEXT("hold"));}')
need('units', SRC + 'WayfarerEconomy.cpp', 'int32 Units(const Map& E){int32 R=0;for(const auto& Good:Goods(E))R+=I(Child(M(E,"hold"),Good),"units");return R;}')
need('price', SRC + 'WayfarerEconomy.cpp', 'KeyName==TEXT("hold")?900*(Prior+1):KeyName==TEXT("insulation")?700*(Prior+1):KeyName==TEXT("reliability")?800*(Prior+1):0;')
need('quote', SRC + 'WayfarerEconomy.cpp', 'return Make({{"ok",true},{"key",KeyName},{"level",Current+1},{"price",Price},{"port",Dock},{"revision",A(M(D,"economy"),"ledger").Num()}});')
need('quoteRules', SRC + 'WayfarerEconomy.cpp', 'if(Current>=2)return Reject("已安装最高等级。");int32 Price=UpgradePrice(KeyName,Current);if(I(D,"credits")<Price)return Reject("改装余额不足。");')
need('warm', SRC + 'WayfarerColdChain.cpp', 'double WarmRate(int32 Grade){const double Rates[]={.18,.12,.08};')
need('chance', SRC + 'WayfarerColdChain.cpp', 'const int32 Rates[]={40,25,10};return Previous!=TEXT("none")?0:Rates[FMath::Clamp(Grade,0,2)];')
need('risk', SRC + 'WayfarerColdChain.cpp', 'Map RiskSnapshot(const FString& Previous,int32 Grade){return Make({{"version",1},{"reliability",Grade},{"chance",FaultChance(Previous,Grade)}});}')
need('forecast', SRC + 'WayfarerColdChain.cpp', 'auto Previous=N(V,"elapsed")>0||S(D,"stage")==TEXT("settled")?S(V,"event"):S(V,"previous_event");')
need('freshCarries', SRC + 'WayfarerSession.cpp', 'Set(M(D,"voyage"),"previous_event",Get(M(State,"voyage"),"event"));')
need('next', SRC + 'WayfarerSession.cpp', 'else if(Action==TEXT("next")){D=Fresh();Message=TEXT("本站订单已刷新。");}')
need('refitWarm', SRC + 'WayfarerWorkbench298.inl', 'Row298(Detail,TEXT("故障升温"),FString::Printf(TEXT("%.2f → %.2f °C/s"),WFCold::WarmRate(Level),WFCold::WarmRate(Level+1)));')
need('refitFault', SRC + 'WayfarerWorkbench298.inl', 'else Row298(Detail,TEXT("常规故障率"),FString::Printf(TEXT("%d%% → %d%%"),WFCold::FaultChance(TEXT("none"),Level),WFCold::FaultChance(TEXT("none"),Level+1)));')
need('refitNextZero', SRC + 'WayfarerWorkbench298.inl', 'if(B(Forecast,"known")&&I(Forecast,"chance")==0)Row298(Detail,TEXT("下一航次故障率"),TEXT("0%"));')
need('refitCancel', SRC + 'WayfarerWorkbench298.inl', 'BenchAction(TEXT("upgrade:cancel"),TEXT("取消报价"),[this](){CloseRefitQuote();});')
need('refitKeepOnFail', SRC + 'WayfarerWorkbench298.inl', 'if(UpgradeQuote&&!Game.Upgrade(UpgradeQuote)&&Game.SaveStatusCode==TEXT("failed")&&Equal(V(UpgradeQuote).Data,V(Game.Session.UpgradeQuote(Refit)).Data))')
need('refitUnsaved', SRC + 'WayfarerWorkbench298.inl', 'return TEXT("改装未保存，余额和等级未变。");')
need('alert', SRC + 'WayfarerClientHUD.cpp', 'if(!DockFailure.IsEmpty())UI.Alert=DockFailure;')
need('escQuote', SRC + 'WayfarerWorkbench298.inl', 'else if(Bench==EBench::Dock&&DockSection==TEXT("upgrades")&&UpgradeQuote)CloseRefitQuote();')
need('escOrder', SRC + 'WayfarerWorkbench298.inl', 'else if(!ReturnOrder.IsEmpty()&&Bench==EBench::Dock)BackToOrder();')
need('refitHold', SRC + 'WayfarerWorkbench298.inl', 'Row298(Detail,TEXT("容量"),FString::Printf(TEXT("%d → %d U"),WFEconomy::Capacity(E),WFEconomy::Capacity(E)+(Level<2?4:0)));')
need('refitRows', SRC + 'WayfarerWorkbench298.inl', 'const FString Caption=FString(Name(Id))+FString::Printf(TEXT("     %d / 2"),L);')
need('refitRowResets', SRC + 'WayfarerWorkbench298.inl', '[this,Id](){Refit=Id;CloseRefitQuote();},true,Id==Refit)];')
need('refitPrice', SRC + 'WayfarerWorkbench298.inl', 'Row298(Detail,TEXT("安装后余额"),CR298(I(D,"credits")-I(Offer,"price")),FLinearColor::White,true);')
need('refitConfirm', SRC + 'WayfarerWorkbench298.inl', 'BenchAction(TEXT("upgrade:confirm"),DockOrderFailure().IsEmpty()?TEXT("确认安装"):TEXT("重试安装"),[this](){ConfirmRefit();}')
need('refitQuote', SRC + 'WayfarerWorkbench298.inl', 'BenchAction(TEXT("upgrade:quote:")+Refit,TEXT("查看价格")')
need('returnOrder', SRC + 'WayfarerWorkbench298.inl', 'BenchAction(TEXT("order:return"),TEXT("返回委托"),[this](){BackToOrder();});')
need('toRefit', SRC + 'WayfarerWorkbench298.inl', 'BenchAction(TEXT("order:refit"),TEXT("扩容")')
need('sellParts', SRC + 'WayfarerWorkbench298.inl', 'BenchAction(TEXT("order:sell-parts"),TEXT("卖配件")')
need('shortRow', SRC + 'WayfarerWorkbench298.inl', 'if(Need)Row298(Detail,TEXT("余舱还缺"),FString::Printf(TEXT("%d U"),Need),Ink298(TEXT("ff927d")));')
need('settledNext', SRC + 'WayfarerWorkbench298.inl', 'BenchAction(TEXT("act:next"),OrderStepLabel(TEXT("next")),[this](){OpenNextOrders();}')
need('settledLabel', SRC + 'WayfarerWorkbench298.inl', 'Row298(Detail,B(Q,"settled")?TEXT("已结算净收入"):TEXT("净收入上限"),CR298(I(Bill,"net")),FLinearColor::White,true);')
need('ledgerJustPaid', SRC + 'WayfarerWorkbench298.inl', 'const bool JustPaid=Runtime->Game->Session.Stage()==TEXT("settled")&&B(Summary,"hasSettlement")&&I(Current,"begin")>I(Current,"end");')
need('ledgerWindow', SRC + 'WayfarerWorkbench298.inl', 'auto Window=JustPaid?M(Summary,"completed"):(Industrial?Industrial:Current);')
need('ledgerTitle', SRC + 'WayfarerWorkbench298.inl', 'Line(Mid,JustPaid?TEXT("最近结算"):Industrial?TEXT("首趟工业运输"):TEXT("本期账本"),30);')
need('ledgerInvestment', SRC + 'WayfarerWorkbench298.inl', 'if(I(Window,"investment")>0)Row298(Right,TEXT("改装投入"),CR298(-I(Window,"investment")),FLinearColor::White,true);')
need('ledgerFolded', SRC + 'WayfarerClientHUD.cpp', 'Body->AddSlot().AutoHeight().Padding(0,4)[Button((Open?TEXT("收起"):TEXT("展开"))+Name,')
need('ongoingWindow', SRC + 'WayfarerBusiness.cpp', 'auto Ongoing=Window(Rows,Last+1,Rows.Num()-1,Last<0?N(E,"opening"):N(Completed,"closing"));')
need('ledgerRows', SRC + 'WayfarerWorkbench298.inl', 'Row298(Mid,TEXT("委托净收"),CR298(I(Window,"freightNet"))')
need('ledgerHistory', SRC + 'WayfarerClientHUD.cpp', 'for(const auto& Entry:WFUILayout::ReadLedgerRows(G)){')
need('ledgerMax', 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerUILayout.h', 'ReadLedgerRows(const FWayfarerGameplay& Game,int32 MaxEntries=20);')
need('investment', SRC + 'WayfarerBusiness.cpp', 'else if(Kind==TEXT("upgrade"))Investment-=Delta;')
need('industrial', SRC + 'WayfarerBusiness.cpp', 'if(Remaining==0)return Window(Rows,Begin,J,0);')
need('offerSettled', SRC + 'WayfarerSession.cpp', 'else if(Stage()==TEXT("settled"))Reason=TEXT("请先开始下一单。");')
need('offerOrigin', SRC + 'WayfarerSession.cpp', 'else if(!C->FixedOrigin.IsEmpty()&&Dock()!=C->FixedOrigin)Reason=TEXT("请到")+WFEconomy::PortName(C->FixedOrigin)+TEXT("接取这份委托。");')
need('offerShort', SRC + 'WayfarerSession.cpp', 'AcceptReason=FString::Printf(TEXT("还缺 %d U 货位，请出售自营货物或扩容。"),Short);')
need('greenhouse', SRC + 'WayfarerEconomy.cpp', 'return Has(E,"frontier")&&Remaining(E)>0&&S(M(E,"frontier"),"booked").IsEmpty()&&In(S(M(D,"flight"),"dock"),{"haven","relay"});')
need('supplyReason', SRC + 'WayfarerTransportChoices.cpp', 'if(Reason.IsEmpty()&&WFAgriculture::IsContract(Id))Reason=WFAgriculture::OrderReason(E,Id);')
need('upgradeDone', SRC + 'WayfarerSession.cpp', 'TEXT(" Mk.")+FString::FromInt(I(C,"level"))+TEXT(" 已安装。"));')
need('saveFailed', SRC + 'WayfarerSession.cpp', 'return Failure(TEXT("保存失败，本次操作未生效。"));')
need('receiptText', SRC + 'WayfarerView.cpp', 'TEXT("\\n报酬 +%d · 服务费 −%d\\n泵芯 −%d · 货损 −%d · 品质 %d%%\\n净收入 %d CR · 自营货物另行出售")')
cat = need('catalog', SRC + 'WayfarerCatalog.cpp', '{TEXT("medical"),TEXT("医疗专送"),{TEXT("密封医疗箱")},900,true,TEXT("")},')
CAT = []
for m in re.finditer(r'\{TEXT\("([a-z_]+)"\),TEXT\("([^"]+)"\),\{((?:TEXT\("[^"]*"\),?)+)\},(\d+),(true|false),TEXT\("([a-z_]*)"\)(?:,(\d+),(\d+),(\d+),(true|false)(?:,TEXT\("([a-z_]*)"\))?)?\}', cat):
    CAT.append({'id': m[1], 'name': m[2], 'units': 4 * len(re.findall(r'TEXT\(', m[3])), 'gross': int(m[4]), 'cold': m[5] == 'true', 'dest': m[6] or None, 'service': int(m[8]) if m[8] else 70, 'origin': m[11] or None})
assert len(CAT) == 11
PORT = {'haven': '启明港', 'relay': '远望站', 'meadow': '麦穗站', 'agri_surface': '青禾地表港', 'mine_surface': '石脊矿港'}
GOOD = {'water': '净水', 'food': '食品', 'medicine': '药品', 'ore': '矿料', 'parts': '工程配件'}
# the list the engine recorded at 远望 after a refresh (Return309): names, units, caps, and 边境补给 selected - explained by the catalogue
rr = json.load(open(lab('Automation/Evidence/Return309/final/return-frames.json'), encoding='utf-8'))['1080']['frames']['orders']['texts']
i = rr.index('货量 / 上限 CR') + 1
for j, c in enumerate(CAT):
    u, net = re.fullmatch(r'(\d+) U\s+(\d+)', rr[i + 2 * j + 1]).groups(); assert rr[i + 2 * j] == c['name'] and int(u) == c['units'] and int(net) == c['gross'] - c['service']
assert rr[i + 22] == '边境补给', 'after a refresh the first order is previewed'
# ---------- replays of the engine on this save ----------
ledger = E['ledger']
level = lambda k: max([0] + [r['level'] for r in ledger if r.get('kind') == 'upgrade' and r.get('key') == k])
LV = {k: level(k) for k in ('hold', 'insulation', 'reliability')}
assert LV == {'hold': 0, 'insulation': 0, 'reliability': 0}
units = sum(E['hold'][g]['units'] for g in ('water', 'food', 'medicine', 'ore', 'parts')); cap = 24 + 4 * LV['hold']; free = cap - units
inv_cost = sum(E['hold'][g]['cost'] for g in E['hold'])
def window(b, e, opening):
    cash = fr = buys = sales = cost = mt = inv = 0
    for r in ledger[b:e + 1]:
        d = r.get('delta', 0); cash += d; k = r['kind']
        if k == 'contract': fr += d
        elif k == 'buy': buys -= d
        elif k == 'sell': sales += d; cost += r.get('cost', 0)
        elif k == 'maintenance': mt -= d
        elif k == 'upgrade': inv -= d
    return {'opening': opening, 'closing': opening + cash, 'cashDelta': cash, 'freightNet': fr, 'tradeProfit': sales - cost, 'maintenance': mt, 'investment': inv, 'realized': fr + sales - cost - mt}
contracts = [j for j, r in enumerate(ledger) if r['kind'] == 'contract']; last, prior = contracts[-1], contracts[-2]
opening = E.get('opening', 0) + sum(r.get('delta', 0) for r in ledger[:prior + 1])
completed = window(prior + 1, last, opening); ongoing = window(last + 1, len(ledger) - 1, completed['closing'])
assert completed['closing'] == D['credits'] and ongoing['cashDelta'] == 0 and completed['freightNet'] == 625
just_paid = D['stage'] == 'settled' and last == len(ledger) - 1   # the ongoing window begins after its end: 账本 shows 最近结算 (completed)
assert just_paid
def industrial():
    begin = job = None; rem = held = 0
    for j, r in enumerate(ledger):
        k = r['kind']; parts = r.get('good') == 'parts'
        if k == 'mining_accept' and begin is None: begin = j
        if k == 'processing_start' and begin is not None and job is None: job = r['id']
        if k == 'processing_collect':
            if job is not None and r['id'] == job:
                if held: return None
                rem = r['qty']
            elif rem > 0: return None
            held += r['qty']
        if parts and k == 'buy':
            if rem > 0: return None
            held += r['qty']
        if parts and k == 'sell':
            held -= r['qty']
            if rem > 0:
                rem -= r['qty']
                if rem == 0: return window(begin, j, 0)
                if rem < 0: return None
    return None
assert industrial() is None, 'the 账本 page shows the ongoing window'
def caption(r):
    k = r['kind']
    if k in ('buy', 'sell'): return '%s · %s%s %d U' % (PORT[r['port']], '买入 ' if k == 'buy' else '卖出 ', GOOD[r['good']], r['qty'])
    if k == 'contract': return r['id'] + ' · 运输'
    if k == 'upgrade': return {'hold': '货舱扩容', 'insulation': '隔热增强'}.get(r['key'], '可靠性提升') + ' · Mk.%d' % r['level']
    if k == 'processing_start': return '委托加工 · 矿料 → 工程配件'
    if k == 'processing_collect': return '领取工程配件 %d U' % r['qty']
    if k == 'maintenance': return '换泵维护'
    if k == 'market_tick': return '抵达 ' + PORT[r['port']]
    if k == 'crew_reserve': return '预留船员工资'
    if k == 'crew_paid': return '结清船员工资'
    if k == 'crew_hire': return '雇佣轮机员'
    if k == 'crew_dismiss': return '船员解约'
    if k.startswith('crew_'): return '船员指令'
    if k == 'client_accept': return r['id'] + ' · 预留委托货'
    return r.get('id', '')
history = [{'caption': caption(r), 'delta': r.get('delta')} for r in reversed(ledger[-20:]) if caption(r)]
# the next voyage (Fresh carries this voyage's event into previous_event; the accept draws the risk from it)
prev = V['event'] if V['elapsed'] > 0 or D['stage'] == 'settled' else V['previous_event']
chance = lambda p, g: 0 if p != 'none' else [40, 25, 10][min(max(g, 0), 2)]
WARM = [.18, .12, .08]
risk = {'previous': prev, 'next': {'now': chance(prev, LV['reliability']), 'withReliability': chance(prev, LV['reliability'] + 1)},
        'after': {'now': chance('none', LV['reliability']), 'withReliability': chance('none', LV['reliability'] + 1)},
        'warm': {'now': WARM[LV['insulation']], 'withInsulation': WARM[LV['insulation'] + 1]},
        'buffer': {'now': int(4 / WARM[LV['insulation']]), 'withInsulation': int(4 / WARM[LV['insulation'] + 1])}}
assert prev == 'pump' and risk['next'] == {'now': 0, 'withReliability': 0} and risk['after'] == {'now': 40, 'withReliability': 25}
def gain(k, lv):
    n = min(lv + 1, 2)
    if k == 'insulation': return '故障升温 %.2f → %.2f°C/s\n4→8°C 缓冲约 %d → %d 秒 · 不恢复已损品质' % (WARM[lv], WARM[n], int(4 / WARM[lv]), int(4 / WARM[n]))
    if k == 'reliability': return '冷链可触发航次故障率 %d%% → %d%%\n下次接单／自由起航生效；事故后下一航次仍无事故' % ([40, 25, 10][lv], [40, 25, 10][n])
    return None
PRICE = {'hold': 900, 'insulation': 700, 'reliability': 800}
# offers: settled (the delivered medical order, locked), then after 查看新订单 (Fresh: stage available, destination = Other(relay) = haven)
fr_ = E['frontier']; gh = 'frontier' in E and max(0, 8 - fr_.get('delivered', 0)) > 0 and not fr_.get('booked') and D['flight']['dock'] in ('haven', 'relay')
offers = []
for c in CAT:
    reason = ''
    if c['origin'] and c['origin'] != 'relay': reason = '请到%s接取这份委托。' % PORT[c['origin']]
    elif c['dest'] and c['dest'] == 'relay': reason = '本站是交付地点，请从始发港接取。'
    elif c['id'] == 'greenhouse' and not gh: reason = '当前港没有可接取的温室补给。'
    short = max(0, c['units'] - free)
    accept = reason or ('还缺 %d U 货位，请出售自营货物或扩容。' % short if short else '')
    offers.append({'id': c['id'], 'name': c['name'], 'units': c['units'], 'cold': c['cold'], 'gross': c['gross'], 'service': c['service'], 'net': c['gross'] - c['service'],
                   'dest': c['dest'] or 'haven', 'selectable': not reason, 'acceptable': not accept, 'reason': reason, 'acceptReason': accept, 'shortfall': short if not reason else 0})
assert [o['id'] for o in offers if o['acceptable']] == ['relief', 'medical', 'greenhouse', 'cold_bulk'] and next(o for o in offers if o['id'] == 'bulk')['shortfall'] == 4
rc = D['receipt']
out = {'bill': BILL, 'billSha256': sha(open(lab(BILL), 'rb').read()), 'state': STATE, 'stateSha256': sha(open(lab(STATE), 'rb').read()), 'source': SOURCE,
       'sourceSha256': {rel: sha(open(lab(rel), 'rb').read()) for rel in sorted({v[0] for v in SOURCE.values()})},
       'credits': D['credits'], 'receipt': rc, 'quality': V['quality'], 'levels': LV, 'capacity': cap, 'occupied': units, 'free': free, 'inventoryCost': inv_cost,
       'heldParts': E['hold']['parts']['units'], 'revision': len(ledger), 'completed': completed, 'ongoing': ongoing, 'history': history, 'risk': risk,
       'prices': PRICE, 'justPaid': just_paid, 'offers': offers, 'settledOrder': {'id': D['order_key'], 'dest': D['destination']},
       'receiptText': '已结算 · %s\n报酬 +%d · 服务费 −%d\n泵芯 −%d · 货损 −%d · 品质 %d%%\n净收入 %d CR · 自营货物另行出售' % (rc['id'], rc['gross'], rc['service'], rc['parts'], rc['loss'], rc['quality'], rc['net']),
       'messages': {'saveFailed': '保存失败，本次操作未生效。', 'unsaved': '改装未保存，余额和等级未变。', 'refreshed': '本站订单已刷新。', 'funds': '改装余额不足。', 'maxed': '已安装最高等级。', 'done': {'hold': '模块货架', 'insulation': '冷藏隔热', 'reliability': '冗余控制'}}}
json.dump(out, open(os.path.join(W, 'business.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('credits', D['credits'], 'levels', LV, 'free', free, 'of', cap, 'inv', inv_cost, 'history', len(history), 'risk', risk)
print('acceptable', [o['name'] for o in offers if o['acceptable']])
print('BP_PREP sources', len(SOURCE))
