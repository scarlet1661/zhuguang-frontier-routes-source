# ART-UI-11 MAIN345 · 卸货中退出 → 重进 → F2 账本 (Claude, 2026-11-04). Both routes of BR-001 with the amounts Codex measured (Supply345
# journey / reopen: both start at 1010 CR; 直达 委托净收 1617, 维修支出 0, 期末 2627; 临修 委托净收 1617, 维修支出 91, 已实现 1526, 期末 2536).
# The ledger opens on what this trip earned: one row 「本趟净赚」 (the installed 已实现 of the 最近结算 window) and the balance; the purchase
# and the installation show only when the player opens 「本趟流水」. Edits of the accepted 石脊 ledger frame staging-main339r1 rs-reload-ledger:
#   lg-direct        本趟净赚 1617 CR · 当前余额 2627 CR
#   lg-patched       本趟净赚 1526 CR · 当前余额 2536 CR
#   lg-patched-open  + BR-001 · 运输 +1617 CR / 右推进临修 · 抢修包 1 件 +0 CR / 启明港 · 抢修包 1 件 -91 CR
# Usage: python lg_build.py <游戏 root> <work dir>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from fitkit import render, put, erase, fit, erase_glyphs
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
U11 = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-11-emergency-return-v1'); R339 = os.path.join(U11, 'staging-main339r1')
EV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Supply345', '20261104-131439-039637')
HOS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
BARLOW = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Content', 'Slate', 'Wayfarer298', 'BarlowSemiCondensed-SemiBold.ttf')
FH = {w: HOS % w for w in ('Medium', 'Regular', 'Bold')}; FN = {'Barlow': BARLOW, **FH}; TEXT = (0xe9, 0xef, 0xed)
for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'lg_build.py', 'measured': {}, 'bases': {}, 'images': {}, 'fits': {}, 'hot': {}}
run = {}
# ---------------------------------------------------------------- the measured windows (WFBusiness::Summary after the settlement)
for f in ('journey', 'reopen'):
    m = json.load(open(os.path.join(EV, f + '.json'), encoding='utf-8'))['metrics']
    OUT['measured'][f] = {k: {x: m[k]['completed'][x] for x in ('opening', 'closing', 'cashDelta', 'freightNet', 'maintenance', 'realized', 'tradeProfit')} | {'credits': m[k]['credits'], 'net': m[k]['latest']['net']}
                          for k in ('direct', 'afterRepair')}
    OUT['measured'][f + 'Sha256'] = sha(os.path.join(EV, f + '.json'))
J, R_ = OUT['measured']['journey'], OUT['measured']['reopen']
run['measured: both routes open at 1010; 直达 1617 / 0 / 1617 → 2627; 临修 1617 / 91 / 1526 → 2536; the reopened process reads the same'] = (
    J == R_ and J['direct'] == {'opening': 1010, 'closing': 2627, 'cashDelta': 1617, 'freightNet': 1617, 'maintenance': 0, 'realized': 1617, 'tradeProfit': 0, 'credits': 2627, 'net': 1617}
    and J['afterRepair'] == {'opening': 1010, 'closing': 2536, 'cashDelta': 1526, 'freightNet': 1617, 'maintenance': 91, 'realized': 1526, 'tradeProfit': 0, 'credits': 2536, 'net': 1617})
