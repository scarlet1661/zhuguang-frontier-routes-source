# ART-UI-09-RISK-CHAIN (Claude, MAIN317): 签约风险 → 遇敌脱离 → 交货账本 as one clickable trip, following the MAIN317 Shipping run
# (encounter720 24d70514): 精密仪器转运 BR-007 from 启明港 to 远望站, Ⅲ 高危, premium 560, intercepted on the approach, escaped, delivered.
#   1. 签约: the F2 委托 page at 启明港 on the run's starting save (6,060 CR, empty hold), drawn as ART-UI-09 route-risk staging-p0 draws
#      it; every row quoted by the installed tariff from its own origin, and checked against the run's offer frame.
#   2. 遇敌脱离: the five frames of ART-UI-04 first interception staging-p0r1 (copied, SHA checked), after the run's approach frame.
#   3. 交货账本: the ledger states of ART-UI-09 risk-ledger staging-p0 (its ledger.json, SHA checked).
# Usage: python chain_prep.py <游戏 root> <work dir>
import sys, os, json, re, hashlib, shutil
ROOT, W = sys.argv[1:3]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); ART = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art')
SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
rd = lambda rel: open(lab(rel), encoding='utf-8').read()
sha = lambda b: hashlib.sha256(b).hexdigest()
fsha = lambda p: sha(open(p, 'rb').read())
lineno = lambda text, s: text[:text.index(s)].count('\n') + 1
SOURCE = {}
def need(key, rel, s):
    t = rd(rel); assert s in t, (key, s); SOURCE[key] = [rel, lineno(t, s)]; return t
