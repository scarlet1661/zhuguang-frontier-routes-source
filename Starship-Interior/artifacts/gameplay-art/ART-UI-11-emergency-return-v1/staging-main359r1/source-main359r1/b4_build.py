# ART-UI-11 MAIN359 r1 (Claude): BR-004 边境补给 12 U at 启明港 - the two key frames that need no new number, only blanks:
#   b4-yard   = the 启明港 F2 船坞 original (hv-f2-yard: the damaged ship's F2 still opens 船坞, E356-01) with the notice amount blank
#               (交付完成 · +____ CR: the BR-004 actual receipt waits for the native run);
#   b4-ledger = the 启明港 最近结算 original (hv-ledger) with the notice amount and all seven amounts blank (委托净收, 售货损益, 维修支出,
#               已实现, 期间净变动, 当前余额, 当前在船成本 - the same-save native receipt is not run yet) and 展开BR-004 结算单: the 4 is the
#               native glyph of the same face and size (HarmonyOS Regular, as the button) from the Sale358 notice 「卖出4 U 工程配件 · 348 CR」
#               (ss-unloading-first), coverage composited and checked against the game font's 4 at that pen.
# Arrival (the helm plate would need 货舱 12 / 24 U on the 驾驶仪), unloading and F3 已归位 (已入库 12 U, two bays) would need new numbers on
# originals: they stay text cards until the native run. Bases are the staging-main359 byte copies of the Orders357 / Sale358 originals (SHA
# checked against the records of that frozen package).
# Usage: python b4_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
K11 = sys.argv[3]; P9 = os.path.join(K11, 'staging-main359')
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs
FNH = {w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}; FNB = {'Barlow': BARLOW}; FNA = dict(FNH, **FNB)
IM359 = {}
for f_ in ('merge.json', 'relay-next.json'): IM359.update(json.load(open(os.path.join(P9, 'data', f_), encoding='utf-8'))['images'])
H359 = json.load(open(os.path.join(P9, 'data', 'merge.json'), encoding='utf-8'))['hot']
SUMS = {l[66:]: l[:64] for l in open(os.path.join(P9, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()}
MUTED = np.array(C['Muted'], float)
def blank_line(A, x0, x1, base): A[int(base) - 1:int(base) + 1, int(round(x0)):int(round(x1))] = MUTED
L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
OUT = {'generator': 'b4_build.py', 'bases': {}, 'fits': {}, 'images': {}, 'hot': {}}; run = {}
os.makedirs(os.path.join(W, 'player'), exist_ok=True); os.makedirs(os.path.join(W, 'data'), exist_ok=True)
VALS = {'v1': ((1060, 190, 1200, 222), '910 CR'), 'v2': ((1060, 246, 1200, 278), '-402 CR'), 'v3': ((1100, 302, 1200, 334), '0 CR'), 'v4': ((1060, 358, 1200, 390), '508 CR'),
        'r1': ((1720, 190, 1872, 222), '508 CR'), 'r2': ((1720, 246, 1872, 278), '4871 CR'), 'r3': ((1760, 302, 1872, 334), '0 CR')}
for r in ('1080', '720'):
    s = int(r) / 1080.0; px = lambda b: tuple(int(round(v * s)) for v in b); I = {}
    for n in ('hv-ledger', 'hv-f2-yard', 'ss-unloading-first'):
        rel = 'player/%s-%s.png' % (n, r); p = os.path.join(P9, rel); meta = IM359['%s-%s.png' % (n, r)]
        run['%s: %s is the staging-main359 byte copy of its original (SHA %s…)' % (r, n, meta['sha256'][:8])] = sha(p) == meta['sha256'] == SUMS[rel] and 'native' in meta
        I[n] = L(p); OUT['bases']['%s-%s.png' % (n, r)] = {'path': 'staging-main359/' + rel, 'native': meta['native'], 'sha256': meta['sha256']}
    F = {}; MISS = []
    def F_(key, img, win, text, faces):
        try: F[key] = fit(I[img], s, win, text, faces)
        except (AssertionError, ValueError) as e_: MISS.append((key, img, win, text, repr(e_)[:80]))
    F_('note', 'hv-ledger', (880, 38, 992, 72), '+910 CR', FNA); F_('noteY', 'hv-f2-yard', (880, 38, 992, 72), '+910 CR', FNA)
    for k, (win, t) in VALS.items(): F_(k, 'hv-ledger', win, t, FNA)
    F_('btn', 'hv-ledger', (364, 412, 600, 442), '展开BR-003 结算单', FNH); F_('h4', 'ss-unloading-first', (768, 40, 862, 72), '卖出4 U', FNH)
    if MISS: [print('  NO FIT', m_) for m_ in MISS]; sys.exit(2)
    worst = max(v['res'] for v in F.values()); run['%s: %d native strings fitted (worst residual %.2f)' % (r, len(F), worst)] = worst < 4.5
    WHITE = F['r2']['col']                                                                                   # the neutral amount ink (当前余额)
    def blank_amount(A, f, sign=''):
        e = f['ex']; erase_glyphs(A, A.copy(), e); ff = f['f']; a2, _ = ff.getmetrics(); right = f['ox'] + ff.getlength(f['text'])
        xc = right - ff.getlength('CR'); put(A, 'CR', ff, WHITE if not sign else f['col'], xc, f['oy']); x1 = xc - ff.getlength(' ')
        x0 = x1 - ff.getlength('0000')
        if sign: put(A, sign, ff, f['col'], f['ox'], f['oy']); x0 = f['ox'] + ff.getlength(sign)
        blank_line(A, x0, x1, f['oy'] + a2); return (int(x0) + 1 if sign else int(e[0]), int(e[1]), int(xc) - 2, int(e[3]))   # the checked box starts after a kept sign
    def no_digits(A, box, base_line):
        y0, y1 = box[1], box[3]; m = A[y0:y1, box[0]:box[2]].mean(axis=2) > 90; m[max(0, int(base_line) - 2 - y0):int(base_line) + 2 - y0] = False; return int(m.sum())
    hot = {}; IM = {}
    def save(cv, key, h, why, base):
        name = '%s-%s.png' % (key, r); cv.save(os.path.join(W, 'player', name)); hot[key] = h
        OUT['images'][name] = {'derived': why, 'base': base, 'texts': dict(cv.txt)}; IM[key] = L(os.path.join(W, 'player', name))
    # ================================================================ b4-yard
    cv = Canvas(I['hv-f2-yard'], s, {}); A = cv.A; f = F['noteY']; bx = blank_amount(A, f, '+')
    run['%s b4-yard: the notice amount is gone (%d bright px left)' % (r, no_digits(A, bx, f['oy'] + f['f'].getmetrics()[0]))] = no_digits(A, bx, f['oy'] + f['f'].getmetrics()[0]) == 0
    cv.txt.update({'notice': '交付完成 · +____ CR', 'page': '启明港 / 船况检测 / 右推进机组 临修后可用推力 83% / 右推进舱装甲 破口 / 查看报价'})
    save(cv, 'b4-yard', {k: list(v) for k, v in H359[r]['hv-f2-yard'].items()}, 'the 启明港 船坞 original, notice amount blank', 'hv-f2-yard')
    # ================================================================ b4-ledger
    cv = Canvas(I['hv-ledger'], s, {}); A = cv.A; f = F['note']; bx = blank_amount(A, f, '+'); left = no_digits(A, bx, f['oy'] + f['f'].getmetrics()[0])
    for k in VALS:
        fk = F[k]; b_ = blank_amount(A, fk); left += no_digits(A, b_, fk['oy'] + fk['f'].getmetrics()[0])
    run['%s b4-ledger: the notice and the seven amounts are blank (%d bright px left)' % (r, left)] = left == 0
    # 展开BR-003 → 展开BR-004: the native 4 of the same face and size (history row), coverage composited on the button's ink
    fb, fh = F['btn'], F['h4']; same = fb['face'] == fh['face'] and fb['px'] == fh['px']
    run['%s: the button and the history row use the same face and size (%s %d / %s %d)' % (r, fb['face'], fb['px'], fh['face'], fh['px'])] = same
    ff = fb['f']; x3 = fb['ox'] + ff.getlength('展开BR-00'); w3 = ff.getlength('3'); a2, d2 = ff.getmetrics()
    tb = (int(x3) - 1, int(fb['oy']), int(round(x3 + w3)) + 1, int(fb['oy'] + a2 + 2))                     # the 3's cell on the button line
    erase_glyphs(A, A.copy(), tb, thr=70)
    p4 = fh['ox'] + fh['f'].getlength('卖出')                                                              # the 4's pen in 「卖出4 U 工程配件 · 348 CR」
    sx0, sx1 = int(p4) - 1, int(round(p4 + fh['f'].getlength('4'))) + 1; sy0, sy1 = int(fh['oy']), int(fh['oy'] + a2 + 2)
    SRC4 = I['ss-unloading-first']; SE = SRC4.copy(); erase_glyphs(SE, SRC4, (sx0, sy0, sx1, sy1), thr=70)
    src_, bg_ = SRC4[sy0:sy1, sx0:sx1], SE[sy0:sy1, sx0:sx1]; Ls, Lb = src_.mean(axis=2), bg_.mean(axis=2)
    col = np.array(fb['col'], float); a_ = np.clip((Ls - Lb) / max(float(np.mean(fh['col'])) - float(Lb.mean()), 1.0), 0, 1)[..., None]
    dx, dy = int(round(x3 - p4)), int(round(fb['oy'] - fh['oy']))
    A[sy0 + dy:sy1 + dy, sx0 + dx:sx1 + dx] = A[sy0 + dy:sy1 + dy, sx0 + dx:sx1 + dx] * (1 - a_) + col * a_
    ref = A.copy(); erase_glyphs(ref, ref.copy(), tb, thr=70); put(ref, '4', ff, fb['col'], x3, fb['oy'])          # what the game font draws there
    res4 = float(np.abs(A[tb[1]:tb[3], tb[0]:tb[2]] - ref[tb[1]:tb[3], tb[0]:tb[2]]).mean())
    run['%s b4-ledger: the moved 4 matches the game font\'s 4 at that pen (|d| %.2f)' % (r, res4)] = res4 < 6.0
    cv.txt.update({'notice': '交付完成 · +____ CR', 'title': '最近结算', 'left': '委托净收 ____ CR / 售货损益 ____ CR / 维修支出 ____ CR / 已实现 ____ CR / 展开BR-004 结算单',
                   'right': '现金 / 期间净变动 ____ CR / 当前余额 ____ CR / 当前在船成本 ____ CR / 展开历史流水'})
    save(cv, 'b4-ledger', {k: list(v) for k, v in H359[r]['hv-ledger'].items()}, 'the 启明港 最近结算 original, notice and amounts blank, BR-004 from a native 4', 'hv-ledger')
    for n, hb in hot.items(): run['%s %s: hot areas inside the frame' % (r, n)] = all(b[0] >= 0 and b[1] >= 0 and b[2] <= 1920 * s and b[3] <= int(r) for b in hb.values())
    OUT['hot'][r] = hot
    OUT['fits'][r] = {k: {'face': v['face'], 'px': v['px'], 'res': round(v['res'], 2), 'text': v['text']} for k, v in F.items()}
for key in ('b4-yard', 'b4-ledger'):
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for v_ in OUT['images'].values() for t_ in v_.get('texts', {}).values() for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'b4.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'b4-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('B4 checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
