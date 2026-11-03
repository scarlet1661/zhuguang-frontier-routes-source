# ART-UI-09-ROUTE-CHOICE (Claude): 同一票货选航路 - 启明港 → 远望站, 8 U 精密仪器转运 (the user's order) and, as Codex's MAIN317 receipt
# asks, a low-value order on the same pair (边境补给 12 U) where the zone changes the grade. Two routes per order: 巡逻绕行 and 穿越无人区.
# MAIN317: each port pair has one real route today; alternative routes are design candidates, never a selectable action in the current
# client. So every number is tagged: implemented (with its source) or candidate (with the rule it was made from).
#   implemented: today's lane 启明港–远望站 (exposure 0), its real quote (the run's offer frame), the tariff formula, and the route
#                preview of today's quantum segment (charge + cruise + exit, as the F1 route row rounds it up).
#   candidate:   the crossing route's exposure (2) and its quote by the same formula; the detour's quantum time (today's cruise x 1.5).
# Usage: python rc_prep.py <游戏 root> <work dir>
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
# ---------- the contract ----------
C = 'Docs/ArtContracts/货运分级与航区-main317.md'
need('contractTable3', C, '| Ⅲ 高危 | 无人区、货值达到 5,000 CR，或同时满足两项二级条件 | 本次首版必遇一次 | 基础运费的 35% |')
need('contractTable1', C, '| Ⅰ 常规 | 巡逻航段，申报货值低于 2,500 CR | 0 | 0 |')
need('contractOncePremium', C, '相同货物进入无人区仍只领一次三级津贴。')
need('contractExample', C, '8 U 精密仪器申报 7,200 CR，基础运费 1,600、津贴 560、服务费 70，到站实际可收 2,090 CR')
need('contractRoutes', C, '给同一货单提供绕行巡逻区与穿越无人区两条可飞的航路，比较多花的时间、收入与风险。首版每对港口只有一条实际航线，UI 只展示这条。')
need('contractScheme', C, '两条备选航路实施前，只在设计比较图中标明“方案”，不能做成当前客户端中可选择的动作。')
need('contractSegments', C, '每段记录进入与离开的实际距离边界、执法覆盖、可遇目标及安全脱离距离。')
need('contractLater', C, '护航费、绕行燃料、维修成本和可能的损失进入账本，让安全路线在低毛利或贵重单程中也有价值。')
RECEIPT = 'Docs/ArtContracts/ART-UI-09-risk-chain-main317-review.json'
rc = json.load(open(lab(RECEIPT), encoding='utf-8'))
assert rc['blockingAuthorRepairs'] == [] and '巡逻绕行与无人区直穿选路样板' in rc['allowedNext'] and '精密器材用于验证高价值不能假降级' in rc['allowedNext']
# ---------- the tariff ----------
SEC = SRC + 'WayfarerFreightSecurity.cpp'
sec = need('lanes', SEC, 'struct FLane {const TCHAR* A;const TCHAR* B;int Exposure;};')
need('valuePoints', SEC, 'const int ValuePoints=Declared>=5000?2:(Declared>=2500?1:0);')
need('tier', SEC, 'const int Tier=1+FMath::Min(2,L.Exposure+ValuePoints);')
need('pct', SEC, 'const int Pct=Tier==3?35:(Tier==2?15:0);')
need('premiumChance', SEC, '{"premium",C.Gross*Pct/100},{"chance",Tier==3?100:(Tier==2?35:0)}')
need('grade', SEC, 'I(Risk,"tier")==3?TEXT("Ⅲ 高危"):I(Risk,"tier")==2?TEXT("Ⅱ 警戒"):TEXT("Ⅰ 常规");')
need('reason2', SEC, 'if(Exposure==2)return Valuable?TEXT("无人区，高值货物"):TEXT("航线经过无人区");')
need('reason0', SEC, 'return Valuable?TEXT("货物价值高"):TEXT("沿线有巡逻");')
need('laneHavenRelay', SEC, '{TEXT("haven"),TEXT("relay"),0}')
body = sec[sec.index('int UnitValue(const FString& Id){'):sec.index('Map Quote(')]
UNIT = {i: int(v) for cond, v in re.findall(r'if\((.*)\)return (\d+);', body) for i in re.findall(r'TEXT\("([a-z_]+)"\)', cond)}
DEFAULT_UNIT = int(re.search(r'\n    return (\d+);\n\}', body)[1])
cat = need('catalog', SRC + 'WayfarerCatalog.cpp', '{TEXT("precision"),TEXT("精密仪器转运"),{TEXT("光学仪器"),TEXT("精密测量组件")},1600,false,TEXT("relay"),1,70,50,false,TEXT("haven")},')
need('catalogRelief', SRC + 'WayfarerCatalog.cpp', '{TEXT("relief"),TEXT("边境补给"),{TEXT("净水补给"),TEXT("营养食品"),TEXT("常温医疗包")},1200,false,TEXT("")},')
ORDERS = {'precision': {'name': '精密仪器转运', 'units': 8, 'gross': 1600, 'service': 70, 'cold': False},
          'relief': {'name': '边境补给', 'units': 12, 'gross': 1200, 'service': 70, 'cold': False}}
