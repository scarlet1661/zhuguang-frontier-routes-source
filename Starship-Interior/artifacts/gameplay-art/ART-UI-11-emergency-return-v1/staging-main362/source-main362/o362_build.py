# ART-UI-11 MAIN362 (Claude): the BR-004 Shipping originals (Delivery362/originals-for-claude.json, version 362, unedited; SHA checked) and
# their hot areas. Byte copies of all 18 names x 2 tiers; derived only where an original carries the C toast and the plain state is needed:
#   d-dv-unloading = dv-unloading-why, d-dv-in-transit = dv-in-transit, d-dv-returning = dv-returning-why, each with its toast box taken back
#   from dv-first-received (the same F3 page without a toast; the two agree around the box). No digit or instrument is drawn.
# Hot areas: the staging-main359 ones of the same layouts (F3 work page, 船坞, 账本 family, 本港委托 list); the F1 delivery button is measured
# on each original (its amber box); every primary is checked to sit on amber, every busy F3 action to be grey, the ledger's 结算单 / 历史流水
# rows to sit on bordered boxes.
# Usage: python o362_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
ROOT, W, K = sys.argv[1:4]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab')
OL = os.path.join(UL, 'Automation', 'Evidence', 'Delivery362', 'originals-for-claude.json'); OR = json.load(open(OL, encoding='utf-8'))
assert OR['version'] == 362 and OR['actualShipping'] and OR['sourceImagesUnedited'] and len(OR['images']['720']) == len(OR['images']['1080']) == 18
REPL = OR['replacementMap']
assert REPL == {'s8-done': 'relay-empty-ready', 'hv-settled': 'hv-settled', 'b4-arrive': 'dv-arrive', 'b4-save-failed': 'dv-deliver-failed', 'b4-unloading': 'dv-unloading-why',
                'b4-offbay': 'dv-in-transit', 'b4-first': 'dv-first-received', 'b4-returning': 'dv-returning-why', 'b4-done': 'dv-unloaded', 'b4-yard': 'dv-f2-yard',
                'b4-ledger': 'dv-ledger', 'b4-bill': 'dv-receipt', 'b4-history': 'dv-history', 'b4-reopened': 'dv-reopened'}, REPL
REV = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-session-main362-review.json'); RV = json.load(open(REV, encoding='utf-8'))
assert RV['packageSha256sums'].startswith('ea41f239') and not RV['blockingAuthorRepairs'] and [x['id'] for x in RV['minorAuthorFollowups']] == ['N362-01']
H359 = {t: json.load(open(os.path.join(K, 'staging-main359', 'data', 'merge.json'), encoding='utf-8'))['hot'][t] for t in ('720', '1080')}
L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)
OUT = {'generator': 'o362_build.py', 'review': {'path': os.path.relpath(REV, ROOT).replace('\\', '/'), 'sha256': sha(REV)},
       'originalsList': {'path': os.path.relpath(OL, ROOT).replace('\\', '/'), 'sha256': sha(OL)}, 'replacementMap': REPL, 'images': {}, 'hot': {}}; run = {}
