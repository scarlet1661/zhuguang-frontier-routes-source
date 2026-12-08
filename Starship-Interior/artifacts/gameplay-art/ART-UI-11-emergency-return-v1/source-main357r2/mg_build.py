# ART-UI-11 MAIN357 r2 (Claude): merged frames for E357-01 / E357-02 (ART-UI-11-trade-trip-main357-review.json, 12:55). The engineering
# originals (Orders357 shipping-r7, originals-for-claude.json, SHA checked) replace the composites and text cards of staging-main353-357;
# 麦穗 ledger lg-m is the 11-05 native of the earlier list. Where the originals only show a state with its bench toast, the plain state is
# the same original with the toast box taken back from a sibling original of the same page (the two agree around the box); one toast
# state (已成交 while loading) gets the native toast box of the comparison original. Hot areas: the earlier samples' (built on the same
# layouts), checked on the originals (each primary sits on an amber button); the 航线与船务 panel's rows are measured on its original.
# Usage: python mg_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
ROOT, W, K = sys.argv[1:4]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab')
REV = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-trade-trip-main357-review.json'); RV = json.load(open(REV, encoding='utf-8'))
assert RV['measurements']['purchaseTotal'] == 597 and [r['id'] for r in RV['revisions']] == ['E357-01', 'E357-02'] and not RV['blockingAuthorRepairs']
OL = os.path.join(UL, 'Automation', 'Evidence', 'Orders357', 'originals-for-claude.json'); ORIG = {k.replace('\\', '/'): v for k, v in json.load(open(OL, encoding='utf-8'))['images'].items()}
LGM = {'1080': ('Automation/Evidence/ShippingAcceptance/20261105-121159-playable273-meadowledger1080-12ab74a4/lg-m.png', '2981e3b40629bb3dbcb324383c04f0a0d20e4571ae10cc803b7b67b7dcf85b0e'),
       '720': ('Automation/Evidence/ShippingAcceptance/20261105-121336-playable273-meadowledger720-11f7d9bf/lg-m.png', '912631f4388e0fe5d4e87255a3507a695a07ccc67941cbcf5efd646d59e017ba')}
H6 = {t: json.load(open(os.path.join(K, 'staging-main356r1', 'data', 'next-order-states.json'), encoding='utf-8'))['hot'][t] for t in ('720', '1080')}
H7 = {t: json.load(open(os.path.join(K, 'staging-main357', 'data', 'trade-trip-states.json'), encoding='utf-8'))['hot'][t] for t in ('720', '1080')}
MEADOW = ['nx-orders-a', 'nx-orders-b', 'nx-taken', 'nx-loading-why', 'nx-ready', 'nx-departed', 'hv-arrive', 'hv-save-failed', 'hv-unloading-why', 'hv-in-transit',
          'hv-returning-why', 'hv-unloaded', 'hv-f2-yard', 'hv-ledger', 'hv-history', 'hv-work-before-next', 'hv-next-orders', 'hv-trade', 'hv-trade-buy', 'hv-trade-done',
          'tr-compare', 'tr-helm-wait', 'tr-helm-wait-why', 'hv-parts-loading', 'hv-parts-ready', 'tr-helm', 'tr-route', 'tr-helm-meadow', 'tr-departed', 'tr-route-departed']
RELIEF = ['nx-orders-b', 'nx-taken', 'nx-loading-why', 'nx-ready', 'nx-departed']
for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
OUT = {'generator': 'mg_build.py', 'review': {'path': os.path.relpath(REV, ROOT).replace('\\', '/'), 'sha256': sha(REV)},
       'originalsList': {'path': os.path.relpath(OL, ROOT).replace('\\', '/'), 'sha256': sha(OL)}, 'images': {}, 'hot': {}}
