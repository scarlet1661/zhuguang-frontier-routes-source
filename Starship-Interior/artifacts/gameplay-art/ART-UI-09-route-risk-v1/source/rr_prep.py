# ART-UI-09-ROUTE-RISK (Claude): 接单前选择风险 - the F2 委托 page at 远望 on MAIN312's real settled save (2,933 CR, 16 U free, the
# previous voyage's pump fault), after 查看新订单. Every order row is quoted the way the engine does it: OrderOffer takes the route the
# player chose (ChooseDestination; a fixed-destination order brings its own), WFSecurity::Quote reads the corridor's exposure and the
# declared cargo value, and the preview adds the risk premium to 报酬 and 净收入上限. The tariff is Codex's working copy of
# WayfarerFreightSecurity.cpp (uncommitted when this ran): its SHA-256 and time are recorded, and every rule used here is asserted
# against it, so a changed tariff stops this script instead of drawing stale numbers.
# Usage: python rr_prep.py <游戏 root> <work dir>
import sys, os, json, re, hashlib, datetime
ROOT, W = sys.argv[1:3]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
rd = lambda rel: open(lab(rel), encoding='utf-8').read()
sha = lambda b: hashlib.sha256(b).hexdigest()
lineno = lambda text, s: text[:text.index(s)].count('\n') + 1
SOURCE = {}
def need(key, rel, s):
    t = rd(rel); assert s in t, (key, s); SOURCE[key] = [rel, lineno(t, s)]; return t
# ---------- the save: MAIN312's end state at 远望 (the same file E313 started from) ----------
BILL = 'Automation/Evidence/RepairResume312/takeover-reopens.json'
STATE = 'Automation/Evidence/RepairResume312/164517-896843/phase-3.json'
bill = json.loads(open(lab(BILL), 'rb').read()); ph = json.loads(open(lab(STATE), 'rb').read())
D = ph['end']; E = D['economy']; V = D['voyage']
assert bill['passed'] and ph['passed'] and bill['finalCash'] == D['credits'] == 2933 and D['stage'] == 'settled' and D['flight']['dock'] == 'relay'
assert not V.get('legacy'), 'a legacy voyage would hide the premium in the preview'
# ---------- the tariff (Codex's working copy) ----------
SEC = SRC + 'WayfarerFreightSecurity.cpp'
sec = need('lanes', SEC, 'struct FLane {const TCHAR* A;const TCHAR* B;int Exposure;};')
need('declared', SEC, 'const int Declared=UnitValue(C.Id)*C.Units();')
need('valuePoints', SEC, 'const int ValuePoints=Declared>=5000?2:(Declared>=2500?1:0);')
need('tier', SEC, 'const int Tier=1+FMath::Min(2,L.Exposure+ValuePoints);')
need('pct', SEC, 'const int Pct=Tier==3?35:(Tier==2?15:0);')
need('premiumChance', SEC, '{"premium",C.Gross*Pct/100},{"chance",Tier==3?100:(Tier==2?35:0)}')
need('grade', SEC, 'I(Risk,"tier")==3?TEXT("Ⅲ 高危"):I(Risk,"tier")==2?TEXT("Ⅱ 警戒"):TEXT("Ⅰ 常规");')
need('reason2', SEC, 'if(Exposure==2)return Valuable?TEXT("无人区，高值货物"):TEXT("航线经过无人区");')
need('reason1', SEC, 'if(Exposure==1)return Valuable?TEXT("巡逻稀疏，高值货物"):TEXT("沿线巡逻稀疏");')
need('reason0', SEC, 'return Valuable?TEXT("货物价值高"):TEXT("沿线有巡逻");')
need('valuable', SEC, 'const bool Valuable=I(R,"declared")>=2500;')
need('reverse', SEC, 'if((From==L.A&&To==L.B)||(From==L.B&&To==L.A))')
LANES = {}
for a, b, x in re.findall(r'\{TEXT\("([a-z_]+)"\),TEXT\("([a-z_]+)"\),(\d)\}', sec):
    LANES[frozenset((a, b))] = int(x)
assert len(LANES) == 10
body = sec[sec.index('int UnitValue(const FString& Id){'):sec.index('Map Quote(')]
UNIT = {}
for cond, v in re.findall(r'if\((.*)\)return (\d+);', body):
    for i in re.findall(r'TEXT\("([a-z_]+)"\)', cond): UNIT[i] = int(v)
