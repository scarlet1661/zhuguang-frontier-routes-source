# ART-WORLD-03 P1 (Claude): read-only, fail-stop check of one terrain LOD set against the P1 preparation data. Usable now on the frozen
# P0 FBX as the LOD0 baseline and later on every P1 LOD export. Never writes anywhere but the report (outside prep-p1 and staging-p0).
# Usage: python w03p1_lodcheck.py --lod N --fbx DIR --prep PREP --p0 STAGING_P0 --root 游戏 --report OUT.json [--mode p0-baseline|p1] [--mutate none|locked|budget|paint|normal]
#   DIR holds <unit>_LOD<N>.fbx (or <unit>.fbx for N = 0). --mutate applies an in-memory defect for the negative self-tests (files untouched).
import sys, os, json, math, argparse, hashlib
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('--lod', type=int, required=True); ap.add_argument('--fbx', required=True); ap.add_argument('--prep', required=True)
ap.add_argument('--p0', required=True); ap.add_argument('--root', required=True); ap.add_argument('--report', required=True)
ap.add_argument('--mode', default='p1', choices=('p0-baseline', 'p1')); ap.add_argument('--mutate', default='none', choices=('none', 'locked', 'budget', 'paint', 'normal'))
A = ap.parse_args(); PREP, P0, REP = (os.path.abspath(x) for x in (A.prep, A.p0, A.report))
for d in (PREP, P0):
    if os.path.commonpath([d, REP]) == d:
        raise SystemExit('the report must be written outside %s' % d)
sys.path.insert(0, os.path.join(P0, 'source')); sys.dont_write_bytecode = True
import w03_kit as K, w03_verify as VF, fbx_raw as FR
FROZEN_P0 = 'd9e6c04315d528c1dfa86cad5fa43518930d13b3561b859e298cd7dcd8d08de0'
J = lambda n: json.load(open(os.path.join(PREP, 'data', n), encoding='utf-8'))
LB, BE, SN, LP = J('locked-borders-lod.json'), J('bench-edges.json'), J('seam-normals.json'), J('lod-plan.json')
R = []


def chk(name, ok, detail, enforced=True):
    R.append({'check': name, 'ok': bool(ok), 'enforced': enforced, 'detail': detail})
    print('%-22s %s %s' % (name, ('OK  ' if ok else 'FAIL') if enforced else 'INFO', json.dumps(detail, ensure_ascii=False, default=str)[:200]), flush=True)


sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
chk('inputsPinned', sha(os.path.join(P0, 'SHA256SUMS')) == FROZEN_P0 == LB['source']['SHA256SUMS'], {'p0SHA256SUMS': FROZEN_P0})
UNITS = list(LB['lockedNodesB']); U = {}
for n in UNITS:
    p = os.path.join(A.fbx, '%s_LOD%d.fbx' % (n, A.lod))
    p = p if os.path.isfile(p) else os.path.join(A.fbx, n + '.fbx') if A.lod == 0 else p
    if not os.path.isfile(p):
        continue
    m = FR.model_mesh(p, n); raw = np.array(m['vertices']); F = np.array(m['polygons']); Nr = np.array(list(m['normals'].values())[0])
    U[n] = {'rec': {'unit': n, 'group': 'nearTerrain' if 'Near' in n else 'farTerrain', 'slots': ['terrain']}, 'V': np.c_[-raw[:, 1], raw[:, 0], raw[:, 2]], 'F': F,
            'S': np.zeros(len(F), int), 'N': np.c_[-Nr[:, 1], Nr[:, 0], Nr[:, 2]].reshape(-1, 3, 3)}
chk('unitsPresent', len(U) == 8, {'found': sorted(U)})
if len(U) != 8:
    json.dump({'ok': False, 'checks': R}, open(REP, 'w', encoding='utf-8'), indent=1); sys.exit(1)
# in-memory defects for the negative self-tests
if A.mutate == 'locked':
    v = np.array(LB['lockedNodesB']['SM_W03_Near_SW'][5]); k = np.nonzero((U['SM_W03_Near_SW']['V'] == v).all(1))[0][0]; U['SM_W03_Near_SW']['V'][k, 2] += 0.01
elif A.mutate == 'budget':
    u = U['SM_W03_Near_SE']; u['F'] = np.vstack([u['F'], u['F'][:400]]); u['N'] = np.vstack([u['N'], u['N'][:400]]); u['S'] = np.zeros(len(u['F']), int)
elif A.mutate == 'paint':
    u = U['SM_W03_Near_SE']; k = int(np.argmin(np.hypot(u['V'][:, 0] - 150.0, u['V'][:, 1] + 30.0))); u['V'][k, 2] += 0.2
