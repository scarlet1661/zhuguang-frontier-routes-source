# ART-UI-11 MAIN344 · 石脊交付收尾：带伤直接交付 vs 经启明临修后交付 (Claude, 2026-11-04).
# The two outcomes keep their own measured records (no merged accounts):
#   带伤交付  Emergency339 native run of BR-001: 0 → 1617 CR, receipt 1687 / −70 / 1617; its 石脊 frames are staging-main339r1 rs-* (by path).
#   临修交付  DriveWork342 run of BR-001: 1010 → 919 CR (kit_buy −91 at 启明港), kit_install 0 CR; the run stops at 续运, so the settlement,
#            realised total, cash change and final balance at 石脊 are NOT measured and stay blank.
# New frames for the 临修 path, edits of the accepted staging-main339r1 石脊 frames (same contract, same port, same 8 U in 货位 1):
#   dl-unload-start / dl-unload-done   the notice amount left blank (the digits replaced by an underline of the same width)
#   dl-ledger                          最近结算: 委托净收 ___, 售货损益 0, 维修支出 91, 已实现 ___; 现金: 期间净变动 ___, 当前余额 ___
#   dl-ledger-history                  the same with 历史流水 open: 启明港 · 抢修包 1 件 −91 CR and the installation row at 0 CR
# Usage: python dl_build.py <游戏 root> <work dir>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from fitkit import render, put, erase, measure, fit
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
U11 = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-11-emergency-return-v1')
R339 = os.path.join(U11, 'staging-main339r1')
EV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence')
E339 = os.path.join(EV, 'Emergency339', '20261103-213538-282721', 'journey.json')
VER = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Builds', 'Wayfarer-Playable-342', 'Windows', 'WayfarerCandidate', 'Automation', 'Verification')
DW = {'1080': os.path.join(VER, 'save_package_3f69e4e26c37450d8b971e29b09c8f75', 'campaign-unreal.json'), '720': os.path.join(VER, 'save_package_547a7d2b901c455fa17d59aee4f52e6d', 'campaign-unreal.json')}
HOS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
BARLOW = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Content', 'Slate', 'Wayfarer298', 'BarlowSemiCondensed-SemiBold.ttf')
FH = {w: HOS % w for w in ('Medium', 'Regular', 'Bold')}; FN = {'Barlow': BARLOW, **FH}
MUTED, TEXT = (0x6f, 0x83, 0x87), (0xe9, 0xef, 0xed)
for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'dl_build.py', 'records': {}, 'bases': {}, 'images': {}, 'fits': {}, 'hot': {}}
run = {}
# ---------------------------------------------------------------- the two measured records
J = json.load(open(E339, encoding='utf-8')); fs_ = J['finalState']; L = fs_['economy']['ledger']
OUT['records']['direct'] = {'source': os.path.relpath(E339, ROOT).replace('\\', '/'), 'sha256': sha(E339), 'opening': fs_['economy']['opening'], 'credits': fs_['credits'],
                            'receipt': fs_['receipt'], 'kitBuy': [e for e in L if e['kind'] == 'kit_buy'], 'kitInstall': [e for e in L if e['kind'] == 'kit_install'],
                            'contract': [e['delta'] for e in L if e['kind'] == 'contract'], 'drive': fs_['ship_drive']['starboard_drive']}
run['带伤交付实测：BR-001 回执 1687 / −70 / 1617，余额 0 → 1617，无购包、无安装，右推进仍 67% 未修'] = (
    fs_['receipt'] == {'gross': 1687, 'service': 70, 'parts': 0, 'fuel': 0, 'loss': 0, 'quality': 100, 'net': 1617, 'id': 'BR-001'} and fs_['economy']['opening'] == 0
    and fs_['credits'] == 1617 and OUT['records']['direct']['contract'] == [1617] and not OUT['records']['direct']['kitBuy'] and not OUT['records']['direct']['kitInstall']
    and abs(fs_['ship_drive']['starboard_drive']['capacity'] - 0.6666) < 1e-3 and not fs_['ship_drive']['starboard_drive']['patched'])
for r, p in DW.items():
    st = json.loads(json.load(open(p, encoding='utf-8'))['payload']); L2 = st['economy']['ledger']
    OUT['records']['patched-' + r] = {'source': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p), 'opening': st['economy']['opening'], 'credits': st['credits'], 'stage': st['stage'],
                                      'kitBuy': [e for e in L2 if e['kind'] == 'kit_buy'], 'kitInstall': [e for e in L2 if e['kind'] == 'kit_install'],
                                      'contract': [e for e in L2 if e['kind'] == 'contract'], 'paid': st['paid'], 'ledgerKinds': [e['kind'] for e in L2]}
    rec = OUT['records']['patched-' + r]
    run['%s 临修路径实测：1010 → 919，kit_buy −91（启明港），kit_install 0 CR（柜内件），尚未交付结算' % r] = (
        rec['opening'] == 1010 and rec['credits'] == 919 and len(rec['kitBuy']) == 1 and rec['kitBuy'][0]['delta'] == -91 and rec['kitBuy'][0]['port'] == 'haven'
        and len(rec['kitInstall']) == 1 and rec['kitInstall'][0]['delta'] == 0 and rec['kitInstall'][0]['source'] == 'cabinet' and not rec['contract'] and rec['stage'] == 'rendezvous'
        and 'BR-001' not in rec['paid'])
