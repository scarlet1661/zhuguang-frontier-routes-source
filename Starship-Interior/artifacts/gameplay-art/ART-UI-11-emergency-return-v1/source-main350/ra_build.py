# ART-UI-11 MAIN350 · 带余货去异港：启明卖 1 U 后带 3 U 到远望站，看当地报价，再卖或继续持有 (Claude, 2026-11-04)
# Start (MAIN350 measured, ART-UI-11-partial-main350-review.json): 启明港 cycle 6 after selling 1 U for 54, balance 3609, 3 U left at 606 CR.
# Departure estimates from that state: 远望站 约 264 (-342), 麦穗站 约 352 (-254); 启明 itself 156 (-450). The departure page is staging-main349r1
# ps-sold (reused by path + SHA; the MAIN350 Shipping capture parts-sold matches it). Travel changes no credits (credits only move on trade,
# settlement, upgrade, repair, crew, processing - WayfarerSession / Economy / Engineer), so the balance on arrival is 3609.
# MAIN351 (ArtRequests 20:15, ART-UI-11-partial-r1-main351-review.json, native): direct to 远望站, cycle 7: forecast 264 = quote 264 = proceeds 264,
# cost 606, -342, balance 3609 -> 3873; cancelling keeps 3 U / 606 / 3609. (Staying at 启明: 156, 3765.) Estimates from 远望站 to the other ports
# are not measured and stay blank.
# New frames (720p / 1080p) at 远望站, cockpit view, F2 交易 · 工程配件:
#   rv-arrive  no quote open (Trade298 idle phase) = on arrival and again after 取消报价: 持货 3 U, amount row 3 U (Quantity = Remaining),
#              比较港口 · 3 U opened = held quantity, column 「报价 / CR」: 启明港 约 __, 远望站 264 -342 (the local quote, no 约), 麦穗站 约 __;
#              footer 「成本 606 CR · 直达估价，运费另计」 (idle: CostShown false, the cost appears only here); 卖出 (primary) / 买入; balance 3609.
#   rv-quote   卖出 3 U: 应收 264, 本批成本 606 (qty == held), 亏损 -342, 比较港口 · 3 U (预估, 远望 itself left out): 启明港 约 __, 麦穗站 约 __;
#              footer without the cost; 确认卖出 3 U / 取消报价; balance 3609.
#   rv-sold    the receipt at rest: 已成交, 实收 264, 持货 0 U (no 剩余持货成本: nothing held; no 比较港口: held 0), amount row stays 3 U
#              (Remaining 0 leaves Quantity), 买入 first and primary / 卖出 disabled (SellFirst false); list 0 U; balance 3873.
# Plate: the MAIN350 Shipping capture parts-sold (newest client, cockpit, no notice). Port-specific parts replaced:
#   left    header 启明港 -> 远望站 (kit Bold 28, checked against the real 远望站 header of risk intercept-delivered, current UI);
#           rows 船坞 7 and 委托加工 erased (yard / factory are not offered at 远望站: Workbench298.inl:922-925; risk capture lists 交易..补给)
#   mid     below the list (y 700-1046): the world signs seen through the panel come from a real 远望站 cockpit capture (business-ledger,
#           MAIN312): 「已停靠」 / 「启明港 下一程」; balance row redrawn at rest
#   strips  left / right / bottom screen strips (scene only) from the same 远望站 capture
#   right   the r3 clean plate (as staging-main349r1) below the captured title 工程配件
# Kit: yr_build.py + ps1_build.py helpers as frozen in staging-main349r1; it must first rebuild the MAIN350 captures parts-remainder (3 U quote)
# and parts-sold (receipt) within 2 px. Also writes the E350-01 comparison of staging-main349r1 against the MAIN350 captures.
# Usage: python ra_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
K11 = sys.argv[3]
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs, render
FN = {'Barlow': BARLOW, **{w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}}
GOODS = [('parts', '工程配件'), ('water', '净水'), ('food', '食品'), ('medicine', '药品'), ('ore', '矿料')]
DISC_EDGE = (64, 88, 94); YC = 176; BL = '{blank} CR'
_p1 = open(os.path.join(HERE, 'ps1_build.py'), encoding='utf-8').read()
exec(_p1[_p1.index('\ndef stack_at'):_p1.index('\nfor d_ in (')])                                    # helpers as frozen in staging-main349r1
def shift(d, label, value): return ((d[label][1] + d[label][3]) / 2.0 / s, d[value][2] / s)          # (dy, dx) in 1080 units, as ps1_build.py
P350 = {'1080': os.path.join(EV, '20261104-200612-playable273-partial1080-a1b3e935'), '720': os.path.join(EV, '20261104-200510-playable273-partial720-e9eadd1b')}
BIZ = {'1080': os.path.join(EV, '20261102-180018-playable273-business1080-99ee6a81', 'business-ledger.png'), '720': os.path.join(EV, '20261102-175810-playable273-business720-be2e30e7', 'business-ledger.png')}
RISK = {'1080': os.path.join(EV, '20261104-111428-playable273-risk1080-4a88e876', 'intercept-delivered.png'), '720': os.path.join(EV, '20261104-111545-playable273-risk720-b88f0972', 'intercept-delivered.png')}
ORE = {'1080': os.path.join(EV, '20261104-144359-playable273-ore1080-fd4ded2d'), '720': os.path.join(EV, '20261104-144456-playable273-ore720-e03f7cb5')}
TREF = {'1080': os.path.join(EV, '20261103-012618-playable273-workbench1080-a31c9fda', 'c2-trade.png'), '720': os.path.join(EV, '20261103-012916-playable273-workbench720-5a62b091', 'c2-trade.png')}
R1 = os.path.join(K11, 'staging-main349r1')
REVP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-partial-main350-review.json'); N350 = json.load(open(REVP, encoding='utf-8'))['native']
MK = {m_['port']: m_ for m_ in N350['markets']}; S1 = N350['soldOne']; LEFT = N350['remainingUnits']; COST = N350['ledgerInventoryCost']
M = {'balance': S1['balance'], 'left': LEFT, 'cost': COST, 'sold1': S1, 'depart': {'haven': (MK['haven']['total'], MK['haven']['profit']), 'relay': (MK['relay']['total'], MK['relay']['profit']),
     'meadow': (MK['meadow']['total'], MK['meadow']['profit'])}, 'arrivalBalance': S1['balance']}