elif A.mutate == 'normal':
    s = SN['smoothNodes'][0]; n = s['units'][0]; u = U[n]; v = np.nonzero((u['V'] == np.array(s['nodeB'])).all(1))[0][0]
    t, c = [(t, c) for t in range(len(u['F'])) for c in range(3) if u['F'][t][c] == v][0]; a = math.radians(1.0)
    x, y, z = u['N'][t, c]; u['N'][t, c] = [x, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)]       # tilt 1 deg about x
# locked border nodes (bit-identical)
miss = {n: sum(1 for v in vs if not (U[n]['V'] == np.array(v)).all(1).any()) for n, vs in LB['lockedNodesB'].items()}
chk('lockedNodes', not any(miss.values()), {'missingOrMoved': miss})
# pit contours at this LOD's angular step
step = 2 ** A.lod; nw = U['SM_W03_Near_NW']['V']; key = {tuple(np.round(v, 3)) for v in nw.tolist()}; pm = {}
for kind in ('crest', 'toe'):
    lines = BE['classes']['pit'][kind]['polylinesB']; pts = [p for l in lines for p in l[::step]]
    pm[kind] = {'required': len(pts), 'missing': sum(1 for p in pts if tuple(np.round(p, 3)) not in key)}
chk('pitCrestToe', all(v['missing'] == 0 for v in pm.values()), {'lod': A.lod, 'stepsPerTurn': 180 // step, **pm})
# analytic dump / dam lines: surface height along each line (enforced for P1 only)
S = VF.Surface(U, cell=1.0); dev = {}
need = [c for c in LP['contours'] if A.lod in c['lods']]; ids = {c['id'] for c in need}
for nm, ln in BE['analyticLines'].items():
    if ('dumpTier' in nm and 'dumpTierCrestToe' not in ids and not nm.endswith('3_crest')) or (nm.startswith('dam') and 'damCrest+innerToe' not in ids):
        continue
    P = np.array(ln['pointsB']); h = S.height(P[:, :2]); ok = np.isfinite(h); dev[nm] = round(float(np.abs(h[ok] - P[ok, 2]).max()), 3) if ok.any() else None
tol = 0.25 if A.lod <= 1 else 1.0
chk('analyticLines', all(v is not None and v <= tol for v in dev.values()), {'toleranceM': tol, 'maxVerticalDeviationM': dev}, enforced=A.mode == 'p1')
# budgets
bud = {u['unit']: u['LOD%d' % A.lod] for u in LP['units']}; over = {n: (len(U[n]['F']), bud[n]) for n in U if len(U[n]['F']) > bud[n]}
chk('budget', not over, {'lod': A.lod, 'over': over, 'total': sum(len(u['F']) for u in U.values())})
ok, det = VF.watertight(U); chk('watertight', ok, det)
pr = K.raw_mesh(os.path.join(P0, 'fbx', 'SM_W03_GroundPaint.fbx')); UP = dict(U); UP['SM_W03_GroundPaint'] = {'rec': {'unit': 'SM_W03_GroundPaint', 'group': 'paint'}, 'V': pr['B'], 'F': np.array(pr['polys'])}
ok, det = VF.paint_above(UP, S); chk('paintGap', ok, det)
G = K.Ground(A.root); ok, det = VF.preserved_flat(U, G); chk('preservedGG', ok, det)
ok, det = VF.keepout_hits(U, K.keepouts(A.root)); chk('keepouts', ok, det)
# seam normals at smooth locked nodes: every corner normal within 0.1 deg of the reference
worst = 0.0; nodes = {tuple(s['nodeB']): np.array(s['normalB']) for s in SN['smoothNodes']}
for n, u in U.items():
    Vt = {tuple(v): i for i, v in enumerate(u['V'].tolist())}; inv = {}
    for k, i in enumerate(u['F'].ravel().tolist()):
        inv.setdefault(i, []).append(k)
    NN = u['N'].reshape(-1, 3)
    for p, ref in nodes.items():
        i = Vt.get(p)
        for k in (inv.get(i, []) if i is not None else []):
            nn = NN[k] / np.linalg.norm(NN[k]); worst = max(worst, math.degrees(math.acos(min(1.0, float(nn @ ref) / np.linalg.norm(ref)))))
chk('seamNormals', worst <= 0.1, {'smoothLockedNodes': len(nodes), 'worstDeg': round(worst, 4), 'toleranceDeg': 0.1, 'creaseNodes': len(SN['creaseNodes'])})
ok1, d1 = VF.upward(U); ok2, d2 = VF.ue_degenerate(U); chk('facesUpUeDegenerate', ok1 and ok2, {'down': d1, 'ueDropped': d2})
ok = all(r['ok'] for r in R if r['enforced'])
json.dump({'lod': A.lod, 'mode': A.mode, 'mutate': A.mutate, 'ok': ok, 'checks': R}, open(REP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=str)
print('W03P1_LODCHECK', 'OK' if ok else 'FAILED', 'lod', A.lod, A.mode, A.mutate, flush=True)
sys.exit(0 if ok else 1)
