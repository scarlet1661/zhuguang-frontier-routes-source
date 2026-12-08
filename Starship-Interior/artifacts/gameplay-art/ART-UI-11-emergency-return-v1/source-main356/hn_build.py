# ART-UI-11 MAIN356 · 启明港：结算数据回填、两处阻断修正、结算后选择下一单 (Claude, 2026-11-05). Every frame unannotated, 720p / 1080p.
# Data: Codex MAIN356 native continuation (Evidence/Orders356/native/235050-225808/native.json, verified.json passed, CPU only):
#   unload-start  notice 「结算 +910 CR · 卸货中」, credits already 4871 (settlement saved before the cart moves), 还要卸 8 U · 1 个货位
#   unload-complete  装卸 / 已归位 / 已入库 8 U, 查看新订单 enabled - NO notice (the cart's return is not another credit)
#   ledger  最近结算 · 委托净收 910 · 售货损益 -402 · 维修支出 0 · 已实现 508 · 展开BR-003 结算单 · 期间净变动 508 · 当前余额 4871 · 在船成本 0
#   f2-default-yard  F2 opens 船坞 for this damaged ship (E356-01); the ledger is one click away (账本 5).
# Fixes against staging-main355 (frozen): hv-unloaded and hv-ledger lose the 「交付完成 · +____ CR」 notice they never show; the notice
#   area takes the 麦穗 F2 capture's top band (same bay, measured: ring and the visible 航道 sign equal within a few levels).
# Next order at 启明港 (Orders299 + catalog + the settled test save, read only): local = fixed origin 启明港 or open origin; sort =
#   acceptable fixed-origin first. 精密仪器转运 (-> 远望站), 青禾地表补给 (-> 青禾地表港), 石脊矿场备件补给 (-> 石脊矿港) | 边境补给, 工程物资,
#   医疗专送, 整批冷链 | 温室循环泵补给 (地区补给需求已满足 -> not acceptable, last). 查看新订单 clears the preview: the first row is selected.
#   Values (units, tier, risk, reward, fee, net) wait for the engineering data; open destinations wait too.
# Usage: python hn_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
K11 = sys.argv[3]
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs, render
FNH = {w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}; FNB = {'Barlow': BARLOW}
ORE = {'1080': '20261104-144359-playable273-ore1080-fd4ded2d', '720': '20261104-144456-playable273-ore720-e03f7cb5'}
PORTKIT = {'1080': '20261104-130621-playable273-portkit1080-b1f50c08', '720': '20261104-130711-playable273-portkit720-500de6cb'}
OFFERS = {'1080': '20261104-140850-playable273-offers1080-46fd35d3', '720': '20261104-140942-playable273-offers720-e72cb9c8'}
EVM = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Meadow353', 'shipping')
NATIVE = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Orders356', 'native', '235050-225808', 'native.json')
S355 = os.path.join(K11, 'staging-main355', 'player')
HV_LOCAL = [('精密仪器转运', 'precision'), ('青禾地表补给', 'surface_supply'), ('石脊矿场备件补给', 'mine_supply'), ('边境补给', 'relief'),
            ('工程物资', 'bulk'), ('医疗专送', 'medical'), ('整批冷链', 'cold_bulk'), ('温室循环泵补给', 'greenhouse')]
DETAIL = {'precision': {'name': '精密仪器转运', 'dest': '远望站', 'store': '常温'}, 'mine_supply': {'name': '石脊矿场备件补给', 'dest': '石脊矿港', 'store': '常温'}}
NAV8 = ['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6', '船坞    7', '委托加工']
MUTED = np.array(C['Muted'], float)


def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)
def amber_mask(A):
    A = np.asarray(A, float); return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)
def blank_line(A, x0, x1, base): A[int(base) - 1:int(base) + 1, int(round(x0)):int(round(x1))] = MUTED
def dilate(m, n):
    for _ in range(n):
        e = m.copy(); e[1:] |= m[:-1]; e[:-1] |= m[1:]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]; m = e
    return m