DEFAULT_UNIT = int(re.search(r'\n    return (\d+);\n\}', body)[1])
assert UNIT == {'precision': 900, 'medical': 650, 'greenhouse': 180, 'mine_supply': 180, 'surface_supply': 180, 'cold_bulk': 200, 'bulk': 90} and DEFAULT_UNIT == 60
# ---------- the engine around it (asserted) ----------
need('offerQuote', SRC + 'WayfarerSession.cpp', 'Map Risk=Locked?M(M(State,"contract_terms"),"security"):WFSecurity::Quote(*C,Origin,Destination);')
need('offerOriginQuote', SRC + 'WayfarerSession.cpp', 'const FString Origin=C->FixedOrigin.IsEmpty()?Dock():C->FixedOrigin;')
need('offerPremium', SRC + 'WayfarerSession.cpp', 'if(!Locked&&!B(M(State,"voyage"),"legacy")&&I(Risk,"premium")>0){Set(Bill,"gross",I(Bill,"gross")+I(Risk,"premium"));Set(Bill,"net",I(Bill,"net")+I(Risk,"premium"));}')
need('offerDestination', SRC + 'WayfarerSession.cpp', 'const FString Destination=Locked?S(State,"destination"):C->FixedDestination.IsEmpty()?WFEconomy::Destination(State):C->FixedDestination;')
need('offerSecurity', SRC + 'WayfarerSession.cpp', 'return Make({{"security",Risk?Risk:Make()},')
need('chooseDestination', SRC + 'WayfarerSession.cpp', 'if(const auto* C=WFCatalog::StateContract(D);C&&!C->FixedDestination.IsEmpty()&&Id!=C->FixedDestination)Set(D,"order_key","relief");Set(D,"destination",Id);')
need('chooseRule', SRC + 'WayfarerSession.cpp', 'if(ReadOnly||!FreeFlight()||Dock().IsEmpty()||!Port(Id)||Id==Dock())return Failure(TEXT("停靠后选择航线。"));')
need('selectFixed', SRC + 'WayfarerSession.cpp', 'if(const auto* C=WFCatalog::FindContract(Id);C&&!C->FixedDestination.IsEmpty())Set(D,"destination",C->FixedDestination);')
need('acceptUnsurveyed', SRC + 'WayfarerSession.cpp', 'if(!Risk)return Failure(TEXT("航线风险尚未勘定。"));')
need('acceptLocks', SRC + 'WayfarerSession.cpp', 'Set(D,"state_schema",14);Set(M(D,"contract_terms"),"security",Risk);')
need('acceptRoll', SRC + 'WayfarerSession.cpp', '{"phase",Roll<I(Risk,"chance")?"armed":"clear"},{"seconds",0.}}));')
need('offerOrigin', SRC + 'WayfarerSession.cpp', 'else if(!C->FixedOrigin.IsEmpty()&&Dock()!=C->FixedOrigin)Reason=TEXT("请到")+WFEconomy::PortName(C->FixedOrigin)+TEXT("接取这份委托。");')
need('offerDestHere', SRC + 'WayfarerSession.cpp', 'else if(!C->FixedDestination.IsEmpty()&&Dock()==C->FixedDestination)Reason=TEXT("本站是交付地点，请从始发港接取。");')
need('offerShort', SRC + 'WayfarerSession.cpp', 'AcceptReason=FString::Printf(TEXT("还缺 %d U 货位，请出售自营货物或扩容。"),Short);')
need('defaultDestination', SRC + 'WayfarerEconomy.cpp', 'return WFCatalog::FindPlace(Dest)!=nullptr&&Dest!=Dock?Dest:Other(Dock);')
need('other', SRC + 'WayfarerEconomy.cpp', 'FString Other(const FString& Port){return Port==TEXT("haven")?TEXT("relay"):TEXT("haven");}')
need('preview', SRC + 'WayfarerEconomy.cpp', 'Map PreviewContract(const FString& Id,bool Legacy){const auto* C=WFCatalog::FindContract(Id);return C?ContractInvoice(*C,100,Legacy?120:0):Make();}')
need('invoiceNet', SRC + 'WayfarerEconomy.cpp', '{"net",C.Gross-C.Service-Parts-Loss}')
need('invoicePremium', SRC + 'WayfarerEconomy.cpp', 'if(Bonus){Set(Bill,"gross",I(Bill,"gross")+Bonus);Set(Bill,"net",I(Bill,"net")+Bonus);}')
need('greenhouse', SRC + 'WayfarerEconomy.cpp', 'return Has(E,"frontier")&&Remaining(E)>0&&S(M(E,"frontier"),"booked").IsEmpty()&&In(S(M(D,"flight"),"dock"),{"haven","relay"});')
need('capacity', SRC + 'WayfarerEconomy.cpp', 'int32 Capacity(const Map& E){return 24+4*Level(E,TEXT("hold"));}')
need('units', 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerCatalog.h', 'int32 Units() const { return Batches.Num()*4; }')
need('settledLabel', SRC + 'WayfarerWorkbench298.inl', 'Row298(Detail,B(Q,"settled")?TEXT("已结算净收入"):TEXT("净收入上限"),CR298(I(Bill,"net")),FLinearColor::White,true);')
need('shortRow', SRC + 'WayfarerWorkbench298.inl', 'if(Need)Row298(Detail,TEXT("余舱还缺"),FString::Printf(TEXT("%d U"),Need),Ink298(TEXT("ff927d")));')
cat = need('catalog', SRC + 'WayfarerCatalog.cpp', '{TEXT("medical"),TEXT("医疗专送"),{TEXT("密封医疗箱")},900,true,TEXT("")},')
PLACE = dict(re.findall(r'\{TEXT\("([a-z_]+)"\),TEXT\("([^"]+)"\),FVector3f', cat))
assert PLACE == {'haven': '启明港', 'relay': '远望站', 'meadow': '麦穗站', 'agri_surface': '青禾地表港', 'mine_surface': '石脊矿港'}
CAT = []
for m in re.finditer(r'\{TEXT\("([a-z_]+)"\),TEXT\("([^"]+)"\),\{((?:TEXT\("[^"]*"\),?)+)\},(\d+),(true|false),TEXT\("([a-z_]*)"\)(?:,(\d+),(\d+),(\d+),(true|false)(?:,TEXT\("([a-z_]*)"\))?)?\}', cat):
    CAT.append({'id': m[1], 'name': m[2], 'units': 4 * len(re.findall(r'TEXT\(', m[3])), 'gross': int(m[4]), 'cold': m[5] == 'true', 'dest': m[6] or None,
                'service': int(m[8]) if m[8] else 70, 'origin': m[11] or None})
assert len(CAT) == 12 and len({c['id'] for c in CAT}) == 12, [c['id'] for c in CAT]
# ---------- the save at 远望 after 查看新订单 (Fresh: stage available, route = Other(relay) = 启明港) ----------
DOCK = 'relay'
# MAIN317's contract (Docs/ArtContracts/货运分级与航区-main317.md): the first-version table and its worked example agree with the tariff
CONTRACT = 'Docs/ArtContracts/货运分级与航区-main317.md'
need('contractI', CONTRACT, '| Ⅰ 常规 | 巡逻航段，申报货值低于 2,500 CR | 0 | 0 |')
need('contractII', CONTRACT, '| Ⅱ 警戒 | 巡逻稀疏或申报货值达到 2,500 CR，且未满足三级 | 35% | 基础运费的 15% |')
need('contractIII', CONTRACT, '| Ⅲ 高危 | 无人区、货值达到 5,000 CR，或同时满足两项二级条件 | 本次首版必遇一次 | 基础运费的 35% |')
need('contractExample', CONTRACT, '8 U 精密仪器申报 7,200 CR，基础运费 1,600、津贴 560、服务费 70，到站实际可收 2,090 CR')
need('contractOneRoute', CONTRACT, '首版每对港口只有一条实际航线，UI 只展示这条。')
need('contractFields', CONTRACT, '界面读取订单投影的 `security`，合同落款读取 `contract_terms.security`。')
need('contractScheme', CONTRACT, '两条备选航路实施前，只在设计比较图中标明“方案”，不能做成当前客户端中可选择的动作。')
lv_hold = max([0] + [r['level'] for r in E['ledger'] if r.get('kind') == 'upgrade' and r.get('key') == 'hold'])
occupied = sum(E['hold'][g]['units'] for g in ('water', 'food', 'medicine', 'ore', 'parts')); capacity = 24 + 4 * lv_hold; free = capacity - occupied
assert (capacity, occupied, free) == (24, 8, 16)
prev = V['event'] if V['elapsed'] > 0 or D['stage'] == 'settled' else V['previous_event']
assert prev == 'pump', 'the next voyage carries no cold-chain fault (FaultChance is 0 after a fault)'
fr = E['frontier']; gh = max(0, 8 - fr.get('delivered', 0)) > 0 and not fr.get('booked')
ROUTES = [p for p in PLACE if p != DOCK]
DEFAULT_ROUTE = 'haven'
def quote(c, to, frm=DOCK):
    x = LANES.get(frozenset((frm, to)))
    if x is None or to == frm: return None
    declared = UNIT.get(c['id'], DEFAULT_UNIT) * c['units']
    vp = 2 if declared >= 5000 else (1 if declared >= 2500 else 0)
    tier = 1 + min(2, x + vp); pct = {3: 35, 2: 15, 1: 0}[tier]
    valuable = declared >= 2500
    engine = (('无人区，高值货物' if valuable else '航线经过无人区') if x == 2 else ('巡逻稀疏，高值货物' if valuable else '沿线巡逻稀疏') if x == 1 else
              ('货物价值高' if valuable else '沿线有巡逻'))
    # the one main source shown: the factor that reaches this grade on its own (the route first), else the pair as one phrase
    if tier == 1: shown = '沿线有巡逻'
    elif 1 + min(2, x) == tier: shown = '航线经过无人区' if x == 2 else '沿线巡逻稀疏'
    elif 1 + min(2, vp) == tier: shown = '货物价值高'
    else: shown = '高值货物走巡逻稀疏的航线'
    premium = c['gross'] * pct // 100
    return {'exposure': x, 'declared': declared, 'valuePoints': vp, 'tier': tier, 'grade': {1: 'Ⅰ 常规', 2: 'Ⅱ 警戒', 3: 'Ⅲ 高危'}[tier], 'premium': premium,
            'chance': {3: 100, 2: 35, 1: 0}[tier], 'reasonEngine': engine, 'reason': shown,
            'gross': c['gross'] + premium, 'service': c['service'], 'net': c['gross'] + premium - c['service']}
pe = quote(next(c for c in CAT if c['id'] == 'precision'), 'relay', 'haven')
assert (pe['declared'], pe['grade'], pe['premium'], pe['service'], pe['net'], pe['chance']) == (7200, 'Ⅲ 高危', 560, 70, 2090, 100), 'the MAIN317 worked example'
offers = []
for c in CAT:
    reason = ''
    if c['origin'] and c['origin'] != DOCK: reason = '请到%s接取这份委托。' % PLACE[c['origin']]
    elif c['dest'] == DOCK: reason = '本站是交付地点，请从始发港接取。'
    elif c['id'] == 'greenhouse' and not gh: reason = '当前港没有可接取的温室补给。'
    short = max(0, c['units'] - free) if not reason else 0
    q = {to: quote(c, to) for to in ([c['dest']] if c['dest'] else ROUTES)} if not reason else {}
    offers.append({**c, 'selectable': not reason, 'reason': reason, 'shortfall': short, 'quotes': q})
takeable = [o['id'] for o in offers if o['selectable']]
assert takeable == ['relief', 'bulk', 'medical', 'greenhouse', 'cold_bulk'], takeable
assert next(o for o in offers if o['id'] == 'bulk')['shortfall'] == 4
O = {o['id']: o for o in offers}
# the two comparisons the sample is built around
A, B_ = O['relief']['quotes']['haven'], O['relief']['quotes']['mine_surface']
assert (A['grade'], A['net'], A['premium'], A['chance'], A['reasonEngine']) == ('Ⅰ 常规', 1130, 0, 0, '沿线有巡逻')
assert (B_['grade'], B_['net'], B_['premium'], B_['chance'], B_['gross'], B_['reasonEngine']) == ('Ⅲ 高危', 1550, 420, 100, 1620, '航线经过无人区')
Mq = O['medical']['quotes']['haven']
assert (Mq['grade'], Mq['net'], Mq['premium'], Mq['chance'], Mq['gross'], Mq['declared'], Mq['reasonEngine']) == ('Ⅱ 警戒', 965, 135, 35, 1035, 2600, '货物价值高')
copy = sorted({(q['reasonEngine'], q['reason']) for o in offers for q in o['quotes'].values() if q and q['reasonEngine'] != q['reason']})
out = {'bill': BILL, 'state': STATE, 'stateSha256': sha(open(lab(STATE), 'rb').read()), 'source': SOURCE,
       'sourceSha256': {rel: sha(open(lab(rel), 'rb').read()) for rel in sorted({v[0] for v in SOURCE.values()})},
       'contract': CONTRACT, 'contractExample': pe, 'tariffFile': SEC, 'tariffMtime': datetime.datetime.fromtimestamp(os.path.getmtime(lab(SEC))).isoformat(timespec='seconds'),
       'credits': D['credits'], 'dock': DOCK, 'places': PLACE, 'routes': ROUTES, 'defaultRoute': DEFAULT_ROUTE, 'capacity': capacity, 'occupied': occupied, 'free': free,
       'previousEvent': prev, 'lanes': {'%s-%s' % tuple(sorted(k)): v for k, v in LANES.items()}, 'unitValue': {**UNIT, '*': DEFAULT_UNIT},
       'offers': offers, 'copyChanges': [{'from': a, 'to': b} for a, b in copy],
       'messages': {'accepted': '委托已接取，可一键装货。', 'unsurveyed': '航线风险尚未勘定。'}}
json.dump(out, open(os.path.join(W, 'risk.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for o in offers:
    if o['selectable']: print(o['name'], {PLACE[t]: (q['grade'], q['net'], q['premium'], q['chance'], q['reason']) for t, q in o['quotes'].items()})
print('copy changes', copy)
print('RR_PREP sources', len(SOURCE), 'tariff', out['sourceSha256'][SEC][:16], out['tariffMtime'])