# ---------- today's quantum segment, 启明港 → 远望站 ----------
PREVIEW = 'Automation/Evidence/route-preview-verification.json'
pv = json.load(open(lab(PREVIEW), encoding='utf-8'))
assert pv['passed'] and not pv['personalSaveAccessed']
P = next(e['data'] for e in pv['examples'] if (e['data']['origin'], e['data']['destination']) == ('haven', 'relay'))
assert P['valid'] and P['chargeSeconds'] == 8 and P['exitSeconds'] == 4 and abs(P['quantumSeconds'] - (P['chargeSeconds'] + P['cruiseSeconds'] + P['exitSeconds'])) < 1e-9
need('routeRow', SRC + 'WayfarerInterface225.cpp', 'FString::Printf(TEXT(" · 量子 %.0f 秒"),FMath::CeilToDouble(N(P,"quantumSeconds")))')
need('previewScope', SRC + 'WayfarerRoutePreview.cpp', '预计量子段仅含充能、巡航和退出；当地离港、进近停靠、装卸及故障处理另计。')
need('previewQuery', SRC + 'WayfarerRoutePreview.cpp', '{"quantumSeconds",Route.Duration()},{"quantumLegs",Route.Points.Num()-1}});')
DETOUR = 1.5   # candidate: the patrol detour flies today's cruise one and a half times; charge and exit unchanged
today = math.ceil(P['quantumSeconds'])
detour_s = P['chargeSeconds'] + P['cruiseSeconds'] * DETOUR + P['exitSeconds']
# ---------- quotes ----------
def quote(oid, exposure):
    o = ORDERS[oid]; declared = UNIT.get(oid, DEFAULT_UNIT) * o['units']
    vp = 2 if declared >= 5000 else (1 if declared >= 2500 else 0); tier = 1 + min(2, exposure + vp); premium = o['gross'] * {3: 35, 2: 15, 1: 0}[tier] // 100
    shown = '沿线有巡逻' if tier == 1 else ('航线经过无人区' if exposure == 2 else '沿线巡逻稀疏') if 1 + min(2, exposure) == tier else '货物价值高' if 1 + min(2, vp) == tier else '高值货物走巡逻稀疏的航线'
    return {'exposure': exposure, 'declared': declared, 'tier': tier, 'grade': {1: 'Ⅰ 常规', 2: 'Ⅱ 警戒', 3: 'Ⅲ 高危'}[tier], 'reason': shown,
            'premium': premium, 'chance': {3: 100, 2: 35, 1: 0}[tier], 'gross': o['gross'] + premium, 'net': o['gross'] + premium - o['service']}
ROUTES = [
    {'id': 'patrol', 'name': '巡逻绕行', 'exposure': 0, 'seconds': math.ceil(detour_s), 'secondsExact': detour_s,
     'status': {'time': 'candidate', 'risk': 'implemented', 'net': 'implemented'},
     'why': {'time': '今天的量子段：充能 %d + 巡航 %.1f × %.1f + 退出 %d 秒（绕行倍数为设计候选）' % (P['chargeSeconds'], P['cruiseSeconds'], DETOUR, P['exitSeconds']),
             'risk': '今天这段航线的暴露度 0（沿线有巡逻），按现行公式', 'net': '今天的真实报价'}},
    {'id': 'wild', 'name': '穿越无人区', 'exposure': 2, 'seconds': today, 'secondsExact': P['quantumSeconds'],
     'status': {'time': 'implemented', 'risk': 'candidate', 'net': 'candidate'},
     'why': {'time': '今天这条直线航段的实测量子段（航路本身是设计候选）', 'risk': '暴露度 2（无人区）为设计候选，按现行公式', 'net': '按现行公式；三级津贴仍只领一次'}}]
for r in ROUTES:
    r['quotes'] = {oid: quote(oid, r['exposure']) for oid in ORDERS}
pq, wq = ROUTES[0]['quotes']['precision'], ROUTES[1]['quotes']['precision']
# the high-value order cannot be graded down by the patrol detour (the receipt's check), and the contract example holds
assert (pq['grade'], pq['premium'], pq['net'], pq['reason']) == ('Ⅲ 高危', 560, 2090, '货物价值高') and (wq['grade'], wq['premium'], wq['net'], wq['reason']) == ('Ⅲ 高危', 560, 2090, '航线经过无人区')
pr, wr = ROUTES[0]['quotes']['relief'], ROUTES[1]['quotes']['relief']
assert (pr['grade'], pr['net']) == ('Ⅰ 常规', 1130) and (wr['grade'], wr['premium'], wr['net'], wr['chance']) == ('Ⅲ 高危', 420, 1550, 100)
# today's real offer frame (MAIN317 run 24d70514, intercept-offer.png): 精密仪器转运 8 U 2090 Ⅲ, 边境补给 12 U 1130
OFFER = 'Automation/Evidence/ShippingAcceptance/20261102-195428-playable273-encounter720-24d70514/intercept-offer.png'
assert today == 34 and ROUTES[0]['seconds'] == 44
out = {'receipt': RECEIPT, 'receiptAllowedNext': rc['allowedNext'], 'contract': C, 'preview': PREVIEW, 'previewSha256': sha(open(lab(PREVIEW), 'rb').read()), 'previewData': P,
       'offerShot': OFFER, 'offerShotSha256': sha(open(lab(OFFER), 'rb').read()), 'source': SOURCE,
       'sourceSha256': {rel: sha(open(lab(rel), 'rb').read()) for rel in sorted({v[0] for v in SOURCE.values()})},
       'origin': '启明港', 'destination': '远望站', 'detourFactor': DETOUR, 'todaySeconds': today, 'orders': ORDERS, 'routes': ROUTES, 'unitValue': {**UNIT, '*': DEFAULT_UNIT}}
json.dump(out, open(os.path.join(W, 'routes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for r in ROUTES:
    print(r['name'], r['seconds'], {o: (q['grade'], q['reason'], q['net']) for o, q in r['quotes'].items()})
print('RC_PREP sources', len(SOURCE), 'today', today, 'detour', round(detour_s, 2))