os.makedirs(os.path.join(W, 'player'), exist_ok=True); os.makedirs(os.path.join(W, 'data'), exist_ok=True)
F3BUSY = ('dv-unloading-why', 'd-dv-unloading', 'dv-in-transit', 'd-dv-in-transit', 'dv-first-received', 'dv-returning-why', 'd-dv-returning')
for r in ('1080', '720'):
    s = int(r) / 1080.0; px = lambda b: [int(round(v * s)) for v in b]; I = {}
    for n, m in OR['images'][r].items():
        p = m['path']; rel = os.path.relpath(p, ROOT).replace('\\', '/')
        run['%s: %s is the original listed for Claude (SHA %s…)' % (r, n, m['sha256'][:8])] = sha(p) == m['sha256'] and Image.open(p).size == (int(1920 * s), int(r))
        shutil.copyfile(p, os.path.join(W, 'player', '%s-%s.png' % (n, r))); I[n] = L(p)
        OUT['images']['%s-%s.png' % (n, r)] = {'native': rel, 'sha256': m['sha256']}
    TW = px((560, 820, 1214, 960))
    def toast_box(a, b):
        d = np.abs(a - b).max(axis=2) > 12; yy, xx = np.nonzero(d[TW[1]:TW[3], TW[0]:TW[2]]); m_ = int(round(3 * s))
        return (TW[0] + int(xx.min()) - m_, TW[1] + int(yy.min()) - m_, TW[0] + int(xx.max()) + 1 + m_, TW[1] + int(yy.max()) + 1 + m_)
    def ring(a, b, bx, k=None):
        k = k or int(round(8 * s)); mm = np.zeros(a.shape[:2], bool); mm[bx[1] - k:bx[3] + k, bx[0] - k:bx[2] + k] = True; mm[bx[1]:bx[3], bx[0]:bx[2]] = False; return float(np.abs(a - b)[mm].mean())
    def derive(name, base, src, why):
        bx = toast_box(I[base], I[src]); out = I[base].copy(); out[bx[1]:bx[3], bx[0]:bx[2]] = I[src][bx[1]:bx[3], bx[0]:bx[2]]; rg = ring(I[base], I[src], bx); I[name] = out
        Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8)).save(os.path.join(W, 'player', '%s-%s.png' % (name, r)))
        OUT['images']['%s-%s.png' % (name, r)] = {'derived': why, 'base': base, 'box': [int(v) for v in bx], 'from': src, 'ringDiff': round(rg, 3)}
        run['%s: %s = %s with the toast box %s from %s (the two agree around it, |d| %.2f)' % (r, name, base, [int(v) for v in bx], src, rg)] = rg < 1.5 and (bx[2] - bx[0]) < 520 * s
    derive('d-dv-unloading', 'dv-unloading-why', 'dv-first-received', 'unloading started, without the 还要卸 12 U。 toast')
    derive('d-dv-in-transit', 'dv-in-transit', 'dv-first-received', 'off the bay, without the 还要卸 12 U。 toast')
    derive('d-dv-returning', 'dv-returning-why', 'dv-first-received', 'final return, without the 搬运车归位后可启航。 toast')
    # ---- hot areas
    h9 = H359[r]; tabs = {'tab:F1': px((32, 24, 160, 71)), 'tab:F2': px((165, 24, 293, 71)), 'tab:F3': px((298, 24, 426, 71))}
    WORK = {'act:next': list(h9['hv-unloaded']['act:next']), 'act:depart': list(h9['hv-unloaded']['act:depart'])}
    LEDG = {k: list(v) for k, v in h9['hv-history'].items()}; NAV = {k: v for k, v in LEDG.items() if k.startswith('nav:') or k == 'tab:F3'}
    HOT = {}
    def plate(n):                                                                                           # the F1 delivery button = its amber box on the original
        R0 = px((900, 880, 1320, 1070)); yy, xx = np.nonzero(amber(I[n][R0[1]:R0[3], R0[0]:R0[2]])); m_ = 1
        return [R0[0] + int(xx.min()) - m_, R0[1] + int(yy.min()) - m_, R0[0] + int(xx.max()) + 1 + m_, R0[1] + int(yy.max()) + 1 + m_]
    for n in ('dv-arrive', 'dv-deliver-failed'): HOT[n] = {'act:deliver': plate(n)}
    b0, b1 = HOT['dv-arrive']['act:deliver'], h9['hv-arrive']['act:deliver']
    run['%s: the 交付并卸货 button sits where the 359 hot area put it (%s vs %s)' % (r, b0, b1)] = all(abs(a - b) <= 6 * s + 1 for a, b in zip(b0, b1))
    for n in F3BUSY + ('dv-unloaded', 'dv-work-settled', 'dv-reopened'): HOT[n] = dict(tabs, **WORK)
    HOT['relay-empty-ready'] = dict(tabs, **{'act:depart': WORK['act:depart']})
    HOT['dv-f2-yard'] = {k: list(v) for k, v in h9['hv-f2-yard'].items()}
    for n in ('dv-ledger', 'dv-receipt', 'dv-history', 'dv-reopened-ledger'): HOT[n] = dict(LEDG)
    for n in ('dv-contract-settled', 'hv-settled'): HOT[n] = dict(NAV, **{'act:next': list(h9['hv-unloaded']['act:depart'])})
    HOT['dv-next-orders'] = dict({k: list(v) for k, v in h9['hv-next-orders'].items()}, **{'tab:F3': tabs['tab:F3']})
    for n in ('d-dv-unloading', 'd-dv-in-transit', 'd-dv-returning'): I.setdefault(n, None)
    # ---- checks on the originals
    def amb(n, k): b = HOT[n][k]; return float(amber(I[n][b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]).mean())
    for n, k in (('dv-arrive', 'act:deliver'), ('dv-deliver-failed', 'act:deliver'), ('dv-unloaded', 'act:next'), ('dv-work-settled', 'act:next'), ('dv-reopened', 'act:next'),
                 ('relay-empty-ready', 'act:depart'), ('dv-f2-yard', 'yard:quote'), ('dv-contract-settled', 'act:next'), ('hv-settled', 'act:next'), ('dv-next-orders', 'act:accept')):
        a = amb(n, k); run['%s %s: %s sits on the amber primary (%.2f)' % (r, n, k, a)] = a > 0.5
    for n in F3BUSY:
        a = max(amb(n, 'act:next'), amb(n, 'act:depart')); run['%s %s: 查看新订单 / 启航 C are grey while the cart works (%.2f)' % (r, n, a)] = a < 0.02
    def bordered(n, x0, x1, y0, y1):
        A_ = I[n].mean(axis=2)[:, int(x0 * s):int(x1 * s)]; mn, sd = A_.mean(axis=1), A_.std(axis=1)
        return [y for y in range(int(y0 * s), int(y1 * s)) if sd[y] < 6 and mn[y] > mn[y - 3] + 4 and mn[y] > mn[y + 3] + 4]
    for n in ('dv-ledger', 'dv-receipt', 'dv-history', 'dv-reopened-ledger'):
        for k, (x0, x1) in (('brs', (420, 1150)), ('hist', (1300, 1820))):
            b = HOT[n][k]; e = bordered(n, x0, x1, b[1] / s - 14, b[3] / s + 14)
            run['%s %s: %s sits on the bordered box %s (hot %d-%d)' % (r, n, k, e, b[1], b[3])] = len(e) >= 2 and abs(e[0] - b[1]) <= 3 * s + 1 and abs(e[-1] - b[3]) <= 3 * s + 1
    for n, hb in HOT.items(): run['%s %s: hot areas inside the frame' % (r, n)] = all(b[0] >= 0 and b[1] >= 0 and b[2] <= 1920 * s and b[3] <= int(r) for b in hb.values())
    OUT['hot'][r] = HOT
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'o362.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(res, open(os.path.join(W, 'o362-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('O362 checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
