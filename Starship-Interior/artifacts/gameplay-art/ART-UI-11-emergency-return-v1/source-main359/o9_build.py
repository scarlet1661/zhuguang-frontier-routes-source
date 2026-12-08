# ART-UI-11 MAIN359 (Claude): the 远望站 next order on the Orders359 originals (ART-UI-11-relay-orders-main359-review.json, 14:11;
# Orders359/originals-for-claude.json, 20 images, SHA checked; the receipt's replacementMap names the same files). Byte copies:
#   rn-orders-default (边境补给 selected), rn-orders-bulk (工程物资 selected), rn-accept-failed (接单未保存 · 重试接单, E359-02), rn-taken,
#   rn-loading-why (还要装 12 U。), rn-returning (搬运车归位后可启航。), rn-ready (已归位, 启航 C), rn-departed (F1, 自动离站 → 启明港).
# Derived (plain state = the original with its toast box taken back from rn-ready, the same F3 page, checked around the box):
#   d-rn-loading, d-rn-returning. rn-orders-relief is the same page as rn-orders-default; rn-reopened (cross-process reload) is not on the
#   through-line: both stay unused. Hot areas: the 357r2 远望站 list / 已接单 hot (same widget and layout), checked on the originals.
# Usage: python o9_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
ROOT, W, K = sys.argv[1:4]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab')
REV = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-relay-orders-main359-review.json'); RV = json.load(open(REV, encoding='utf-8'))
assert RV['packageSha256sums'].startswith('1f4b09dd') and not RV['blockingAuthorRepairs'] and [c['id'] for c in RV['clarifications']] == ['E359-01', 'E359-02']
OFF = {o['id']: o for o in RV['runtime']['localOffers']}
assert [o['id'] for o in RV['runtime']['localOffers']] == ['relief', 'bulk', 'medical', 'cold_bulk', 'greenhouse'] and RV['runtime']['defaultOrder'] == 'relief'
assert OFF['greenhouse']['destination'] == 'meadow' and not OFF['greenhouse']['acceptable'] and OFF['greenhouse']['acceptReason'] == '地区补给需求已满足。'
assert all(OFF[k]['destination'] == 'haven' and OFF[k]['acceptable'] for k in ('relief', 'bulk', 'medical', 'cold_bulk'))
assert RV['runtime']['bayUnitsAtReady'] == [8, 4, 0, 0, 0] and RV['runtime']['credits'] == 4943
OL = os.path.join(UL, 'Automation', 'Evidence', 'Orders359', 'originals-for-claude.json'); ORIG = {k.replace('\\', '/'): v for k, v in json.load(open(OL, encoding='utf-8'))['images'].items()}
assert len(ORIG) == 20
RLH = {t: json.load(open(os.path.join(K, 'staging-main357r2', 'data', 'relay-next.json'), encoding='utf-8'))['hot'][t] for t in ('720', '1080')}
NAMES = ['rn-orders-default', 'rn-orders-bulk', 'rn-orders-relief', 'rn-accept-failed', 'rn-taken', 'rn-loading-why', 'rn-returning', 'rn-ready', 'rn-departed', 'rn-reopened']
REPL = {'rl-orders': 'rn-orders-default', 'rl-taken': 'rn-taken', 'rl-loading': 'rn-loading-why', 'rl-ready': 'rn-ready', 'rl-departed': 'rn-departed', 'retry-accept': 'rn-accept-failed'}
L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)
OUT = {'generator': 'o9_build.py', 'review': {'path': os.path.relpath(REV, ROOT).replace('\\', '/'), 'sha256': sha(REV)},
       'originalsList': {'path': os.path.relpath(OL, ROOT).replace('\\', '/'), 'sha256': sha(OL)}, 'offers': RV['runtime']['localOffers'], 'images': {}, 'hot': {}}; run = {}
