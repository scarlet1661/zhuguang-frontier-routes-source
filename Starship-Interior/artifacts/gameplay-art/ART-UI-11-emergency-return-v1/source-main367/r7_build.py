# ART-UI-11 MAIN367 (Claude): frames of the session with the crew / drive command failure and recovery branches. No new picture: every frame is a
# file of a frozen package referenced by path (SHA = its SHA256SUMS): main line from staging-main363, 派人档 from 柜内 1 件 on from staging-main364,
# 派人档 受损 → 船坞 from staging-main366. A failed command leaves the page as it was, so its state shows the same frame with the source-derived
# notice in the sample box (ART-UI-11-crew-entry-main367.json failureCases); the real notice placement waits for the Session367 captures.
# Hot areas: the packages' own; plus 靠港 F2 on the F3 crew frames (c-equipped / c-arrived), the same tab-strip box as c-patched, checked here.
# Usage: python r7_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
ROOT, W, K = sys.argv[1:4]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
run = {}
def ck(k, v): run[k] = bool(v)
OUT = {'generator': 'r7_build.py', 'images': {}, 'hot': {'720': {}, '1080': {}}}
os.makedirs(os.path.join(W, 'data'), exist_ok=True)
PK = {'staging-main363': ('7ccbf2bf5c457e792c101ba7a1a21dafc640469fc0bf35340c6d78c8d202abd0', 'rr.json'),
      'staging-main364': ('31fb21772b678c10e772bc2e096ae26e1c3861f5f503dfcbe43151367a1b440a', 'r4.json'),
      'staging-main366': ('f174a20339288eb09ca9859a3bdd1ea22b6bf674d52e36f71b2db393e7f8218c', 'r6.json')}
I = {'720': {}, '1080': {}}
for pkg, (want, data) in PK.items():
    P = os.path.join(K, pkg); ck('%s frozen (SHA256SUMS %s…)' % (pkg, want[:8]), sha(os.path.join(P, 'SHA256SUMS.txt')) == want)
    SUMS = {l[66:]: l[:64] for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()}; X = json.load(open(os.path.join(P, 'data', data), encoding='utf-8'))
    for f, m in X['images'].items():
        if 'ref' in m: continue                                                                     # a file of an older package: taken from that package itself
        key, t = f[:-4].rsplit('-', 1); h = sha(os.path.join(P, 'player', f))
        ck('%s %s: %s frame by path, SHA = its SHA256SUMS' % (t, key, pkg), h == SUMS['player/' + f])
        OUT['images'][f] = dict(m, ref='../%s/player/%s' % (pkg, f), sha256=h, package=pkg); OUT['hot'][t][key] = X['hot'][t].get(key, {})
        I[t][key] = np.asarray(Image.open(os.path.join(P, 'player', f)).convert('RGB')).astype(float)
    OUT[pkg] = {'sha256sums': want}
n = {p: sum(1 for m in OUT['images'].values() if m['package'] == p) for p in PK}
ck('frames: 363 main line 30, 364 派人档 18, 366 派人档 前段 14 (%s)' % n, n == {'staging-main363': 30, 'staging-main364': 18, 'staging-main366': 14})
OUT['staging-main364']['crewSaves'] = json.load(open(os.path.join(K, 'staging-main364', 'data', 'r4.json'), encoding='utf-8'))['crewSaves']
for t in ('720', '1080'):
    f2 = OUT['hot'][t]['c-patched']['tab:F2']
    for n_ in ('c-equipped', 'c-arrived'):
        OUT['hot'][t][n_] = dict(OUT['hot'][t][n_], **{'tab:F2': f2})
        a = I[t][n_][f2[1]:f2[3], f2[0]:f2[2]].mean(axis=2); b = I[t]['c-patched'][f2[1]:f2[3], f2[0]:f2[2]].mean(axis=2)
        ck('%s %s: 靠港 F2 tab box is the same tab strip as c-patched (|d| %.1f)' % (t, n_, float(np.abs(a - b).mean())), float(np.abs(a - b).mean()) < 12 and f2[1] < 80 * int(t) / 1080)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'r7.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(res, open(os.path.join(W, 'r7-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('R7 checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