run = {}
def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)
for r in ('1080', '720'):
    s = int(r) / 1080.0; px = lambda b: [int(round(v * s)) for v in b]; IM = {}
    def native(name, rel):
        p = os.path.join(UL, rel); want = ORIG.get(rel) if not name.startswith('lg-m') else LGM[r][1]
        run['%s: %s is the original listed for Claude (SHA %s…)' % (r, name, want[:8])] = sha(p) == want
        shutil.copyfile(p, os.path.join(W, 'player', '%s-%s.png' % (name, r))); IM[name] = L(p)
        OUT['images']['%s-%s.png' % (name, r)] = {'native': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': want}
    for n in MEADOW: native(n, 'Automation/Evidence/Orders357/shipping-r7/%s/meadow_return/%s.png' % (r, n))
    for n in RELIEF: native('r-' + n, 'Automation/Evidence/Orders357/shipping-r7/%s/relief/%s.png' % (r, n))
    native('lg-m', LGM[r][0])
    # ---- toast handling on originals of one page: the toast box is where the two differ inside the toast band
    TW = px((560, 820, 1214, 960))                                                                                 # the mid panel only: the right column differs anyway
    def toast_box(a, b):
        d = np.abs(a - b).max(axis=2) > 12; sub = d[TW[1]:TW[3], TW[0]:TW[2]]; yy, xx = np.nonzero(sub); m = int(round(3 * s))
        return (TW[0] + int(xx.min()) - m, TW[1] + int(yy.min()) - m, TW[0] + int(xx.max()) + 1 + m, TW[1] + int(yy.max()) + 1 + m)
    def ring(a, b, bx, k=None):
        k = k or int(round(8 * s)); m = np.zeros(a.shape[:2], bool); m[bx[1] - k:bx[3] + k, bx[0] - k:bx[2] + k] = True; m[bx[1]:bx[3], bx[0]:bx[2]] = False
        return float(np.abs(a - b)[m].mean())
    def derive(name, base, src, toast_from, toast_vs, why):
        bx = toast_box(IM[toast_from], IM[toast_vs]); out = IM[base].copy(); out[bx[1]:bx[3], bx[0]:bx[2]] = IM[src][bx[1]:bx[3], bx[0]:bx[2]]
        rg = ring(IM[base], IM[src], bx); IM[name] = out
        Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8)).save(os.path.join(W, 'player', '%s-%s.png' % (name, r)))
        OUT['images']['%s-%s.png' % (name, r)] = {'derived': why, 'base': base, 'box': [int(v) for v in bx], 'from': src, 'ringDiff': round(rg, 3)}
        run['%s: %s = %s with the toast box %s from %s (the two agree around it, |d| %.2f)' % (r, name, base, [int(v) for v in bx], src, rg)] = rg < 1.5 and (bx[2] - bx[0]) < 520 * s
    derive('d-nx-loading', 'nx-loading-why', 'nx-ready', 'nx-loading-why', 'nx-ready', 'loading without the 还要装 8 U。 toast')
    derive('d-r-nx-loading', 'r-nx-loading-why', 'r-nx-ready', 'r-nx-loading-why', 'r-nx-ready', 'loading without the 还要装 12 U。 toast')
    derive('d-hv-unloading', 'hv-unloading-why', 'hv-unloaded', 'hv-unloading-why', 'hv-unloaded', 'unloading started, without the 还要卸 8 U。 toast')
    derive('d-hv-in-transit', 'hv-in-transit', 'hv-unloaded', 'hv-in-transit', 'hv-unloaded', 'cart carrying, without the 还要卸 8 U。 toast')
    derive('d-hv-returning', 'hv-returning-why', 'hv-unloaded', 'hv-returning-why', 'hv-unloaded', 'cart returning, without the 搬运车归位后可启航。 toast')
    derive('d-tr-compare', 'tr-compare', 'hv-trade-done', 'tr-compare', 'hv-trade-done', 'comparison open without the 装卸进行中 toast')
    derive('d-hv-trade-done-why', 'hv-trade-done', 'tr-compare', 'tr-compare', 'hv-trade-done', 'the receipt with the native 装卸进行中 toast')
    # ---- hot areas
    tabs = {'tab:F1': px((32, 24, 160, 71)), 'tab:F2': px((165, 24, 293, 71)), 'tab:F3': px((298, 24, 426, 71))}
    h6, h7 = H6[r], H7[r]; HOT = {}
    for n, src in (('lg-m', h6['lg-m']), ('nx-orders-a', h6['nx-orders']), ('nx-orders-b', h6['nx-orders-b']), ('nx-taken', h6['nx-taken-a']), ('r-nx-taken', h6['nx-taken-b']),
                   ('d-nx-loading', h6['nx-loading']), ('nx-loading-why', h6['nx-loading']), ('d-r-nx-loading', h6['nx-loading']), ('r-nx-loading-why', h6['nx-loading']),
                   ('nx-ready', h6['nx-ready']), ('r-nx-ready', h6['nx-ready']), ('hv-arrive', h6['hv-arrive']), ('d-hv-unloading', h6['hv-unloading']),
                   ('hv-unloading-why', h6['hv-unloading']), ('hv-in-transit', h6['hv-unloading']), ('hv-returning-why', h6['hv-unloading']), ('hv-unloaded', h6['hv-unloaded']),
                   ('d-hv-in-transit', h6['hv-unloading']), ('d-hv-returning', h6['hv-unloading']),
                   ('hv-work-before-next', h6['hv-unloaded']), ('hv-ledger', h6['hv-ledger']), ('hv-history', h6['hv-ledger']), ('hv-next-orders', h6['hv-orders-a']),
                   ('hv-trade', h7['hv-trade']), ('hv-trade-buy', h7['hv-trade-buy']), ('hv-trade-done', h7['tr-bought']), ('d-hv-trade-done-why', h7['tr-bought']),
                   ('d-tr-compare', h7['tr-compare']), ('tr-compare', h7['tr-compare']), ('tr-helm-wait', h7['tr-helm-wait']), ('tr-helm-wait-why', h7['tr-helm-wait']),
                   ('tr-helm', h7['tr-helm']), ('tr-helm-meadow', h7['tr-helm-meadow']), ('nx-departed', {}), ('r-nx-departed', {}), ('tr-departed', {}), ('tr-route-departed', {})):
        HOT[n] = {k: list(v) for k, v in src.items()}
    for n in ('hv-unloaded', 'hv-work-before-next'): HOT[n]['tab:F2'] = tabs['tab:F2']
    for n in ('hv-trade-done', 'd-hv-trade-done-why', 'd-tr-compare', 'tr-compare', 'tr-helm-wait', 'tr-helm-wait-why', 'tr-helm'): HOT[n]['tab:F3'] = tabs['tab:F3']
    for n in ('hv-parts-loading', 'hv-parts-ready'): HOT[n] = {'act:depart': list(h6['nx-ready']['act:depart']), 'tab:F1': tabs['tab:F1']}
    yq = amber(IM['hv-f2-yard']); yy, xx = np.nonzero(yq[px((0, 880, 0, 0))[1]:, px((1240, 0, 0, 0))[0]:])
    HOT['hv-f2-yard'] = dict({k: v for k, v in h6['hv-ledger'].items() if k.startswith('nav:') or k == 'tab:F3'},
                             **{'yard:quote': [px((1240, 0, 0, 0))[0] + int(xx.min()), px((0, 880, 0, 0))[1] + int(yy.min()), px((1240, 0, 0, 0))[0] + int(xx.max()) + 1, px((0, 880, 0, 0))[1] + int(yy.max()) + 1]})
    ROUTE = {'svc:risk': (227, 273), 'port:haven': (322, 369), 'port:relay': (377, 423), 'port:meadow': (431, 477), 'port:agri_surface': (485, 557), 'port:mine_surface': (566, 638),
             'route:info': (647, 693), 'act:depart': (701, 747), 'act:stop': (755, 801), 'act:leave': (809, 855)}
    HOT['tr-route'] = {k: px((1522, y0, 1873, y1)) for k, (y0, y1) in ROUTE.items()}
    for k, b in (('svc:orders', (1641, 48, 1755, 114)), ('svc:market', (1759, 48, 1871, 114)), ('svc:upgrades', (1524, 118, 1637, 184)), ('svc:crew', (1641, 118, 1755, 184)),
                 ('svc:ledger', (1759, 118, 1871, 184))): HOT['tr-route'][k] = px(b)
    # route rows: each measured rect's top and bottom edge rows are brighter than the row inside (a box edge on the original)
    lr = IM['tr-route'].mean(axis=2); ok = []
    for k, (y0, y1) in ROUTE.items():
        Y0, Y1 = int(round(y0 * s)), int(round(y1 * s)); xs = slice(px((1540, 0, 0, 0))[0], px((1860, 0, 0, 0))[0])
        e0 = max(lr[y, xs].mean() for y in range(Y0 - 2, Y0 + 3)); e1 = max(lr[y, xs].mean() for y in range(Y1 - 3, Y1 + 2)); mid = lr[Y0 + int(round(5 * s)), xs].mean()   # a row inside the box above its text
        ok.append(e0 > mid + 3 and e1 > mid + 3)
    run['%s: the 航线与船务 rows sit on the original\'s button boxes (%d / %d)' % (r, sum(ok), len(ok))] = all(ok)
    PRIM = {'nx-orders-a': 'act:accept', 'nx-orders-b': 'act:accept', 'r-nx-orders-b': None, 'nx-taken': 'act:load', 'r-nx-taken': 'act:load', 'nx-ready': 'act:depart',
            'r-nx-ready': 'act:depart', 'hv-arrive': 'act:deliver', 'hv-unloaded': 'act:next', 'hv-work-before-next': 'act:next', 'hv-next-orders': 'act:accept',
            'hv-trade': 'trade:buy', 'hv-trade-buy': 'trade:confirm', 'hv-parts-ready': 'act:depart', 'tr-helm': 'act:depart', 'tr-helm-meadow': 'act:depart', 'hv-f2-yard': 'yard:quote'}
    for n, k in PRIM.items():
        if not k: continue
        b = HOT[n][k]; a = amber(IM[n][b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]).mean()
        run['%s %s: %s sits on the original\'s amber primary (%.2f)' % (r, n, k, a)] = a > 0.55
    for n in ('d-nx-loading', 'd-r-nx-loading', 'd-hv-unloading', 'd-hv-in-transit', 'd-hv-returning', 'hv-parts-loading', 'tr-helm-wait', 'hv-trade-done', 'd-tr-compare'):
        b = next(iter(v for k, v in HOT[n].items() if k in ('act:depart', 'trade:buy'))); a = amber(IM[n][b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]).mean()
        run['%s %s: no primary while the cart works (%.2f amber)' % (r, n, a)] = a < 0.02
    for n, hb in HOT.items():
        run['%s %s: hot areas inside the frame' % (r, n)] = all(b[0] >= 0 and b[1] >= 0 and b[2] <= 1920 * s and b[3] <= int(r) for b in hb.values())
    OUT['hot'][r] = HOT
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'merge.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(res, open(os.path.join(W, 'mg-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('MG checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