for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
for r in ('1080', '720'):
    s = int(r) / 1080.0; px = lambda b: [int(round(v * s)) for v in b]; I = {}
    for n in NAMES:
        rel = 'Automation/Evidence/Orders359/shipping-r2/%s/%s.png' % (r, n); p = os.path.join(UL, rel); want = ORIG[rel]
        run['%s: %s is the original listed for Claude (SHA %s…)' % (r, n, want[:8])] = sha(p) == want
        shutil.copyfile(p, os.path.join(W, 'player', '%s-%s.png' % (n, r))); I[n] = L(p)
        OUT['images']['%s-%s.png' % (n, r)] = {'native': rel, 'sha256': want}
    for k, n in REPL.items():
        m = RV['replacementMap'][r][k]; run['%s: the receipt maps %s to %s (same SHA)' % (r, k, n)] = m['path'].endswith('/%s.png' % n) and m['sha256'] == ORIG[m['path']]
    d = np.abs(I['rn-orders-default'] - I['rn-orders-relief']).max(axis=2) > 12; run['%s: rn-orders-relief is the default page again (%d px differ)' % (r, int(d.sum()))] = d.sum() < 200 * s * s
    TW = px((560, 820, 1214, 960))
    def toast_box(a, b):
        dd = np.abs(a - b).max(axis=2) > 12; yy, xx = np.nonzero(dd[TW[1]:TW[3], TW[0]:TW[2]]); m = int(round(3 * s))
        return (TW[0] + int(xx.min()) - m, TW[1] + int(yy.min()) - m, TW[0] + int(xx.max()) + 1 + m, TW[1] + int(yy.max()) + 1 + m)
    def ring(a, b, bx, k=None):
        k = k or int(round(8 * s)); mm = np.zeros(a.shape[:2], bool); mm[bx[1] - k:bx[3] + k, bx[0] - k:bx[2] + k] = True; mm[bx[1]:bx[3], bx[0]:bx[2]] = False; return float(np.abs(a - b)[mm].mean())
    def derive(name, base, src, why):
        bx = toast_box(I[base], I[src]); out = I[base].copy(); out[bx[1]:bx[3], bx[0]:bx[2]] = I[src][bx[1]:bx[3], bx[0]:bx[2]]; rg = ring(I[base], I[src], bx); I[name] = out
        Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8)).save(os.path.join(W, 'player', '%s-%s.png' % (name, r)))
        OUT['images']['%s-%s.png' % (name, r)] = {'derived': why, 'base': base, 'box': [int(v) for v in bx], 'from': src, 'ringDiff': round(rg, 3)}
        run['%s: %s = %s with the toast box %s from %s (the two agree around it, |d| %.2f)' % (r, name, base, [int(v) for v in bx], src, rg)] = rg < 1.5 and (bx[2] - bx[0]) < 520 * s
    derive('d-rn-loading', 'rn-loading-why', 'rn-ready', 'loading 12 U without the 还要装 12 U。 toast')
    derive('d-rn-returning', 'rn-returning', 'rn-ready', 'cart returning without the 搬运车归位后可启航。 toast')
    # ---- hot areas: the 357r2 远望站 list / 已接单 hot (same widget), F3 / F1 tabs and 启航
    tabs = {'tab:F1': px((32, 24, 160, 71)), 'tab:F2': px((165, 24, 293, 71)), 'tab:F3': px((298, 24, 426, 71))}; DEP = px((1249, 975, 1867, 1022))
    lst = {k: list(v) for k, v in RLH[r]['rl-orders'].items()}; tk = {k: list(v) for k, v in RLH[r]['rl-taken'].items()}
    HOT = {'rn-orders-default': dict(lst), 'rn-orders-bulk': dict(lst), 'rn-accept-failed': dict(lst), 'rn-taken': dict(tk), 'rn-departed': {}}
    for n in ('d-rn-loading', 'rn-loading-why', 'd-rn-returning', 'rn-returning', 'rn-ready'): HOT[n] = dict(tabs, **{'act:depart': DEP})
    # the list rows: the selected band of each original sits in its row's hot area
    for n, k in (('rn-orders-default', 'order:relief'), ('rn-orders-bulk', 'order:bulk'), ('rn-accept-failed', 'order:relief')):
        b = HOT[n][k]; sel = (np.abs(I[n][:, px((800, 0, 0, 0))[0]] - np.array([37, 38, 34], float)).max(axis=1) < 6); ys = np.nonzero(sel[px((0, 270, 0, 0))[1]:px((0, 580, 0, 0))[1]])[0] + px((0, 270, 0, 0))[1]
        run['%s %s: the selected band (%d-%d) is the %s row %s' % (r, n, ys.min(), ys.max(), k, b[1::2])] = b[1] - 1 <= ys.min() and ys.max() <= b[3]
    IMG = dict(I)
    for n, k in (('rn-orders-default', 'act:accept'), ('rn-orders-bulk', 'act:accept'), ('rn-accept-failed', 'act:accept'), ('rn-taken', 'act:load'), ('rn-ready', 'act:depart')):
        b = HOT[n][k]; a = amber(IMG[n][b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]).mean(); run['%s %s: %s sits on the original\'s amber primary (%.2f)' % (r, n, k, a)] = a > 0.55
    for n in ('d-rn-loading', 'rn-loading-why', 'd-rn-returning', 'rn-returning'):
        b = HOT[n]['act:depart']; a = amber(IMG[n][b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]).mean(); run['%s %s: 启航 C explains while the cart works (%.2f)' % (r, n, a)] = a < 0.02
    for n, hb in HOT.items():
        run['%s %s: hot areas inside the frame' % (r, n)] = all(b[0] >= 0 and b[1] >= 0 and b[2] <= 1920 * s and b[3] <= int(r) for b in hb.values())
    OUT['hot'][r] = HOT
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'o9.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(res, open(os.path.join(W, 'o9-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('O9 checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