def sums(pkg):
    return dict((n, h) for h, n in (l.split('  ', 1) for l in open(os.path.join(pkg, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()))
# ---------- the frozen packages this chain reuses ----------
RISK = os.path.join(ART, 'ART-UI-09-route-risk-v1', 'staging-p0'); LEDGER = os.path.join(ART, 'ART-UI-09-risk-ledger-v1', 'staging-p0')
ENC = os.path.join(ART, 'ART-UI-04-first-interception-v1', 'staging-p0r1')
PKGS = {'route-risk': (RISK, '96d949509717d4abee6cf37d0cac1fefc07ff8b3c82ef5f4ed56f406f21fef8e'), 'risk-ledger': (LEDGER, '16d76e808c89bfe7cfd270b87f72762de7b8f6df12a8ff797ef0229a34c5200f'),
        'first-interception-p0r1': (ENC, 'feb5079bdab9f07560b5b2f9651e235816e36e71f3efec885215a583790eb021')}
for name, (pkg, h) in PKGS.items():
    assert fsha(os.path.join(pkg, 'SHA256SUMS.txt')) == h, name
    assert all(fsha(os.path.join(pkg, *n.split('/'))) == d for n, d in sums(pkg).items()), name
LG = json.load(open(os.path.join(LEDGER, 'ledger.json'), encoding='utf-8'))
EN = json.load(open(os.path.join(ENC, 'interception.json'), encoding='utf-8'))
# ---------- the run: starting save, offer frame, approach frame ----------
RUN = LG['run']; FIX = os.path.dirname(LG['save'])
start_file = [n for n in os.listdir(lab(FIX)) if n.startswith('campaign-unreal.json.upgrade-v1-')]
assert len(start_file) == 1; START = FIX + '/' + start_file[0]
raw = open(lab(START), 'rb').read(); D = json.loads(json.loads(raw)['payload']); E = D['economy']
assert (D['stage'], D['flight']['dock'], D['credits'], D['destination'], D['order_key']) == ('available', 'haven', 6060, 'relay', 'relief') and D['credits'] == LG['opening']
assert all(v['units'] == 0 for v in E['hold'].values()) and 'mining' not in E and 'agriculture' not in E and E['stocks']['haven']['parts'] == 32
OFFER = RUN + '/intercept-offer.png'
APPROACH = EN['seat']['file']; assert fsha(lab(APPROACH)) == EN['seat']['sha256'] and EN['seat']['phase'] == 'orbital_arrive'
# the offer frame as the run drew it (read off intercept-offer.png): row label, units, net cap
OFFER_ROWS = [('边境补给', 12, 1130, ''), ('工程物资', 20, 1630, ''), ('精密仪器转运', 8, 2090, 'Ⅲ'), ('医疗专送', 4, 965, 'Ⅱ'), ('温室循环泵补给', 8, 1030, ''), ('整批冷链', 12, 1830, ''),
              ('合作社收成回运', 8, 910, ''), ('青禾地表补给', 8, 1180, ''), ('青禾收成运输', 8, 980, ''), ('石脊矿场备件补给', 8, 1540, 'Ⅱ'), ('石脊矿料外运', 12, 1827, 'Ⅱ'), ('青禾至石脊食品直运', 8, 1617, 'Ⅲ')]
# ---------- the tariff and the offer rules (asserted) ----------
SEC = SRC + 'WayfarerFreightSecurity.cpp'
sec = need('lanes', SEC, 'struct FLane {const TCHAR* A;const TCHAR* B;int Exposure;};')
need('valuePoints', SEC, 'const int ValuePoints=Declared>=5000?2:(Declared>=2500?1:0);')
need('tier', SEC, 'const int Tier=1+FMath::Min(2,L.Exposure+ValuePoints);')
need('pct', SEC, 'const int Pct=Tier==3?35:(Tier==2?15:0);')
need('premiumChance', SEC, '{"premium",C.Gross*Pct/100},{"chance",Tier==3?100:(Tier==2?35:0)}')
need('grade', SEC, 'I(Risk,"tier")==3?TEXT("Ⅲ 高危"):I(Risk,"tier")==2?TEXT("Ⅱ 警戒"):TEXT("Ⅰ 常规");')
need('reason2', SEC, 'if(Exposure==2)return Valuable?TEXT("无人区，高值货物"):TEXT("航线经过无人区");')
need('reason1', SEC, 'if(Exposure==1)return Valuable?TEXT("巡逻稀疏，高值货物"):TEXT("沿线巡逻稀疏");')
need('reason0', SEC, 'return Valuable?TEXT("货物价值高"):TEXT("沿线有巡逻");')
LANES = {frozenset((a, b)): int(x) for a, b, x in re.findall(r'\{TEXT\("([a-z_]+)"\),TEXT\("([a-z_]+)"\),(\d)\}', sec)}
body = sec[sec.index('int UnitValue(const FString& Id){'):sec.index('Map Quote(')]
UNIT = {i: int(v) for cond, v in re.findall(r'if\((.*)\)return (\d+);', body) for i in re.findall(r'TEXT\("([a-z_]+)"\)', cond)}
DEFAULT_UNIT = int(re.search(r'\n    return (\d+);\n\}', body)[1])
assert len(LANES) == 10 and UNIT['precision'] == 900 and DEFAULT_UNIT == 60
need('offerOrigin', SRC + 'WayfarerSession.cpp', 'const FString Origin=C->FixedOrigin.IsEmpty()?Dock():C->FixedOrigin;')
need('offerQuote', SRC + 'WayfarerSession.cpp', 'Map Risk=Locked?M(M(State,"contract_terms"),"security"):WFSecurity::Quote(*C,Origin,Destination);')
need('offerPremium', SRC + 'WayfarerSession.cpp', 'if(!Locked&&!B(M(State,"voyage"),"legacy")&&I(Risk,"premium")>0){Set(Bill,"gross",I(Bill,"gross")+I(Risk,"premium"));Set(Bill,"net",I(Bill,"net")+I(Risk,"premium"));}')
need('offerDestination', SRC + 'WayfarerSession.cpp', 'const FString Destination=Locked?S(State,"destination"):C->FixedDestination.IsEmpty()?WFEconomy::Destination(State):C->FixedDestination;')
need('offerFromOrigin', SRC + 'WayfarerSession.cpp', 'else if(!C->FixedOrigin.IsEmpty()&&Dock()!=C->FixedOrigin)Reason=TEXT("请到")+WFEconomy::PortName(C->FixedOrigin)+TEXT("接取这份委托。");')
need('greenhouse', SRC + 'WayfarerEconomy.cpp', 'return Has(E,"frontier")&&Remaining(E)>0&&S(M(E,"frontier"),"booked").IsEmpty()&&In(S(M(D,"flight"),"dock"),{"haven","relay"});')
need('agriOpening', SRC + 'WayfarerAgriculture.cpp', 'Map Opening(int Cycle){return Make({{"rules",1},{"opened_cycle",Cycle},{"parts",0},{"food",8},')
need('agriSupply', SRC + 'WayfarerAgriculture.cpp', 'if(I(M(M(E,"stocks"),"haven"),"parts")<4)return TEXT("启明港备件不足4U；先回运矿料推进加工，或补进备件。");')
need('mineOpening', SRC + 'WayfarerMining.cpp', 'Map Opening(int Cycle){return Make({{"rules",1},{"opened_cycle",Cycle},{"supplies",0},{"food",4},{"ore",12},')
need('mineSupply', SRC + 'WayfarerMining.cpp', 'if(Id==TEXT("mine_supply")&&I(N,"supplies")>8)return TEXT("矿场备件库空余容量不足8U；待生产消耗后再接补给。");')
need('industrySupply', SRC + 'WayfarerIndustry.cpp', 'return Available<8?FString::Printf(')
need('selectFixed', SRC + 'WayfarerSession.cpp', 'if(const auto* C=WFCatalog::FindContract(Id);C&&!C->FixedDestination.IsEmpty())Set(D,"destination",C->FixedDestination);')
need('accept', SRC + 'WayfarerSession.cpp', 'Set(D,"state_schema",14);Set(M(D,"contract_terms"),"security",Risk);')
need('loaded', SRC + 'WayfarerSession.cpp', 'Message=TEXT("货物已装载并固定。");')
need('noOverride', SRC + 'WayfarerInterception317Audit.inl', 'Check(TEXT("cannot override threat with navigation"),!G.Travel())')
need('escapeClick', SRC + 'WayfarerInterception317Audit.inl', 'Click(TEXT("encounter:escape"))&&PhaseId()==TEXT("escape")&&!G.Travel()')
need('resumeC', SRC + 'WayfarerInterception317Audit.inl', 'Press(Pilot,EKeys::C)&&PhaseId()==TEXT("resolved")')
need('selfDefenceLater', 'Docs/ArtContracts/货运分级与航区-main317.md', '自卫武器和组件损伤另设里程碑。')
need('contactBoundary', 'Docs/ArtContracts/货运分级与航区-main317.md', '首版使用每条已勘定航线的进近边界作为相遇点。')
need('playerResumes', 'Docs/ArtContracts/货运分级与航区-main317.md', '脱离结束由玩家按 C 恢复航路。')
cat = need('catalog', SRC + 'WayfarerCatalog.cpp', '{TEXT("medical"),TEXT("医疗专送"),{TEXT("密封医疗箱")},900,true,TEXT("")},')
PLACE = dict(re.findall(r'\{TEXT\("([a-z_]+)"\),TEXT\("([^"]+)"\),FVector3f', cat))
CAT = []
for m in re.finditer(r'\{TEXT\("([a-z_]+)"\),TEXT\("([^"]+)"\),\{((?:TEXT\("[^"]*"\),?)+)\},(\d+),(true|false),TEXT\("([a-z_]*)"\)(?:,(\d+),(\d+),(\d+),(true|false)(?:,TEXT\("([a-z_]*)"\))?)?\}', cat):
    CAT.append({'id': m[1], 'name': m[2], 'units': 4 * len(re.findall(r'TEXT\(', m[3])), 'gross': int(m[4]), 'cold': m[5] == 'true', 'dest': m[6] or None,
                'service': int(m[8]) if m[8] else 70, 'origin': m[11] or None})
assert len(CAT) == 12
DOCK, ROUTE = 'haven', D['destination']
def quote(c, frm, to):
    x = LANES[frozenset((frm, to))]; declared = UNIT.get(c['id'], DEFAULT_UNIT) * c['units']
    vp = 2 if declared >= 5000 else (1 if declared >= 2500 else 0); tier = 1 + min(2, x + vp); premium = c['gross'] * {3: 35, 2: 15, 1: 0}[tier] // 100
    # the one main source (route-risk staging-p0's rule): the factor that reaches the grade alone, route first; else the pair as one phrase
    shown = '沿线有巡逻' if tier == 1 else ('航线经过无人区' if x == 2 else '沿线巡逻稀疏') if 1 + min(2, x) == tier else '货物价值高' if 1 + min(2, vp) == tier else '高值货物走巡逻稀疏的航线'
    return {'exposure': x, 'declared': declared, 'tier': tier, 'grade': {1: 'Ⅰ 常规', 2: 'Ⅱ 警戒', 3: 'Ⅲ 高危'}[tier], 'premium': premium, 'chance': {3: 100, 2: 35, 1: 0}[tier],
            'reason': shown, 'gross': c['gross'] + premium, 'service': c['service'], 'net': c['gross'] + premium - c['service']}
fr = E['frontier']; gh = max(0, 8 - fr.get('delivered', 0)) > 0 and not fr.get('booked')
offers = []
for c in CAT:
    origin = c['origin'] or DOCK; dest = c['dest'] or ROUTE
    reason = '请到%s接取这份委托。' % PLACE[c['origin']] if c['origin'] and c['origin'] != DOCK else ''
    if not reason and c['id'] == 'greenhouse' and not gh: reason = '当前港没有可接取的温室补给。'
    # a free-destination order follows the chosen route (SelectOrder of a fixed one moves the route), so it is quoted for each
    routes = {to: quote(c, origin, to) for to in PLACE if to != DOCK} if not c['dest'] and not reason else {}
    offers.append({**c, 'origin': origin, 'dest': c['dest'], 'to': dest, 'selectable': not reason, 'reason': reason, 'shortfall': max(0, c['units'] - 24) if not reason else 0,
                   'quote': quote(c, origin, dest), 'routes': routes})
# the run's offer frame: same rows, same order, same nets and the same Ⅱ / Ⅲ marks
assert [(o['name'], o['units'], o['quote']['net'], {1: '', 2: 'Ⅱ', 3: 'Ⅲ'}[o['quote']['tier']]) for o in offers] == OFFER_ROWS
assert [o['id'] for o in offers if o['selectable']] == ['relief', 'bulk', 'precision', 'medical', 'greenhouse', 'cold_bulk', 'surface_supply', 'mine_supply']
P = next(o for o in offers if o['id'] == 'precision')['quote']
assert (P['grade'], P['premium'], P['chance'], P['gross'], P['net'], P['reason']) == ('Ⅲ 高危', 560, 100, 2160, 2090, '货物价值高')
assert (P['tier'], P['premium'], P['chance'], P['declared'], P['exposure']) == tuple(LG['security'][k] for k in ('tier', 'premium', 'chance', 'declared', 'exposure'))
assert LG['receipt']['gross'] == P['gross'] and LG['receipt']['net'] == P['net']
# ---------- the frames of the flight ----------
os.makedirs(os.path.join(W, 'frames'), exist_ok=True)
FLIGHT = [('c03-approach', lab(APPROACH), EN['seat']['sha256'])] + [('c%02d-%s' % (4 + i, s['id']), os.path.join(ENC, *s['file'].split('/')), s['sha256']) for i, s in enumerate(EN['states'])]
for name, src, h in FLIGHT:
    assert fsha(src) == h, name; shutil.copyfile(src, os.path.join(W, 'frames', name + '.png'))
e1 = EN['states'][0]; assert e1['id'] == 'e1-spotted'
out = {'run': RUN, 'start': START, 'startSha256': sha(raw), 'offerShot': OFFER, 'offerShotSha256': fsha(lab(OFFER)), 'approach': APPROACH, 'approachSha256': EN['seat']['sha256'],
       'packages': {k: {'dir': os.path.relpath(v[0], os.path.join(ROOT)).replace('\\', '/'), 'sums': v[1]} for k, v in PKGS.items()},
       'source': SOURCE, 'sourceSha256': {rel: sha(open(lab(rel), 'rb').read()) for rel in sorted({v[0] for v in SOURCE.values()})},
       'places': PLACE, 'dock': DOCK, 'route': ROUTE, 'credits': D['credits'], 'offers': offers, 'precision': P,
       'flight': [{'id': n, 'file': 'frames/%s.png' % n, 'sha256': h} for n, _, h in FLIGHT],
       'hot': {k: e1['boxes720']['hot_' + k] for k in ('escape', 'defend')}, 'encounter': [{'id': s['id'], 'decide': s['decide'], 'surfaces': s['surfaces']} for s in EN['states']],
       'ledger': {k: LG[k] for k in ('before', 'after', 'receipt', 'security', 'inventoryCost', 'dockName', 'opening', 'frames', 'epoch', 'messages')}}
json.dump(out, open(os.path.join(W, 'chain.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('takeable', [o['name'] + ' ' + o['quote']['grade'] for o in offers if o['selectable']])
print('CHAIN_PREP sources', len(SOURCE), 'frames', len(FLIGHT), 'start', out['startSha256'][:16])