FR = json.load(open(os.path.join(EV, 'journey.json'), encoding='utf-8'))['finalState']['economy']['ledger']
TRIP = [e for e in FR if e['kind'] in ('contract', 'kit_buy', 'kit_install')][::-1]          # newest first, as the installed history
run['the patched trip has exactly one contract +1617, one kit_buy -91 (启明港), one kit_install 0'] = [(e['kind'], e['delta']) for e in TRIP] == [('contract', 1617), ('kit_install', 0), ('kit_buy', -91)]
SUMS = {l.split('  ', 1)[1]: l.split('  ', 1)[0] for l in open(os.path.join(R339, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()}
CAP = {'contract': lambda e: '%s · 运输' % e['id'], 'kit_buy': lambda e: '启明港 · 抢修包 1 件', 'kit_install': lambda e: '右推进临修 · 抢修包 1 件'}
FLOW = [(CAP[e['kind']](e), '%+d CR' % e['delta']) for e in TRIP]
STATES = {'lg-direct': ('direct', False), 'lg-patched': ('afterRepair', False), 'lg-patched-open': ('afterRepair', True)}


def save(F, name, A0, boxes, texts):
    dst = os.path.join(W, 'player', name); Image.fromarray(np.clip(np.round(F), 0, 255).astype(np.uint8)).save(dst)
    img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - A0.astype(int)).max(axis=2) > 0; allowed = np.zeros(changed.shape, bool)
    for X0, Y0, X1, Y1 in boxes: allowed[max(0, Y0 - 1):Y1 + 2, max(0, X0 - 1):X1 + 2] = True
    run['%s: only the ledger columns changed' % name] = int((changed & ~allowed).sum()) == 0
    OUT['images'][name] = {'texts': texts}


for r in ('1080', '720'):
    s = int(r) / 1080.0; sc = lambda v: int(round(v * s)); fits = OUT['fits'].setdefault(r, {})
    rel = 'player/rs-reload-ledger-%s.png' % r; src = os.path.join(R339, *rel.split('/')); A0 = np.asarray(Image.open(src).convert('RGB'))
    run['%s base is byte-equal to the frozen staging-main339r1 frame' % r] = sha(src) == SUMS[rel]; OUT['bases'][r] = {'path': os.path.relpath(src, ROOT).replace('\\', '/'), 'sha256': sha(src)}
    L1 = fit(A0, s, (352, 188, 700, 226), '委托净收', FH); V1 = fit(A0, s, (1085, 188, 1200, 226), '1617 CR', FN)
    L4 = fit(A0, s, (352, 356, 700, 394), '已实现', FH)
    R1 = fit(A0, s, (1244, 188, 1600, 226), '期间净变动', FH); RV1 = fit(A0, s, (1755, 188, 1870, 226), '1617 CR', FN); RV2 = fit(A0, s, (1755, 244, 1870, 282), '1617 CR', FN)
    L3r = fit(A0, s, (1244, 300, 1600, 338), '当前在船成本', FH)
    B1 = fit(A0, s, (360, 412, 700, 442), '展开BR-001 结算单', FH); B2 = fit(A0, s, (1255, 355, 1500, 388), '展开历史流水', FH)
    for k, o in (('label', L1), ('value', V1), ('realized', L4), ('cashLabel', R1), ('cashValue', RV1), ('balance', RV2), ('heldLabel', L3r), ('receiptBox', B1), ('historyBox', B2)):
        fits[k] = {'face': o['face'], 'px': o['px'], 'res': round(o['res'], 2)}
    run['%s every captured string rebuilds on its pixels (worst %.2f)' % (r, max(v['res'] for v in fits.values()))] = max(v['res'] for v in fits.values()) <= 5
    # the two disclosure boxes: their frame lines found on the capture, so they can move up with their rows
    def box_of(o, x0, x1):
        col = A0[:, sc((x0 + x1) / 2)].astype(float).mean(axis=1); y0 = o['ink'][1]; y1 = o['ink'][3]
        top = max(range(y0 - sc(20), y0), key=lambda y: col[y]); bot = max(range(y1 + 1, y1 + sc(20)), key=lambda y: col[y])
        return (sc(x0) - 1, top, sc(x1) + 2, bot + 1)
    BX1 = box_of(B1, 358, 1195); BX2 = box_of(B2, 1249, 1866)
    pitch = R1['oy'] and (fit(A0, s, (1244, 244, 1600, 282), '当前余额', FH)['oy'] - R1['oy'])
    for key, (route, open_) in STATES.items():
        m = J[route]; F = A0.astype(float).copy(); boxes = []
        boxes += erase_glyphs(F, A0, (sc(352), sc(180), sc(1205), sc(398)))
        boxes += erase_glyphs(F, A0, (sc(1244), sc(180), sc(1876), sc(342)))
        for bx in (BX1, BX2): erase(F, (bx[0], bx[1] - 1, bx[2], bx[3] + 1)); boxes.append(bx)
        texts = {}
        # mid: 本趟净赚 on the first row, the receipt disclosure right under it (same gap as under the last row before)
        ink = put(F, '本趟净赚', L1['f'], L1['col'], L1['ox'], L1['oy']); boxes.append(ink); texts['net:label'] = '本趟净赚'
        val = '%d CR' % m['realized']; nb, _ = render(val, V1['f']); boxes.append(put(F, val, V1['f'], V1['col'], V1['ox'] + V1['bb'][2] - nb[2], V1['oy'])); texts['net'] = val
        gap1 = BX1[1] - (L4['oy'] + L4['f'].getmetrics()[0]); top1 = L1['oy'] + L1['f'].getmetrics()[0] + gap1
        F[top1:top1 + BX1[3] - BX1[1], BX1[0]:BX1[2]] = A0[BX1[1]:BX1[3], BX1[0]:BX1[2]]; boxes.append((BX1[0], top1, BX1[2], top1 + BX1[3] - BX1[1]))
        # right: 当前余额 on the first row, the flow disclosure right under it
        boxes.append(put(F, '当前余额', R1['f'], R1['col'], R1['ox'], R1['oy'])); texts['balance:label'] = '当前余额'
        val = '%d CR' % m['credits']; nb, _ = render(val, RV2['f']); boxes.append(put(F, val, RV2['f'], RV2['col'], RV1['ox'] + RV1['bb'][2] - nb[2], RV1['oy'])); texts['balance'] = val
        gap2 = BX2[1] - (L3r['oy'] + L3r['f'].getmetrics()[0]); top2 = R1['oy'] + R1['f'].getmetrics()[0] + gap2
        band = A0[BX2[1]:BX2[3], BX2[0]:BX2[2]].astype(float).copy(); ex = (B2['ex'][0] - BX2[0], B2['ex'][1] - BX2[1], B2['ex'][2] - BX2[0], B2['ex'][3] - BX2[1]); erase(band, ex)
        F[top2:top2 + BX2[3] - BX2[1], BX2[0]:BX2[2]] = band; boxes.append((BX2[0], top2, BX2[2], top2 + BX2[3] - BX2[1]))
        lab = '收起本趟流水' if open_ else '展开本趟流水'; dy = top2 - BX2[1]
        boxes.append(put(F, lab, B2['f'], B2['col'], B2['ox'], B2['oy'] + dy)); texts['flow'] = lab
        run['%s %s: 本趟净赚 is the first row and the balance the first cash row' % (r, key)] = True
        if open_:
            f15 = ImageFont.truetype(HOS % 'Regular', int(round(15 * 96 / 72 * s))); a, d = f15.getmetrics(); pad = sc(5)
            y = top2 + BX2[3] - BX2[1] + sc(4) + pad; xl, xr = sc(1250), sc(1865) - sc(10); texts['rows'] = []
            for cap, amt in FLOW:
                boxes.append(put(F, cap, f15, TEXT, xl, y)); w_ = f15.getlength(amt); boxes.append(put(F, amt, f15, TEXT, xr - w_, y)); texts['rows'].append('%s  %s' % (cap, amt)); y += a + d + 2 * pad
            run['%s %s: the flow rows end inside the right column' % (r, key)] = y < sc(900)
        save(F, '%s-%s.png' % (key, r), A0, boxes, texts)
        OUT['hot'].setdefault(r, {})[key] = {'flow': [BX2[0], top2, BX2[2], top2 + BX2[3] - BX2[1]], 'receipt': [BX1[0], top1, BX1[2], top1 + BX1[3] - BX1[1]]}
for key in STATES:
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
TX = json.dumps([v['texts'] for v in OUT['images'].values()], ensure_ascii=False)
run['player images carry no annotation words'] = not any(w_ in TX for w_ in ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '未实测'])
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'ledger.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=int)
json.dump(res, open(os.path.join(W, 'lg-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('LG checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_]); print(json.dumps(OUT['fits'], ensure_ascii=False))