# ---- the native numbers this build writes (read, not typed)
NV = json.load(open(NATIVE, encoding='utf-8')); ST = {s_['name']: s_ for s_ in NV['states']}
def texts(name): return [t for t in ST[name]['texts'] if t]
assert NV['passed'] and NV['finalState']['receipt']['net'] == 910 and NV['finalState']['credits'] == 4871
assert '结算 +910 CR · 卸货中' in texts('unload-start') and '还要卸 8 U  ·  1 个货位' in texts('unload-start')
assert not any('交付完成' in t or '结算 +' in t for t in texts('unload-complete') + texts('ledger')), 'a notice after the cart returned'
assert ST['f2-default-yard']['dockSection'] == 'yard'
LEDGER = texts('ledger')
LV = {lab: LEDGER[LEDGER.index(lab) + 1] for lab in ('委托净收', '售货损益', '维修支出', '已实现', '期间净变动', '当前余额', '当前在船成本')}   # label, then its value
assert LV == {'委托净收': '910 CR', '售货损益': '-402 CR', '维修支出': '0 CR', '已实现': '508 CR', '期间净变动': '508 CR', '当前余额': '4871 CR', '当前在船成本': '0 CR'}, LV
assert '展开BR-003 结算单' in LEDGER and '最近结算' in LEDGER

for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'hn_build.py', 'native': {'path': os.path.relpath(NATIVE, ROOT).replace('\\', '/'), 'sha256': sha(NATIVE), 'ledger': LV,
       'unloadStart': '结算 +910 CR · 卸货中', 'unloadComplete': 'no notice', 'f2': 'yard'}, 'captures': {}, 'fits': {}, 'images': {}, 'hot': {}}