REV351P = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-partial-r1-main351-review.json')
N351 = {r_['port']: r_ for r_ in json.load(open(REV351P, encoding='utf-8'))['native']['rows']}; RV = N351['relay']; HV = N351['haven']
M['main351'] = {'relay': RV, 'haven': HV}; M['arrivalBalance'] = RV['balanceBefore']
NAV_R = ['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6']                                   # 远望站 (Workbench298.inl:922-926)
CRs = lambda v: '%d CR' % v

for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'ra_build.py', 'measured': M, 'captures': {}, 'validation': {}, 'images': {}, 'hot': {}, 'e350': {}}
run = {}
for r in ('1080', '720'):
    L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
    sell, sold, rem = (L(os.path.join(P350[r], n + '.png')) for n in ('parts-sell', 'parts-sold', 'parts-remainder'))
    biz, risk, fac, pro, TR = L(BIZ[r]), L(RISK[r]), L(os.path.join(ORE[r], 'ore-factory.png')), L(os.path.join(ORE[r], 'ore-processing.png')), L(TREF[r])
    s = sold.shape[0] / 1080.0; H_, W_ = sold.shape[:2]
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in (
        ('parts-sell', os.path.join(P350[r], 'parts-sell.png')), ('parts-sold', os.path.join(P350[r], 'parts-sold.png')), ('parts-remainder', os.path.join(P350[r], 'parts-remainder.png')),
        ('parts-ledger', os.path.join(P350[r], 'parts-ledger.png')), ('relay-cockpit', BIZ[r]), ('relay-header', RISK[r]),
        ('ore-factory', os.path.join(ORE[r], 'ore-factory.png')), ('ore-processing', os.path.join(ORE[r], 'ore-processing.png')), ('c2-trade', TREF[r]))}
    px = lambda b: tuple(int(round(v * s)) for v in b)
    RX0, RX1, BOT, Y_C = px((1229, 0, 1888, 0))[0], px((1229, 0, 1888, 0))[2], int(round(1047 * s)), int(round(YC * s))
    # ---- right column clean plate (r3, as staging-main349r1); must equal the MAIN350 capture where that is empty
    RP = fac.copy(); erase_glyphs(RP, fac, px((1242, 118, 1874, 262))); cut = int(round(300 * s)); RP[cut:BOT, RX0:RX1] = pro[cut:BOT, RX0:RX1]
    a_, b_ = int(round(700 * s)), int(round(900 * s)); dmax = int(np.abs(RP[a_:b_, px((1232, 0, 0, 0))[0]:px((1885, 0, 0, 0))[0]] - sold[a_:b_, px((1232, 0, 0, 0))[0]:px((1885, 0, 0, 0))[0]]).max())
    run['%s: the r3 right-column plate equals MAIN350 parts-sold where it is empty (y 700-900, max %d levels)' % (r, dmax)] = dmax <= 3
    # ---- calibration on MAIN350 parts-sell (as staging-main349r1)
    am = amber_mask(sell); yy, _ = np.nonzero(am[int(150 * s):, :int(70 * s)]); yy2, xx2 = np.nonzero(am[int(900 * s):, int(1200 * s):])
    bb_ = (int(1200 * s) + xx2.min(), int(900 * s) + yy2.min(), int(1200 * s) + xx2.max(), int(900 * s) + yy2.max())
    edge = np.abs(sell - np.array(C['ActionEdge'], float)).max(axis=2) < 22; ec = np.nonzero(edge[bb_[3] + 2:int(1047 * s), int(1260 * s):int(1850 * s)].mean(axis=1) > 0.5)[0] + bb_[3] + 2
    ctop, cbot = int(ec.min()), int(ec.max()); bh_ = cbot - ctop + 1
    cal = {'navTop': int(150 * s) + int(yy.min()), 'navH': int(yy.max() - yy.min() + 1), 'buttonH': bh_, 'buttonBottom': cbot + 1, 'dy': calib(sell, s, '交易')}
    calT = dict(cal, dy=calib(TR, s, '交易')); VT = Canvas(TR.copy(), s, calT)
    y = stack_at(VT, 'right', [('line', '工程配件', 30, C['Text'])]); y = qty_row(VT, y, 4, True, False)
    y = stack_at(VT, 'right', [('row', '卖出', '4 U', False, C['Text']), ('row', '应收', '274 CR', True, C['Text']), ('row', '本批成本', '326 CR', True, C['Text']), ('row', '亏损', '-52 CR', True, C['Loss'])], y)
    edT = np.abs(TR - np.array(DISC_EDGE, float)).max(axis=2) < 22; xc = int(round(1700 * s)); rows_ = np.nonzero(edT[int(y * s):int((y + 80) * s), xc])[0] + int(y * s); bt = int(rows_.min()); bbm = int(rows_[rows_ > bt + 10 * s].min())
    od = fit(TR, s, (1256, bt / s + 4, 1500, bbm / s - 4), '收起比较港口 · 4 U', FN, thr=100)
    cd = {'gap': bt / s - y, 'h': (bbm + 1 - bt) / s, 'dx': (od['ox'] + od['bb'][0]) / s - col_x('right')[0], 'dcy': 0.0}
    pr = Canvas(TR.copy(), s, calT); disclosure(pr, 'right', y, '收起比较港口 · 4 U', cd); cd['dx'] -= (pr.ink['right:disc:收起比较港口 · 4 U'][0] - od['ink'][0]) / s
    cd['dcy'] = (od['ink'][1] - pr.ink['right:disc:收起比较港口 · 4 U'][1]) / s
    fits = {k_: fit(TR, s, w_, t_, FN, thr=100) for k_, (w_, t_) in {'h0': ((1244, 515, 1330, 550), '港口'), 'h1': ((1430, 515, 1560, 550), '应收 / CR'), 'h2': ((1658, 515, 1790, 550), '损益 / CR'),
                                                                   'r0': ((1244, 553, 1330, 588), '远望站'), 'r1': ((1244, 590, 1330, 625), '麦穗站'), 'foot': ((1244, 625, 1600, 660), '成本 326 CR · 直达估价，运费另计')}.items()}
    tg = {'font': fits['h0']['f'], 'ffont': fits['foot']['f'], 'cols': [fits['h0']['ox'], fits['h1']['ox'], fits['h2']['ox']], 'row0': fits['h0']['oy'] - (bbm + 1),
          'pitch': fits['r0']['oy'] - fits['h0']['oy'], 'footGap': fits['foot']['oy'] - fits['r1']['oy'] - (fits['r1']['oy'] - fits['r0']['oy'])}
    yt = stack_at(Canvas(sell.copy(), s, cal), 'right', [('line', '工程配件', 30, C['Text'])])
    def plate(cap): P_ = cap.copy(); P_[Y_C:BOT, RX0:RX1] = RP[Y_C:BOT, RX0:RX1]; return P_
    h3, r3, m3 = M['depart']['haven'], M['depart']['relay'], M['depart']['meadow']
    # ---- the kit must rebuild the MAIN350 quote and receipt pages (the two layouts the new frames use)
    V1 = Canvas(plate(rem), s, cal); y = qty_row(V1, yt, LEFT, True, False)
    y = stack_at(V1, 'right', [('row', '卖出', '%d U' % LEFT, False, C['Text']), ('row', '应收', CRs(h3[0]), True, C['Text']), ('row', '本批成本', CRs(COST), True, C['Text']), ('row', '亏损', CRs(h3[1]), True, C['Loss'])], y)
    yb = disclosure(V1, 'right', y, '收起比较港口 · %d U' % LEFT, cd)
    table(V1, yb, [('港口', '预估 / CR', '损益 / CR'), ('远望站', '约 %d' % r3[0], '约 %+d' % r3[1]), ('麦穗站', '约 %d' % m3[0], '约 %+d' % m3[1])], '直达估价，运费另计', tg)
    actions(V1, 'right', [('确认卖出 %d U' % LEFT, 'primary'), ('取消报价', 'action')]); action_edges(V1, sell, ('确认卖出 %d U' % LEFT, '取消报价'))
    dQ = compare(V1, rem, [t_ for t_ in V1.ink if not t_.startswith('qty:') or t_ == 'qty:amount'])
    run['%s: the kit rebuilds MAIN350 parts-remainder (3 U quote, 预估 table, footer without cost) within 2 px (worst %d)' % (r, worst(dQ))] = all(dQ.values()) and worst(dQ) <= 2
    V2 = Canvas(plate(sold), s, cal)
    y = stack_at(V2, 'right', [('line', '已成交', 24, C['Text']), ('row', '实收', CRs(S1['received']), True, C['Good']), ('row', '持货', '%d U' % LEFT, False, C['Text']), ('row', '剩余持货成本', CRs(COST), True, C['Text'])], yt)
    y = qty_row(V2, y, LEFT, True, True); yb = disclosure(V2, 'right', y, '收起比较港口 · %d U' % LEFT, cd)
    table(V2, yb, [('港口', '报价 / CR', '损益 / CR'), ('启明港', '%d' % h3[0], '%+d' % h3[1]), ('远望站', '约 %d' % r3[0], '约 %+d' % r3[1]), ('麦穗站', '约 %d' % m3[0], '约 %+d' % m3[1])], '直达估价，运费另计', tg)
    actions(V2, 'right', [('卖出', 'primary'), ('买入', 'action')]); action_edges(V2, sell, ('卖出', '买入'))
    dR = compare(V2, sold, [t_ for t_ in V2.ink if not t_.startswith('qty:') or t_ == 'qty:amount'])
    lim = 2 if r == '1080' else 3                       # 720: the receipt's rows under 实收 sit 2-3 px higher than the kit (row-height rounding); the new frames use other layouts
    run['%s: the kit rebuilds MAIN350 parts-sold (receipt, 报价 table with 启明港 row) within %d px (worst %d)' % (r, lim, worst(dR))] = all(dR.values()) and worst(dR) <= lim
    mq, ms = mid_probe(sell, s, cal, 4, S1['balance'] - S1['received']), mid_probe(sold, s, cal, LEFT, S1['balance'])
    dMq = compare(mq, sell, [t_ for t_ in mq.ink if t_.startswith('list:') or t_.startswith('mid:')]); dMs = compare(ms, sold, [t_ for t_ in ms.ink if t_.startswith('list:') or t_.startswith('mid:')])
    run['%s: the kit places the MAIN350 trade list and balance of both pages within 2 px (worst %d / %d)' % (r, worst(dMq), worst(dMs))] = all(dMq.values()) and all(dMs.values()) and max(worst(dMq), worst(dMs)) <= 2
    # ---- left header: the kit's 启明港 sits on the captured one; its 远望站 sits where the real 远望站 header is (risk, current UI)
    lp = Canvas(sold.copy(), s, cal); stack_at(lp, 'left', [('line', '启明港', 28, C['Text'])]); dH = compare(lp, sold, ['left:启明港'])
    lr = Canvas(risk.copy(), s, cal); stack_at(lr, 'left', [('line', '远望站', 28, C['Text'])]); dHr = compare(lr, risk, ['left:远望站'])
    run['%s: left header: kit 启明港 on MAIN350 within 2 px (%s), kit 远望站 on the real 远望站 header within 2 px (%s)' % (r, dH['left:启明港'], dHr['left:远望站'])] = (
        dH['left:启明港'] is not None and max(map(abs, dH['left:启明港'])) <= 2 and dHr['left:远望站'] is not None and max(map(abs, dHr['left:远望站'])) <= 2)
    bh = cal['navH'] / s; x0n, x1n = col_x('left'); NY = lambda k: cal['navTop'] / s + k * (bh + 6)
    rk = risk[int(round(NY(5) * s)):int(round((NY(5) + bh) * s)), int(round(x0n * s)):int(round(x1n * s))].mean(axis=2) > 120
    rk7 = risk[int(round(NY(6) * s)):int(round((NY(6) + bh) * s)), int(round(x0n * s)):int(round(x1n * s))].mean(axis=2) > 120
    run['%s: the real 远望站 list (risk, current UI) has a 6th row (补给) and nothing in a 7th (%d / %d bright px)' % (r, int(rk.sum()), int(rk7.sum()))] = rk.sum() > 20 and rk7.sum() == 0
    # ---- 远望站 plate
    PR = plate(sold); eb = []
    X0_, Y0_, X1_, Y1_ = lp.ink['left:启明港']; d_ = dH['left:启明港']; eb += erase_glyphs(PR, sold, (X0_ + d_[0] - 6, Y0_ + d_[1] - 6, X1_ + d_[2] + 7, Y1_ + d_[3] + 7))
    for k in (6, 7):                                                                                     # 船坞 7, 委托加工
        bx = (int(round(x0n * s)), int(round(NY(k) * s)), int(round(x1n * s)), int(round((NY(k) + bh) * s))); eb += erase_glyphs(PR, sold, bx)
        res_ = int((PR[bx[1]:bx[3], bx[0]:bx[2]].mean(axis=2) > 90).sum()); run['%s: nav row %d erased (%d bright px left)' % (r, k + 1, res_)] = res_ == 0
    mx0, mx1, my0, my1, fe = px((339, 0, 1213, 0))[0], px((339, 0, 1213, 0))[2], int(round(700 * s)), int(round(1045 * s)), int(round(40 * s))
    lit = int((biz[my0:my1, mx0:mx1].mean(axis=2) > 120).sum())
    run['%s: the 远望站 cockpit capture has no UI in the transplanted mid band (%d bright px)' % (r, lit)] = lit == 0
    ry0, ry1 = int(round(560 * s)), int(round(690 * s))                                                # both captures empty here: the panel tint offset
    off = (biz[ry0:ry1, mx0:mx1] - sold[ry0:ry1, mx0:mx1]).reshape(-1, 3).mean(axis=0); bizT = np.clip(biz - off, 0, 255)
    OUT.setdefault('tint', {})[r] = [round(float(v), 2) for v in off]
    run['%s: the 远望站 capture panel tint differs by a constant (%s RGB), removed from the transplanted band' % (r, [round(float(v), 1) for v in off])] = float(np.abs(off).max()) < 8
    t_ = ((np.arange(fe) + 1) / (fe + 1.0))[:, None, None]
    PR[my0:my0 + fe, mx0:mx1] = sold[my0:my0 + fe, mx0:mx1] * (1 - t_) + bizT[my0:my0 + fe, mx0:mx1] * t_; PR[my0 + fe:my1, mx0:mx1] = bizT[my0 + fe:my1, mx0:mx1]
    chk = float(np.abs(PR[ry0:ry1, mx0:mx1] - sold[ry0:ry1, mx0:mx1]).mean()); chk2 = float(np.abs((bizT - sold)[ry0:ry1, mx0:mx1].reshape(-1, 3).mean(axis=0)).max())
    run['%s: after the tint correction the band and the list area share one panel colour (mean channel offset %.2f)' % (r, chk2)] = chk2 < 0.5
    seam = float(np.abs(sold[my0 - 1, mx0:mx1] - PR[my0, mx0:mx1]).mean())
    run['%s: the transplanted 远望站 band joins the list area without a seam (%.2f, feathered %d px)' % (r, seam, fe)] = seam < 3
    for nm_, (x0r, y0r, x1r, y1r) in (('right edge', (1892, 110, 1920, 1040)), ('left panel', (40, 620, 320, 1040)), ('mid panel', (345, 560, 1210, 690))):
        d2 = np.abs(biz[px((0, y0r, 0, 0))[1]:px((0, y1r, 0, 0))[1], px((x0r, 0, 0, 0))[0]:px((x1r, 0, 0, 0))[0]] - sold[px((0, y0r, 0, 0))[1]:px((0, y1r, 0, 0))[1], px((x0r, 0, 0, 0))[0]:px((x1r, 0, 0, 0))[0]]).max(axis=2)
        OUT.setdefault('cockpit', {}).setdefault(r, {})[nm_] = {'mean': round(float(d2.mean()), 2), 'max': int(d2.max())}
    # the rest of the cockpit (screen edges, panel interiors) stays MAIN350: the same cockpit at 远望站 differs by these few levels only
    # ---- frames
    dyb, dxb = shift(dMq, 'mid:余额', 'mid:余额=')                                                      # 余额 at rest (parts-sell)
    lr_ = (RV['quote'], RV['profit']); Lc = lambda v: C['Loss'] if v < 0 else C['Good']
    FR = {
        'rv-arrive': {'rows': [('row', '持货', '%d U' % LEFT, False, C['Text'])], 'qty': (LEFT, LEFT > 1, True), 'qtyAfter': True, 'balance': RV['balanceBefore'],
                      'disc': ('收起比较港口 · %d U' % LEFT, [('港口', '报价 / CR', '损益 / CR'), ('启明港', '约 {blank}', '约 {blank}'), ('远望站', '%d' % lr_[0], '%+d' % lr_[1]), ('麦穗站', '约 {blank}', '约 {blank}')]),
                      'foot': '成本 %d CR · 直达估价，运费另计' % COST, 'actions': [('卖出', 'primary'), ('买入', 'action')]},
        'rv-quote': {'rows': [('row', '卖出', '%d U' % LEFT, False, C['Text']), ('row', '应收', CRs(RV['quote']), True, C['Text']), ('row', '本批成本', CRs(RV['cost']), True, C['Text']),
                              ('row', '亏损' if RV['profit'] < 0 else '预计收益', CRs(RV['profit']), True, Lc(RV['profit']))], 'balance': RV['balanceBefore'],
                     'qty': (LEFT, LEFT > 1, False), 'disc': ('收起比较港口 · %d U' % LEFT, [('港口', '预估 / CR', '损益 / CR'), ('启明港', '约 {blank}', '约 {blank}'), ('麦穗站', '约 {blank}', '约 {blank}')]),
                     'foot': '直达估价，运费另计', 'actions': [('确认卖出 %d U' % LEFT, 'primary'), ('取消报价', 'action')]},
        'rv-sold': {'rows': [('line', '已成交', 24, C['Text']), ('row', '实收', CRs(RV['proceeds']), True, C['Good']), ('row', '持货', '0 U', False, C['Text'])],
                    'qty': (LEFT, LEFT > 1, True), 'qtyAfter': True, 'balance': RV['balanceAfter'], 'list': '0 U', 'disc': None,
                    'actions': [('买入', 'primary'), ('卖出', 'disabled')]},
    }
    for key, st in FR.items():
        cv = Canvas(PR.copy(), s, cal); ebx = list(eb)
        stack_at(cv, 'left', [('line', '远望站', 28, C['Text'])])
        cv.text('余额', 'Medium', 18, C['Secondary'], col_x('mid')[0] + dMq['mid:余额'][0] / s, balance_cy(s) + dyb, tag='mid:余额')
        value_cell(cv, CRs(st['balance']), True, C['Text'], col_x('mid')[1] + dxb, balance_cy(s) + dyb, 'mid:余额=')
        if st.get('list'):                                                                              # the list row of 工程配件 after the sale
            X0l, Y0l, X1l, Y1l = ms.ink['list:parts=']; d_ = dMs['list:parts=']; ebx += erase_glyphs(cv.A, sold, (X0l + d_[0] - 6, Y0l + d_[1] - 6, X1l + d_[2] + 7, Y1l + d_[3] + 7))
            dyl, dxl = shift(dMs, 'list:parts', 'list:parts='); value_cell(cv, st['list'], True, C['Text'], col_x('mid')[1] - 14 + dxl, ms.rowcy['list:parts='] + dyl, 'list:parts=')
        if st.get('qtyAfter'): y = stack_at(cv, 'right', st['rows'], yt); y = qty_row(cv, y, *st['qty'])        # idle / receipt: rows, then the amount row
        else: y = qty_row(cv, yt, *st['qty']); y = stack_at(cv, 'right', st['rows'], y)                       # quote: the amount row first
        if st['disc']: cap_, rows_ = st['disc']; yb = disclosure(cv, 'right', y, cap_, cd); table(cv, yb, rows_, st['foot'], tg)
        actions(cv, 'right', st['actions']); action_edges(cv, sell, [a for a, k in st['actions'] if k != 'disabled'][:1] if key == 'rv-sold' else [a for a, _ in st['actions']])
        name = '%s-%s.png' % (key, r); dst = os.path.join(W, 'player', name); cv.save(dst)
        img = np.asarray(Image.open(dst).convert('RGB')).astype(int)
        same = (np.abs(img - sold.astype(int)).max(axis=2) == 0)
        band = np.zeros(same.shape, bool); band[my0 + fe:my1, mx0:mx1] = True; same |= band & (np.abs(img - np.round(bizT)).max(axis=2) <= 1)   # tint-corrected 远望站 band
        allowed = np.zeros(same.shape, bool); allowed[Y_C:BOT, RX0:RX1] = True; allowed[my0:my0 + fe, mx0:mx1] = True     # right column plate, feathered rows
        for X0b, Y0b, X1b, Y1b in ebx + cv.boxes: allowed[Y0b:Y1b, X0b:X1b] = True
        for tb, (X0b, Y0b, X1b, Y1b) in cv.ink.items(): allowed[Y0b - 3:Y1b + 4, X0b - 3:X1b + 4] = True
        bad = int((~same & ~allowed).sum())
        run['%s: every pixel is MAIN350 parts-sold, the tint-corrected 远望站 cockpit band, or an edited control (%d other)' % (name, bad)] = bad == 0
        lo_, hi_ = int(round(col_x('right')[0] * s)) - 2, int(round(col_x('right')[1] * s)) + 2
        run['%s: the right column text stays in its column' % name] = all(lo_ <= b[0] and b[2] <= hi_ for t2, b in cv.ink.items() if t2.startswith('right:') or t2.startswith('tbl:'))
        prim = [a for a, k in st['actions'] if k == 'primary']
        run['%s: one primary action %s' % (name, prim[0])] = amber_mask(img[cv.buttons[prim[0]][1]:cv.buttons[prim[0]][3], cv.buttons[prim[0]][0]:cv.buttons[prim[0]][2]]).mean() > 0.6
        top_ = min(cv.buttons[a][1] for a, _ in st['actions'])
        run['%s: the content ends above the actions' % name] = max(b[3] for t2, b in cv.ink.items() if t2.startswith('right:') or t2.startswith('tbl:') or t2.startswith('qty:')) < top_ - 16 * s
        OUT['images'][name] = {'base': OUT['captures'][r]['parts-sold'], 'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        hot = dict(cv.buttons)
        for k_i, cap in enumerate(NAV_R):
            hot['nav:' + cap.split()[0]] = [int(round((x0n - 1) * s)), int(round(NY(k_i) * s)), int(round((x1n + 1) * s)), int(round((NY(k_i) + bh) * s))]
        OUT['hot'].setdefault(r, {})[key] = hot
    # 航行 F1 tab (identical on every F2 frame of this client): hot area around its caption
    tb = sold[int(24 * s):int(72 * s), int(36 * s):int(158 * s)].mean(axis=2) > 120; ty, tx = np.nonzero(tb)
    OUT['hot'][r]['tab:航行'] = [int(36 * s) + int(tx.min()) - int(10 * s), int(24 * s), int(36 * s) + int(tx.max()) + int(10 * s), int(71 * s)]
    OUT['validation'][r] = {'cal': cal, 'disclosure': cd, 'partsRemainder': dQ, 'partsSold': dR, 'midSell': dMq, 'midSold': dMs, 'headerMAIN350': dH, 'headerRelay': dHr}
    # ---- E350-01: staging-main349r1 against the MAIN350 Shipping captures of the same three states
    e = {}; R1J = json.load(open(os.path.join(R1, 'data', 'partial-sale-r1.json'), encoding='utf-8'))
    class Ink: pass
    for mine, real in (('ps-quote', 'parts-sell'), ('ps-sold', 'parts-sold'), ('ps-rest', 'parts-remainder')):
        B_ = L(os.path.join(P350[r], real + '.png')); ob = Ink(); ob.ink = {k_: tuple(v_) for k_, v_ in R1J['images']['%s-%s.png' % (mine, r)]['ink'].items()}
        tags = [t2 for t2 in ob.ink if (not t2.startswith('qty:') or t2 == 'qty:amount')]
        dd = compare(ob, B_, tags); miss = [t2 for t2 in tags if dd[t2] is None]
        e[mine] = {'real': real, 'strings': len(tags), 'missing': miss, 'worst': worst({k_: v_ for k_, v_ in dd.items() if v_}),
                   'over2': {k_: v_ for k_, v_ in dd.items() if v_ and max(map(abs, v_)) > 2}, 'texts': R1J['images']['%s-%s.png' % (mine, r)]['texts']}
    tq = e['ps-rest']; nb = B_[int(20 * s):int(100 * s), int(700 * s):int(1220 * s)].mean(axis=2) > 120
    e['ps-rest']['realNotice'] = '卖出1 U 工程配件 · 54 CR (parts-remainder only; staging-main349r1 ps-rest has none)' if nb.sum() > 200 * s * s else None
    OUT['e350'][r] = e
    run['%s: every string of staging-main349r1 lands on the same string in the MAIN350 captures (worst %s px; ps-sold %s)' % (r, {k: v['worst'] for k, v in e.items()}, list(e['ps-sold']['over2']))] = (
        all(not v['missing'] for v in e.values()) and e['ps-quote']['worst'] <= 2 and e['ps-rest']['worst'] <= 2 and e['ps-sold']['worst'] <= (2 if r == '1080' else 3))
    run['%s: the one visible difference is the notice the game shows over the 3 U quote (「卖出1 U 工程配件 · 54 CR」)' % r] = e['ps-rest']['realNotice'] is not None
for key in FR:
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
a1, q1, z1 = (OUT['images']['%s-1080.png' % k]['texts'] for k in ('rv-arrive', 'rv-quote', 'rv-sold'))
run['rv-arrive: 远望站, 持货 3 U, amount 3 U, 报价 table: 远望站 264 -342 (no 约), 启明港 / 麦穗站 约 blank, cost 606 only in the footer, balance 3609'] = (
    a1.get('left:远望站') == '远望站' and a1.get('right:持货=') == '3 U' and a1.get('qty:amount') == '3 U' and a1.get('tbl:0:1') == '报价 / CR'
    and (a1.get('tbl:1:0'), a1.get('tbl:2:0'), a1.get('tbl:3:0')) == ('启明港', '远望站', '麦穗站') and (a1.get('tbl:2:1'), a1.get('tbl:2:2')) == ('264', '-342')
    and a1.get('tbl:1:1') == '约 ____' and a1.get('tbl:3:1') == '约 ____' and a1.get('tbl:foot') == '成本 606 CR · 直达估价，运费另计'
    and sum('606' in t_ for t_ in a1.values()) == 1 and a1.get('mid:余额=') == '3609 CR')
run['rv-quote: 卖出 3 U = amount row, 应收 264, 本批成本 606 once, 亏损 -342, 预估 table without 远望站, footer without cost, balance 3609'] = (
    q1.get('right:卖出=') == '3 U' == q1.get('qty:amount') and q1.get('right:应收=') == '264 CR' and q1.get('right:亏损=') == '-342 CR' and q1.get('right:本批成本=') == '606 CR'
    and sum('606' in t_ for t_ in q1.values()) == 1 and q1.get('tbl:0:1') == '预估 / CR' and (q1.get('tbl:1:0'), q1.get('tbl:2:0')) == ('启明港', '麦穗站')
    and not any(v_ == '远望站' for k_, v_ in q1.items() if k_.startswith('tbl:')) and q1.get('tbl:foot') == '直达估价，运费另计' and q1.get('mid:余额=') == '3609 CR')
run['rv-sold: 已成交, 实收 264, 持货 0 U, no cost row and no 比较港口, 买入 primary / 卖出 disabled, list 0 U, balance 3873'] = (
    z1.get('right:已成交') == '已成交' and z1.get('right:实收=') == '264 CR' and z1.get('right:持货=') == '0 U' and not any('606' in t_ for t_ in z1.values())
    and not any(k_.startswith('tbl:') or 'disc' in k_ for k_ in z1) and z1.get('btn:买入') == '买入' and z1.get('btn:卖出') == '卖出'
    and z1.get('list:parts=') == '0 U' and z1.get('mid:余额=') == '3873 CR')
run['measured: start (MAIN350) 54 / 3609 / 3 U at 606; 远望站 cycle 7 (MAIN351) forecast = quote = proceeds 264, -342, 3609 -> 3873; 启明 156, 3765'] = (
    S1['received'] == 54 and S1['balance'] == 3609 and LEFT == 3 and COST == 606 and (h3, r3, m3) == ((156, -450), (264, -342), (352, -254))
    and RV['forecast'] == RV['quote'] == RV['proceeds'] == 264 and RV['profit'] == RV['proceeds'] - RV['cost'] == -342 and RV['cost'] == COST
    and RV['balanceBefore'] == S1['balance'] and RV['balanceAfter'] == RV['balanceBefore'] + RV['proceeds'] == 3873 and RV['cycle'] == 7
    and HV['quote'] == 156 and HV['balanceAfter'] == 3765)
TX = [t_ for v_ in OUT['images'].values() for t_ in v_['texts'].values()]
run['no 远望站 frame shows a departure estimate: 264 only as the 远望站 quote, never 「约 264」; no 156 / 352 / 254 / 450'] = (
    not any('约 264' in t_ or '约 352' in t_ for t_ in TX) and not any(n_ in t_ for t_ in TX for n_ in ('352', '156', '254', '450')))
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for t_ in TX for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'relay-arrival.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'ra-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RA checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
for r in ('1080', '720'):
    v_ = OUT['validation'][r]; print(r, 'rem', {k: d for k, d in v_['partsRemainder'].items() if d and max(map(abs, d)) > 1}, 'sold', {k: d for k, d in v_['partsSold'].items() if d and max(map(abs, d)) > 1})
    print(r, 'e350', OUT['e350'][r])