SUMS = {l.split('  ', 1)[1]: l.split('  ', 1)[0] for l in open(os.path.join(R339, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()}


def baseline(o):
    return o['oy'] + o['f'].getmetrics()[0]


def blank_digits(F, o, prefix, digits, color=MUTED, s=1.0):
    """erase the digits of a fitted string (prefix + digits + rest) and draw an underline of the digits' width on the baseline"""
    f = o['f']; x0 = o['ox'] + f.getlength(prefix); x1 = o['ox'] + f.getlength(prefix + digits)
    db, _ = render(prefix + digits, f); top = o['oy'] + min(db[1], 0) - 2; bot = o['oy'] + db[3] + 3
    ex = (int(math.floor(x0)) - 1, int(top), int(math.ceil(x1)) + 1, int(bot)); erase(F, ex)
    b = baseline(o); t = max(1, int(round(2 * s)))
    F[int(round(b)) - t + 1:int(round(b)) + 1, int(round(x0)) + 1:int(round(x1)) - 1] = np.array(color, float)
    return ex, (int(round(x0)) + 1, int(round(b)) - t + 1, int(round(x1)) - 1, int(round(b)) + 1)


def save(F, name, A0, boxes, texts):
    dst = os.path.join(W, 'player', name); Image.fromarray(np.clip(np.round(F), 0, 255).astype(np.uint8)).save(dst)
    img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - A0.astype(int)).max(axis=2) > 0; allowed = np.zeros(changed.shape, bool)
    for X0, Y0, X1, Y1 in boxes: allowed[max(0, Y0 - 1):Y1 + 2, max(0, X0 - 1):X1 + 2] = True
    run['%s: only the edited amounts and rows differ from the accepted frame' % name] = int((changed & ~allowed).sum()) == 0
    OUT['images'][name] = {'texts': texts}


for r in ('1080', '720'):
    s = int(r) / 1080.0; fits = OUT['fits'].setdefault(r, {})
    def base(n):
        rel = 'player/%s-%s.png' % (n, r); p = os.path.join(R339, *rel.split('/')); run['%s %s is byte-equal to the frozen staging-main339r1 file' % (r, n)] = sha(p) == SUMS[rel]
        OUT['bases'].setdefault(r, {})[n] = {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)}; return np.asarray(Image.open(p).convert('RGB'))
    # ------------------------------------------------ notices: the settlement amount is not measured on this path
    # windows in 1080 units; at 720p the 交付完成 notice wraps, the amount ends its first line
    NW = {('dl-unload-start', '1080'): (864, 938, 934, 972), ('dl-unload-start', '720'): (864, 938, 934, 972),
          ('dl-unload-done', '1080'): (942, 938, 1012, 972), ('dl-unload-done', '720'): (957, 912, 1029, 944)}
    for key, n in (('dl-unload-start', 'rs-unload-start'), ('dl-unload-done', 'rs-unload-done')):
        win = NW[(key, r)]; A0 = base(n); F = A0.astype(float).copy()
        o = fit(A0, s, win, '+1617', FN, thr=60); fits[key] = {'face': o['face'], 'px': o['px'], 'res': round(o['res'], 2)}
        ex, ul = blank_digits(F, o, '+', '1617', s=s)
        run['%s %s: the notice amount rebuilds on its pixels (%.2f) and only its digits are replaced' % (r, key, o['res'])] = o['res'] <= 5
        save(F, '%s-%s.png' % (key, r), A0, [ex, ul], {'notice': ('结算 +____ CR · 卸货中' if key == 'dl-unload-start' else '交付完成 · +____ CR')})
    # ------------------------------------------------ ledger after the settlement (reopened, as the accepted direct-path frame)
    A0 = base('rs-reload-ledger'); F = A0.astype(float).copy(); boxes = []; texts = {}
    V = {'freight': ((1085, 188, 1200, 226), '1617 CR'), 'trade': ((1110, 244, 1200, 282), '0 CR'), 'upkeep': ((1110, 300, 1200, 338), '0 CR'),
         'realized': ((1085, 356, 1200, 394), '1617 CR'), 'cash': ((1755, 188, 1870, 226), '1617 CR'), 'credits': ((1755, 244, 1870, 282), '1617 CR'), 'held': ((1790, 300, 1870, 338), '0 CR')}
    O = {k: fit(A0, s, w, t, FN) for k, (w, t) in V.items()}
    for k, o in O.items(): fits['dl-ledger:' + k] = {'face': o['face'], 'px': o['px'], 'res': round(o['res'], 2)}
    run['%s dl-ledger: every captured value rebuilds on its pixels (worst %.2f)' % (r, max(o['res'] for o in O.values()))] = max(o['res'] for o in O.values()) <= 5
    for k in ('freight', 'realized', 'cash', 'credits'):                     # not measured on this path
        o = O[k]; col = MUTED if np.abs(np.array(o['col']) - np.array(TEXT)).max() < 40 else tuple(int(v) for v in o['col'])
        ex, ul = blank_digits(F, o, '', '1617', color=col, s=s); boxes += [ex, ul]; texts[k] = '____ CR'
    o = O['upkeep']; erase(F, o['ex']); boxes.append(o['ex']); nb, _ = render('91 CR', o['f'])            # measured: kit_buy −91
    ink = put(F, '91 CR', o['f'], o['col'], o['ox'] + o['bb'][2] - nb[2], o['oy']); boxes.append(ink); texts['upkeep'] = '91 CR'; texts['trade'] = '0 CR'; texts['held'] = '0 CR'
    run['%s dl-ledger: 维修支出 91 CR keeps the right edge of the captured value' % r] = abs(ink[2] - (o['ox'] + o['bb'][2])) <= 1
    save(F, 'dl-ledger-%s.png' % r, A0, boxes, dict(texts))
    # ------------------------------------------------ the same with 历史流水 open (installed LedgerHistory: Label 15 rows, amounts "%+d CR")
    F2 = F.copy(); boxes2 = list(boxes)
    btn = fit(A0, s, (1255, 352, 1500, 390), '展开历史流水', FH); fits['dl-ledger-history:button'] = {'face': btn['face'], 'px': btn['px'], 'res': round(btn['res'], 2)}
    erase(F2, btn['ex']); boxes2.append(btn['ex']); boxes2.append(put(F2, '收起历史流水', btn['f'], btn['col'], btn['ox'], btn['oy']))
    col_l, col_r = int(round(1250 * s)), int(round(1865 * s))                 # the right column's content edges (the button box)
    rows = A0[int(380 * s):int(410 * s), int(1600 * s):int(1800 * s)].astype(float).mean(axis=(1, 2)); bottom = int(380 * s) + int(np.argmax(rows)) + 1   # the button's lower frame line
    f15 = ImageFont.truetype(HOS % 'Regular', int(round(15 * 96 / 72 * s))); a, d = f15.getmetrics(); lh = a + d; pad = int(round(5 * s))
    HIST = [('BR-001 · 运输', None), ('抵达 石脊矿港', 0), ('右推进临修 · 抢修包 1 件', 0), ('启明港 · 抢修包 1 件', -91), ('抵达 启明港', 0), ('BR-001', 0), ('BR-001', 0), ('抵达 青禾地表港', 0)]
    y = bottom + int(round(4 * s)) + pad; texts['history'] = []
    for cap, amt in HIST:
        boxes2.append(put(F2, cap, f15, TEXT, col_l, y)); amt_txt = 'CR' if amt is None else '%+d CR' % amt
        xr = col_r - int(round(10 * s)); w_ = f15.getlength(amt_txt); boxes2.append(put(F2, amt_txt, f15, TEXT, xr - w_, y))
        if amt is None:                                                        # 运输 +____ CR: the contract amount is not measured
            gap = f15.getlength('0000'); ux1 = xr - w_ - f15.getlength(' '); ux0 = ux1 - gap; b = y + a; t = max(1, int(round(2 * s)))
            F2[int(b) - t + 1:int(b) + 1, int(ux0):int(ux1)] = np.array(MUTED, float); boxes2.append((int(ux0), int(b) - t + 1, int(ux1), int(b) + 1))
            boxes2.append(put(F2, '+', f15, TEXT, ux0 - f15.getlength('+ '), y))
        texts['history'].append('%s  %s' % (cap, '+____ CR' if amt is None else amt_txt)); y += lh + 2 * pad
    run['%s dl-ledger-history: the rows stay inside the right column, above the notice row' % r] = y < int(round(930 * s))
    save(F2, 'dl-ledger-history-%s.png' % r, A0, boxes2, {**texts, 'button': '收起历史流水'})
    OUT['hot'][r] = {'history': [col_l, int(round(349 * s)), col_r, bottom]}
for key in ('dl-unload-start', 'dl-unload-done', 'dl-ledger', 'dl-ledger-history'):
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
TX = json.dumps([v['texts'] for v in OUT['images'].values()], ensure_ascii=False)
run['player images carry no annotation words'] = not any(w_ in TX for w_ in ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '未实测'])
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'delivery.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=int)
json.dump(res, open(os.path.join(W, 'dl-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('DL checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_]); print(json.dumps(OUT['fits'], ensure_ascii=False))