run = {}
for r in ('1080', '720'):
    L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
    CAP = {'ore-unloading': os.path.join(EV, ORE[r], 'ore-unloading.png'), 'ore-ledger': os.path.join(EV, ORE[r], 'ore-ledger.png'),
           'return-stopover-order': os.path.join(EV, PORTKIT[r], 'return-stopover-order.png'), 'mine-offer': os.path.join(EV, OFFERS[r], 'mine-offer.png'),
           'md-quote': os.path.join(EVM, r, 'md-quote.png'), 'hv-unloaded(355)': os.path.join(S355, 'hv-unloaded-%s.png' % r),
           'hv-unloading(355)': os.path.join(S355, 'hv-unloading-%s.png' % r)}
    un = L(CAP['ore-unloading']); lg = L(CAP['ore-ledger']); rs = L(CAP['return-stopover-order']); mo = L(CAP['mine-offer']); md = L(CAP['md-quote'])
    s = un.shape[0] / 1080.0; HS, WS = un.shape[0], un.shape[1]
    px = lambda b: tuple(int(round(v * s)) for v in b)
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in CAP.items()}
    # ---- the notice band without a notice: the 麦穗 F2 capture (same bay, same camera)
    TB = px((780, 24, 1142, 108)); RING = px((768, 14, 1154, 116))
    def ringdiff(img):
        m = np.ones(img.shape[:2], bool); m[TB[1]:TB[3], TB[0]:TB[2]] = False; R_ = (slice(RING[1], RING[3]), slice(RING[0], RING[2]))
        return float(np.abs(img[R_] - md[R_])[m[R_]].mean())
    for nm, img in (('ore-unloading', un), ('ore-ledger', lg), ('return-stopover-order', rs)):
        rd = ringdiff(img); run['%s: 麦穗 notice band matches the 启明港 %s around it (ring |d| %.2f)' % (r, nm, rd)] = rd < 3.0
    sg = px((880, 82, 1040, 97)); sgd = float(np.abs(rs[sg[1]:sg[3], sg[0]:sg[2]] - md[sg[1]:sg[3], sg[0]:sg[2]]).mean())
    run['%s: the 航道 sign below the 启明港 notice equals the 麦穗 one (|d| %.2f)' % (r, sgd)] = sgd < 4.0
    def clear_notice(A): A[TB[1]:TB[3], TB[0]:TB[2]] = md[TB[1]:TB[3], TB[0]:TB[2]]
    F = {}
    def F_(key, img, win, text, faces=FNH, dark=False, thr=100):
        F[key] = fit(img, s, win, text, faces, dark=dark, thr=thr); return F[key]
    SET1 = {'1080': ((834, 40, 1040, 70), '结算 +1827 CR · 卸', '结算 +910 CR · 卸'), '720': ((843, 40, 1026, 66), '结算 +1827 CR ·', '结算 +910 CR ·')}[r]
    F_('settle1', un, SET1[0], SET1[1])
    for key, win, text in (('委托净收', (1080, 186, 1200, 228), '1827 CR'), ('售货损益', (1120, 242, 1200, 284), '0 CR'), ('维修支出', (1110, 298, 1200, 340), '0 CR'),
                           ('已实现', (1080, 354, 1200, 396), '1827 CR'), ('期间净变动', (1750, 186, 1870, 228), '1827 CR'), ('当前余额', (1740, 242, 1870, 284), '4363 CR'),
                           ('当前在船成本', (1790, 298, 1870, 340), '0 CR')):
        F_(key, lg, win, text, FNB)
    F_('brs', lg, (366, 412, 575, 442), '收起BR-002 结算单', thr=120)
    # the 委托 page layout (石脊 委托 capture, as staging-main354 / 354r1)
    F_('title', mo, (352, 120, 450, 175), '委托'); F_('hdr', mo, (352, 238, 470, 272), '可选委托'); F_('hdrv', mo, (990, 236, 1200, 274), '货量 / 上限 CR')
    for k, (nm, y0) in enumerate(zip(['石脊矿料外运', '边境补给', '工程物资', '医疗专送', '整批冷链'], [292, 350, 408, 466, 524])): F_('row%d' % k, mo, (400, y0, 580, y0 + 36), nm)
    F_('val0', mo, (1010, 290, 1192, 330), '12 U     1827', FNB); F_('dtitle', mo, (1240, 120, 1500, 175), '石脊矿料外运')
    for key, win, text in (('l去向', (1240, 184, 1310, 216), '去向'), ('v去向', (1760, 180, 1870, 220), '启明港'), ('l货量', (1240, 232, 1310, 264), '货量'),
                           ('v货量', (1790, 228, 1870, 268), '12 U'), ('l储运', (1240, 280, 1310, 312), '储运'), ('v储运', (1795, 278, 1870, 314), '常温'),
                           ('l航线风险', (1240, 328, 1360, 361), '航线风险'), ('l报酬', (1240, 416, 1310, 448), '报酬'), ('l服务费', (1240, 472, 1335, 504), '服务费'),
                           ('l净收入上限', (1240, 528, 1385, 560), '净收入上限')):
        F_(key, mo, win, text)
    for key, win, text in (('v报酬', (1740, 412, 1870, 455), '1897 CR'), ('v服务费', (1755, 468, 1870, 510), '-70 CR'), ('v净收入上限', (1740, 524, 1870, 566), '1827 CR')):
        F_(key, mo, win, text, FNB)
    F_('btn', mo, (1255, 980, 1380, 1018), '接取委托', dark=True)
    F_('rs_name', rs, (352, 178, 640, 216), '青禾至石脊食品直运'); F_('rs_l净收入上限', rs, (1240, 528, 1385, 560), '净收入上限'); F_('rs_status', rs, (1240, 574, 1560, 612), '货物仍在船上，未交付')
    worst = max(v['res'] for v in F.values())
    run['%s: %d strings of the native captures fitted (worst residual %.2f)' % (r, len(F), worst)] = worst < 4.0
    # boxes from the 石脊 委托 capture
    ch = (np.abs(mo - np.array(C['Chosen'], float)).max(axis=2) < 6); rows_c = np.nonzero(ch[px((0, 270, 0, 0))[1]:px((0, 345, 0, 0))[1], px((800, 0, 0, 0))[0]])[0] + px((0, 270, 0, 0))[1]
    selT, selB = int(rows_c.min()), int(rows_c.max()) + 1
    am = amber(mo); bar = np.nonzero(am[selT + 2, px((350, 0, 0, 0))[0]:px((380, 0, 0, 0))[0]])[0] + px((350, 0, 0, 0))[0]
    TAB = px((352, 172, 630, 228)); colp = am[px((0, 900, 0, 0))[1]:, px((1600, 0, 0, 0))[0]]; brows = np.nonzero(colp)[0] + px((0, 900, 0, 0))[1]
    BTN = (px((1249, 0, 0, 0))[0], int(brows.min()), px((1867, 0, 0, 0))[0], int(brows.max()) + 1)
    bi = mo[BTN[1] + 2:BTN[3] - 2, BTN[0] + 2:BTN[2] - 2]; gm = dilate(bi.mean(axis=2) < 120, 2); amb = np.median(bi[~gm], axis=0)
    PRIM = mo[BTN[1]:BTN[3], BTN[0]:BTN[2]].copy(); PRIM[2:-2, 2:-2][gm] = amb
    TAB2, TAB3 = list(px((166, 25, 292, 70))), list(px((299, 25, 425, 70)))
    # 启明港 nav (8 rows) measured on the 在途委托 capture, where 委托 (row 2) is selected
    amr_ = amber_mask(rs); yy_, _ = np.nonzero(amr_[int(150 * s):, :int(70 * s)]); r1t = int(150 * s) + int(yy_.min()); navH = int(yy_.max() - yy_.min() + 1)
    bh = navH / s; x0n, x1n = col_x('left'); navTop = r1t - (navH + 6 * s)
    navhot = {('nav:' + c.split()[0]): [int(round((x0n - 1) * s)), int(round(navTop + i * (bh + 6) * s)), int(round((x1n + 1) * s)), int(round(navTop + (i * (bh + 6) + bh) * s))]
              for i, c in enumerate(NAV8)}
    hot = {}; IM = {}; txtbag = {}
    def save(cv, key, h):
        name = '%s-%s.png' % (key, r); cv.save(os.path.join(W, 'player', name)); hot[key] = h
        OUT['images'][name] = {'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        IM[key] = np.asarray(Image.open(os.path.join(W, 'player', name)).convert('RGB')).astype(float)
    def relabel(cv, key, f, text, col=None):
        e = f['ex']; erase_glyphs(cv.A, cv.A.copy(), (e[0], e[1], e[2], e[3])); cv.ink[key] = put(cv.A, text, f['f'], f['col'] if col is None else col, f['ox'], f['oy']); cv.txt[key] = text

    # ================================================================ hv-unloading: staging-main355 frame, the notice amount filled (910)
    u355 = L(CAP['hv-unloading(355)']); cv = Canvas(u355, s, {})
    f = F['settle1']; e = f['ex']; erase_glyphs(cv.A, cv.A.copy(), (e[0], e[1], e[2], e[3]))
    cv.ink['notice'] = put(cv.A, SET1[2], f['f'], f['col'], f['ox'], f['oy']); cv.txt['notice'] = '结算 +910 CR · 卸货中'
    cv.txt.update({'t_unl': '本次卸货', 't_phase': '空车取货', 't_left': '还要卸 8 U  ·  1 个货位', 'row1': '●   货位 1     8 U', 'bay1': '8 / 8 U', 'bay2': '0 / 8 U', 'bay4': '0 / 8 U',
                   'onboard': '在船   8 / 24 U', 'recv': '收货区 0 U', 'home': '归位点', 'btns': '查看新订单 / 启航   C (waiting)'})
    save(cv, 'hv-unloading', {'act:depart': [BTN[0], BTN[1], BTN[2], BTN[3]]})
    d = np.abs(IM['hv-unloading'] - u355).max(axis=2) > 0; yy, xx = np.nonzero(d)
    run['%s hv-unloading: only the notice line differs from staging-main355 (box %s)' % (r, (xx.min(), yy.min(), xx.max(), yy.max()))] = xx.min() >= e[0] and xx.max() < e[2] + 2 and yy.min() >= e[1] and yy.max() < e[3] + 2
    # ---- the bench toast (as staging-main355 hv_build: notice brush 9-sliced from ore-arrived, 86 % fill, Style(20), bottom 146)
    ar = L(os.path.join(EV, ORE[r], 'ore-arrived.png')); lum = ar.mean(axis=2); ym = px((0, 55, 0, 0))[1]; row = lum[ym]
    xl = next(x for x in range(px((770, 0, 0, 0))[0], px((815, 0, 0, 0))[0]) if row[x] > row[x - 1] + 8)
    xr = next(x for x in range(px((1150, 0, 0, 0))[0], px((1105, 0, 0, 0))[0], -1) if row[x] > row[x + 1] + 8)
    colm = lum[:, xl + px((8, 0, 0, 0))[0]]
    yt = next(y for y in range(px((0, 20, 0, 0))[1], px((0, 45, 0, 0))[1]) if colm[y] > colm[y - 1] + 8)
    yb = next(y for y in range(px((0, 95, 0, 0))[1], px((0, 62, 0, 0))[1], -1) if colm[y] > colm[y + 1] + 8)
    SRC = ar[yt:yb + 1, xl:xr + 1].copy(); bgS = ar[yt - px((0, 8, 0, 0))[1]:yt - 1, xl:xr + 1].reshape(-1, 3).mean(axis=0); ALPHA = 0.86
    cE = max(2, int(round(8 * s))); fillc = cE + int(round(4 * s)); fillr = SRC.shape[0] // 2
    nf = fit(ar, s, (832, 40, 1040, 70), '已停靠 · 可卸货结算', FNH); TF = {'f': font('Medium', 20, s), 'col': nf['col']}
    def toast(cv, text):
        A = cv.A; ff = TF['f']; a2, d2 = ff.getmetrics(); tw = ff.getlength(text); pad = 12 * s
        Wt = int(round(tw + 2 * pad)); Ht = int(round(a2 + d2 + 2 * pad)); y1 = HS - int(round(146 * s)); y0 = y1 - Ht; x0 = int(round(WS / 2 - Wt / 2)); hs, ws = SRC.shape[:2]
        rmap = np.array([i if i < cE else hs - (Ht - i) if i >= Ht - cE else fillr for i in range(Ht)]); cmap = np.array([j if j < cE else ws - (Wt - j) if j >= Wt - cE else fillc for j in range(Wt)])
        S_ = SRC[rmap][:, cmap]; T_ = A[y0:y0 + Ht, x0:x0 + Wt]; clear = np.abs(S_ - bgS).max(axis=2) < 4
        out = S_ + (1 - ALPHA) * (T_ - bgS); out[clear] = T_[clear]; A[y0:y0 + Ht, x0:x0 + Wt] = out
        cv.ink['toast'] = put(A, text, ff, TF['col'], x0 + pad, y0 + pad); cv.txt['toast'] = text; return (x0, y0, x0 + Wt, y0 + Ht)
    cv = Canvas(IM['hv-unloading'], s, {}); cv.txt.update(OUT['images']['hv-unloading-%s.png' % r]['texts']); tb = toast(cv, '还要卸 8 U。')
    save(cv, 'hv-unloading-why', {'act:depart': [BTN[0], BTN[1], BTN[2], BTN[3]]})
    d = np.abs(IM['hv-unloading-why'] - IM['hv-unloading']).max(axis=2) > 0; yy, xx = np.nonzero(d)
    run['%s hv-unloading-why: only the toast box differs, %d px above the edge' % (r, HS - tb[3])] = xx.min() >= tb[0] and xx.max() < tb[2] and yy.min() >= tb[1] and yy.max() < tb[3] and HS - tb[3] == int(round(146 * s))
    # ================================================================ hv-unloaded: staging-main355 frame without the notice (E: the cart's return is no credit)
    u5 = L(CAP['hv-unloaded(355)']); cv = Canvas(u5, s, {}); nb = px((760, 0, 1160, 110)); cv.A[nb[1]:nb[3], nb[0]:nb[2]] = un[nb[1]:nb[3], nb[0]:nb[2]]; clear_notice(cv.A)
    cv.txt.update({'notice': '', 't_unl': '装卸', 't_phase': '已归位', 't_left': '已入库 8 U', 'row1': '✓   货位 1     8 U', 'bay1': '0 / 8 U', 'bay2': '0 / 8 U', 'bay4': '0 / 8 U',
                   'recv': '收货区 8 U', 'ticks': '8', 'home': '已归位', 'onboard': '在船   0 / 24 U', 'btn_next': '查看新订单', 'btn_depart': '启航   C'})
    eb = un[:, px((1600, 0, 0, 0))[0]].mean(axis=1) > 38; ys_ = list(np.nonzero(eb[px((0, 900, 0, 0))[1]:px((0, 1035, 0, 0))[1]])[0] + px((0, 900, 0, 0))[1])
    BNEXT = [BTN[0], int(ys_[0]), BTN[2], int(ys_[1]) + 1]
    save(cv, 'hv-unloaded', {'act:next': BNEXT, 'act:depart': [BTN[0], BTN[1], BTN[2], BTN[3]], 'tab:F2': TAB2})
    d = np.abs(IM['hv-unloaded'] - u5).max(axis=2) > 0; yy, xx = np.nonzero(d)
    run['%s hv-unloaded: only the notice band changed against staging-main355 (box %s)' % (r, (xx.min(), yy.min(), xx.max(), yy.max()))] = xx.min() >= nb[0] and xx.max() < nb[2] and yy.max() < nb[3]
    lit = int((IM['hv-unloaded'][px((0, 36, 0, 0))[1]:px((0, 72, 0, 0))[1], px((800, 0, 0, 0))[0]:px((1120, 0, 0, 0))[0]].mean(axis=2) > 150).sum())
    run['%s hv-unloaded: no notice text left (%d bright px)' % (r, lit)] = lit < 120 * s
    # ================================================================ hv-ledger: native 启明港 ledger, no notice, the MAIN356 values
    cv = Canvas(lg, s, {}); A = cv.A; clear_notice(A)
    for key in ('委托净收', '售货损益', '维修支出', '已实现', '期间净变动', '当前余额', '当前在船成本'):
        g = F[key]; e = g['ex']; erase_glyphs(A, A.copy(), e); right = g['ox'] + g['f'].getlength(g['text']); val = LV[key]
        col = C['Loss'] if val.startswith('-') else g['col']
        cv.ink[key] = put(A, val, g['f'], col, right - g['f'].getlength(val), g['oy']); cv.txt[key] = val
    relabel(cv, 'brs', F['brs'], '展开BR-003 结算单'); erase_glyphs(A, A.copy(), px((352, 452, 700, 512)))
    cv.txt.update({'caption': '最近结算', 'cash': '现金', 'hist': '展开历史流水', 'notice': ''})
    save(cv, 'hv-ledger', {'tab:F3': TAB3, **{k: v for k, v in navhot.items()}, 'sp': list(px((337, 240, 1216, 290))), 'hist': list(px((1249, 349, 1866, 392))), 'brs': list(px((358, 405, 1195, 448)))})
    LG = IM['hv-ledger']
    run['%s hv-ledger: 售货损益 drawn in the loss colour' % r] = (np.abs(LG[cv.ink['售货损益'][1]:cv.ink['售货损益'][3], cv.ink['售货损益'][0]:cv.ink['售货损益'][2]] - np.array(C['Loss'], float)).max(axis=2) < 30).sum() > 20 * s
    # ================================================================ 启明港 委托 (browsing) and 本趟委托 (accepted) on the 在途委托 capture
    # 启明港 F2 plates on the native 在途委托 capture (委托 selected in the 8-row nav). Its cockpit display behind the panels reads the
    # stopover's destination (石脊矿港): kept only for 本趟委托 · 石脊矿场备件补给 (same destination); the browsing list takes the lower band
    # of the native settled-at-启明港 ledger capture (display 启明港), the state 查看新订单 starts from. No world text is re-lettered.
    LB = px((0, 770, 0, 0))[1]
    def plate(lower_from_ledger):
        P_ = rs.copy()
        if lower_from_ledger: P_[LB:] = lg[LB:]
        clear_notice(P_); erase_glyphs(P_, P_.copy(), px((346, 112, 1208, 1040))); erase_glyphs(P_, P_.copy(), px((1240, 112, 1880, 965))); return P_
    PLO, PLT = plate(True), plate(False)
    seam = float(np.abs(PLO[LB] - PLO[LB - 1]).mean() - np.abs(rs[LB] - rs[LB - 1]).mean())
    run['%s: the ledger lower band joins the 在途委托 plate (row step change %.2f)' % (r, seam)] = abs(seam) < 1.5
    lowd = float(np.abs(rs[LB:, :px((330, 0, 0, 0))[0]] - lg[LB:, :px((330, 0, 0, 0))[0]]).mean())
    run['%s: below the panels the two 启明港 captures differ only in the cockpit display (left column |d| %.2f)' % (r, lowd)] = lowd < 1.0
    for nm_, P_ in (('list', PLO), ('accepted', PLT)):
        lit = sum(int((P_[px((0, 112, 0, 0))[1]:px((0, 965, 0, 0))[1], px((a, 0, 0, 0))[0]:px((b, 0, 0, 0))[0]].mean(axis=2) > 90).sum()) for a, b in ((346, 1208), (1240, 1880)))
        run['%s: the 启明港 %s plate has no text left in the mid and right columns (%d bright px)' % (r, nm_, lit)] = lit == 0
    pitch = (F['row4']['oy'] - F['row0']['oy']) / 4.0; ROWY = [int(round(F['row0']['oy'] + k * pitch)) for k in range(len(HV_LOCAL))]
    vr = F['val0']['ox'] + F['val0']['f'].getlength('12 U     1827'); fv = F['val0']['f']; a_, _ = fv.getmetrics()
    hl = line_h(font('Regular', 17, s)) + 8 * s; dyr = -int(round(hl))
    def P_(cv, key, text, col=None, ox=None, oy=None, fk=None):
        f = F[fk or key]; cv.ink[key] = put(cv.A, text, f['f'], f['col'] if col is None else col, f['ox'] if ox is None else ox, f['oy'] if oy is None else oy); cv.txt[key] = text
    def right_text(cv, key, text, dy=0):
        f = F[key]; right = f['ox'] + f['f'].getlength(f['text']); P_(cv, key, text, ox=right - f['f'].getlength(text), oy=f['oy'] + dy)
    def right_blank(cv, key, tail, dy=0, ref=None):
        f = F[key if ref is None else ref]; right = f['ox'] + f['f'].getlength(f['text']); ff = f['f']; a2, _ = ff.getmetrics(); x = right
        if tail: x = right - ff.getlength(tail); put(cv.A, tail, ff, f['col'], x, f['oy'] + dy); x -= ff.getlength(' ')
        w = ff.getlength('0000'); blank_line(cv.A, x - w, x, f['oy'] + dy + a2); cv.ink[key] = (int(x - w), int(f['oy'] + dy), int(right), int(f['oy'] + dy + a2 + 2)); cv.txt[key] = ('____ ' + tail).strip()
    def detail(cv, oid):
        dd = DETAIL[oid]; P_(cv, 'dtitle', dd['name'])
        for lab in ('去向', '货量', '储运', '航线风险'): P_(cv, 'l' + lab, lab)
        for lab in ('报酬', '服务费', '净收入上限'): P_(cv, 'l' + lab, lab, oy=F['l' + lab]['oy'] + dyr)
        right_text(cv, 'v去向', dd['dest']); right_text(cv, 'v储运', dd['store'])
        right_blank(cv, 'v货量', 'U'); right_blank(cv, 'v航线风险', '', ref='v储运', dy=F['l航线风险']['oy'] - F['l储运']['oy'])
        for key in ('v报酬', 'v服务费', 'v净收入上限'): right_blank(cv, key, 'CR', dy=dyr)
    def orders_frame(sel):
        cv = Canvas(PLO, s, {}); cv.txt['nav'] = '启明港 · 委托 2 selected'
        P_(cv, 'title', '委托'); cv.A[TAB[1]:TAB[3], TAB[0]:TAB[2]] = mo[TAB[1]:TAB[3], TAB[0]:TAB[2]]; cv.txt['tabs'] = '本港委托 / 异地机会'
        P_(cv, 'hdr', '可选委托'); P_(cv, 'hdrv', '货量 / 上限 CR')
        ds = ROWY[sel] - F['row0']['oy']; cv.rect(col_x('mid')[0], (selT + ds) / s, col_x('mid')[1], (selB + ds) / s, C['Chosen'])
        cv.A[selT + ds:selB + ds, int(bar.min()):int(bar.max()) + 1] = np.array(C['Amber'], float)
        for k, (nm, oid) in enumerate(HV_LOCAL):
            oy = ROWY[k]; P_(cv, 'row%d' % k, nm, ox=F['row0']['ox'], oy=oy, fk='row0')
            tx0 = int(F['row0']['ox'] - 34 * s); blank_line(cv.A, tx0, tx0 + 18 * s, oy + F['row0']['f'].getmetrics()[0])
            base = F['val0']['oy'] + (oy - F['row0']['oy']) + a_; w4, wsp, wU, w2 = fv.getlength('0000'), fv.getlength('     '), fv.getlength('U'), fv.getlength('00')
            blank_line(cv.A, vr - w4, vr, base); xU = vr - w4 - wsp - wU; put(cv.A, 'U', fv, F['val0']['col'], xU, F['val0']['oy'] + (oy - F['row0']['oy']))
            blank_line(cv.A, xU - fv.getlength(' ') - w2, xU - fv.getlength(' '), base); cv.txt['row%d=' % k] = '__ U     ____'; cv.txt['row%d:tier' % k] = '__'
        detail(cv, HV_LOCAL[sel][1])
        cv.A[BTN[1]:BTN[3], BTN[0]:BTN[2]] = mo[BTN[1]:BTN[3], BTN[0]:BTN[2]]; cv.txt['btn'] = '接取委托'
        h = dict(navhot); tabw = (TAB[2] - TAB[0]) // 2; h['tab:local'] = [TAB[0], TAB[1], TAB[0] + tabw - 4, TAB[3]]; h['tab:away'] = [TAB[0] + tabw + 4, TAB[1], TAB[2], TAB[3]]
        for k, (nm, oid) in enumerate(HV_LOCAL):
            ds_ = ROWY[k] - F['row0']['oy']; h['order:' + oid] = [int(round(col_x('mid')[0] * s)), selT + ds_, int(round(col_x('mid')[1] * s)), selB + ds_]
        h['act:accept'] = [BTN[0], BTN[1], BTN[2], BTN[3]]; return cv, h
    dstat = F['rs_status']['oy'] - F['rs_l净收入上限']['oy']
    def taken_frame(oid):
        cv = Canvas(PLT, s, {}); cv.txt['nav'] = '启明港 · 委托 2 selected'; P_(cv, 'title', '本趟委托'); P_(cv, 'mname', DETAIL[oid]['name'], fk='rs_name'); detail(cv, oid)
        P_(cv, 'status', '已接单', ox=F['rs_status']['ox'], oy=F['l净收入上限']['oy'] + dyr + dstat, fk='rs_status')
        cv.A[BTN[1]:BTN[3], BTN[0]:BTN[2]] = PRIM; fb = F['btn']; cv.ink['btn'] = put(cv.A, '一键装货', fb['f'], fb['col'], fb['ox'], fb['oy']); cv.txt['btn'] = '一键装货'
        h = dict(navhot); h['act:load'] = [BTN[0], BTN[1], BTN[2], BTN[3]]; return cv, h
    for key, (cv, h) in (('hv-orders-a', orders_frame(0)), ('hv-orders-b', orders_frame(2)), ('hv-taken-b', taken_frame('mine_supply'))):
        save(cv, key, h)
    for key in ('hv-orders-a', 'hv-orders-b', 'hv-taken-b'):
        ink = OUT['images']['%s-%s.png' % (key, r)]['ink']; A_ = IM[key]
        run['%s %s: right column inside, content above the button, one primary' % (r, key)] = (max(b[3] for k_, b in ink.items() if k_ not in ('btn',) and k_[0] in 'lvds') < BTN[1] - 16 * s
            and amber(A_[BTN[1] + 4:BTN[3] - 4, BTN[0] + 4:BTN[2] - 4]).mean() > 0.6)
    run['%s hv-orders: eight rows above the bottom of the list column (last row baseline %d)' % (r, ROWY[-1])] = ROWY[-1] + 60 * s < px((0, 900, 0, 0))[1]
    d = np.abs(IM['hv-orders-b'] - IM['hv-orders-a']).max(axis=2) > 0; yy, xx = np.nonzero(d)
    lst = (px((336, 0, 0, 0))[0], selT, px((1216, 0, 0, 0))[0], selB + ROWY[2] - F['row0']['oy']); dbox = px((1228, 101, 1888, 1048))
    inside = ((xx >= lst[0]) & (xx < lst[2]) & (yy >= lst[1]) & (yy < lst[3])) | ((xx >= dbox[0]) & (xx < dbox[2]) & (yy >= dbox[1]) & (yy < dbox[3]))
    run['%s hv-orders-b differs from -a only in the selected rows and the detail column' % r] = bool(inside.all())
    OUT['hot'][r] = hot
    OUT['fits'][r] = {k: {'face': v['face'], 'px': v['px'], 'ox': int(v['ox']), 'oy': int(v['oy']), 'res': round(v['res'], 2), 'text': v['text']} for k, v in F.items()}
KEYS = ('hv-unloading', 'hv-unloading-why', 'hv-unloaded', 'hv-ledger', 'hv-orders-a', 'hv-orders-b', 'hv-taken-b')
for key in KEYS:
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
T = {k: OUT['images']['%s-1080.png' % k]['texts'] for k in KEYS}
run['notices: 结算 +910 CR · 卸货中 while unloading; none after the cart returned or on the ledger (native)'] = T['hv-unloading']['notice'] == '结算 +910 CR · 卸货中' and T['hv-unloaded']['notice'] == '' and T['hv-ledger']['notice'] == ''
run['ledger values = native ledger state'] = all(T['hv-ledger'][k] == v for k, v in LV.items()) and T['hv-ledger']['brs'] == '展开BR-003 结算单'
run['hv-orders: the eight 启明港 local offers in sort order; 精密仪器转运 / 石脊矿场备件补给 selected with fixed destinations'] = (
    [T['hv-orders-a']['row%d' % k] for k in range(8)] == [n for n, _ in HV_LOCAL] and (T['hv-orders-a']['dtitle'], T['hv-orders-a']['v去向']) == ('精密仪器转运', '远望站')
    and (T['hv-orders-b']['dtitle'], T['hv-orders-b']['v去向']) == ('石脊矿场备件补给', '石脊矿港') and all(T[k]['v储运'] == '常温' for k in ('hv-orders-a', 'hv-orders-b')))
run['hv-orders / hv-taken: units, tier, risk, reward, fee, net blank'] = all(T[k][f] == v for k in ('hv-orders-a', 'hv-orders-b', 'hv-taken-b')
    for f, v in (('v货量', '____ U'), ('v航线风险', '____'), ('v报酬', '____ CR'), ('v服务费', '____ CR'), ('v净收入上限', '____ CR')))
run['hv-taken-b: 本趟委托 · 石脊矿场备件补给, 已接单, 一键装货'] = T['hv-taken-b']['title'] == '本趟委托' and T['hv-taken-b']['mname'] == '石脊矿场备件补给' and T['hv-taken-b']['status'] == '已接单' and T['hv-taken-b']['btn'] == '一键装货'
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for v_ in OUT['images'].values() for t_ in v_['texts'].values() for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'haven-next.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'hn-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('HN checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
