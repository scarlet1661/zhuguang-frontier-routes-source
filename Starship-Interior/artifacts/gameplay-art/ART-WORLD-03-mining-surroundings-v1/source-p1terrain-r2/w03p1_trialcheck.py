# ART-WORLD-03 P1 terrain trial (Claude): read-only, fail-stop checks that w03p1_lodcheck.py does not cover, on the trial FBX of all
# three LODs together. Never writes anywhere but the report (outside staging-p0, prep-p1 and staging-p1-material-sample).
#   borderIdentity   every chunk has the same border edges (float32 coordinates) in LOD0, LOD1 and LOD2: any LOD mix is crack-free
#   heightVsLod0     LOD1 / LOD2 against LOD0 on a dense plan raster (near 1 m, far 8 m cell centres), not just at vertices:
#                    natural ground within the prep budget (near 0.3 / 1.2 m, far 2 / 8 m), works (dump / ramp / dam) within the
#                    analytic-line tolerance (0.25 / 1.0 m), flat zones within 5 mm; pit block excluded (own checks below)
#                    r2 (MAIN277 b): the far rows are information only - far LODs are governed by the screen-error switch
#                    (w03p1_switch_check.py), not by a 2 / 8 m height budget; near rows stay enforced
#   pitChords        crest / toe chords of the kept spiral steps against the 180-step spiral: lateral <= 0.25 m (LOD1) / 1.0 m (LOD2)
#   pitFaceAngle     every pit face triangle (slope > 45 deg inside the rim) within 64 - 76 deg
#   shijiCrest       石脊 crest line points: LOD surface height within 2 m (LOD1) / 8 m (LOD2) of the P0 crest
#   lod0VsFormula    information: LOD0 against the P0 height function on the near raster (natural / works / flat)
# Usage: python w03p1_trialcheck.py --fbx DIR --prep PREP --p0 STAGING_P0 --root 游戏 --report OUT.json [--mutate none|border|height|pitface]
import sys, os, json, math, argparse
import numpy as np
ap = argparse.ArgumentParser()
for a in ('fbx', 'prep', 'p0', 'root', 'report'):
    ap.add_argument('--' + a, required=True)
ap.add_argument('--mutate', default='none', choices=('none', 'border', 'height', 'pitface')); A = ap.parse_args()
PREP, P0 = os.path.realpath(A.prep), os.path.realpath(A.p0); MAT = os.path.join(os.path.dirname(P0), 'staging-p1-material-sample')
REP = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(A.report))), os.path.basename(A.report))
for d in (PREP, P0, os.path.realpath(MAT)):
    if os.path.normcase(os.path.commonpath([d, REP])) == os.path.normcase(d):
        raise SystemExit('the report must be written outside %s' % d)
sys.path.insert(0, os.path.join(P0, 'source')); sys.dont_write_bytecode = True
import w03_kit as K, w03_verify as VF, fbx_raw as FR
CFG = json.load(open(os.path.join(PREP, 'config', 'p1_params.json'), encoding='utf-8')); BE = json.load(open(os.path.join(PREP, 'data', 'bench-edges.json'), encoding='utf-8'))
G = K.Ground(A.root); R = []
UNITS = ['SM_W03_Near_SW', 'SM_W03_Near_SE', 'SM_W03_Near_NW', 'SM_W03_Near_NE', 'SM_W03_Far_S', 'SM_W03_Far_E', 'SM_W03_Far_N', 'SM_W03_Far_W']


def chk(name, ok, detail, enforced=True):
    R.append({'check': name, 'ok': bool(ok), 'enforced': enforced, 'detail': detail})
    print('%-16s %s %s' % (name, ('OK  ' if ok else 'FAIL') if enforced else 'INFO', json.dumps(detail, ensure_ascii=False, default=str)[:260]), flush=True)


def load(lod):
    U = {}
    for n in UNITS:
        m = FR.model_mesh(os.path.join(A.fbx, '%s_LOD%d.fbx' % (n, lod)), n); raw = np.array(m['vertices'])
        F = np.array(m['polygons']); U[n] = {'rec': {'unit': n, 'group': 'nearTerrain' if 'Near' in n else 'farTerrain', 'slots': ['terrain']},
                                             'V': np.c_[-raw[:, 1], raw[:, 0], raw[:, 2]], 'F': F, 'S': np.zeros(len(F), int)}
    return U


L = [load(k) for k in (0, 1, 2)]
if A.mutate == 'border':                                   # move one LOD1 border node by 1 cm (in memory)
    u = L[1]['SM_W03_Near_SE']; E = np.sort(np.vstack([u['F'][:, [0, 1]], u['F'][:, [1, 2]], u['F'][:, [2, 0]]]), 1); ue, c = np.unique(E, axis=0, return_counts=True)
    u['V'][int(ue[c == 1][3, 0]), 0] += 0.01
elif A.mutate == 'height':                                 # lift one interior LOD2 vertex of natural ground by 2 m
    u = L[2]['SM_W03_Near_SW']; k = int(np.argmin(np.hypot(u['V'][:, 0] + 420.0, u['V'][:, 1] + 300.0))); u['V'][k, 2] += 2.0
elif A.mutate == 'pitface':                                # push one pit toe vertex 4 m outwards, under its face: the face steepens past 76 deg
    u = L[1]['SM_W03_Near_NW']; rho, _ = K.pit_local(u['V'][:, :2]); k = int(np.nonzero((rho < K.PIT['rho0'] - 40) & (u['V'][:, 2] < -60))[0][0])
    c = np.array(K.PIT['c']); d = u['V'][k, :2] - c; u['V'][k, :2] += 4.0 * d / np.linalg.norm(d)
# ---- border identity across LODs
bd = {}
for n in UNITS:
    sets = []
    for U in L:
        u = U[n]; E = np.vstack([u['F'][:, [0, 1]], u['F'][:, [1, 2]], u['F'][:, [2, 0]]]); s = np.sort(E, 1); ue, c = np.unique(s, axis=0, return_counts=True)
        V32 = u['V'].astype(np.float32); sets.append({tuple(sorted((tuple(V32[a].tolist()), tuple(V32[b].tolist())))) for a, b in ue[c == 1]})
    bd[n] = {'edges': len(sets[0]), 'lod1Differs': len(sets[0] ^ sets[1]), 'lod2Differs': len(sets[0] ^ sets[2])}
chk('borderIdentity', all(v['lod1Differs'] == 0 and v['lod2Differs'] == 0 for v in bd.values()), bd)
# ---- dense height comparison
blk = K.PIT['block']; bx0, bx1, by0, by1 = (K.grid_x(k) for k in blk)
CN, CF = 1.0, 8.0                                          # raster cells: finer than and offset from the builder's 2 m / 16 m lattices
SN = [VF.Surface(U, half=K.NEAR, cell=CN, groups=('nearTerrain',)) for U in L]
SF = [VF.Surface(U, half=K.FAR, cell=CF, groups=('farTerrain',)) for U in L]
n = SN[0].n; c = (np.arange(n) + 0.5) * CN - K.NEAR; X, Y = np.meshgrid(c, c); PN = np.c_[X.ravel(), Y.ravel()]
inpit = (PN[:, 0] > bx0 - 2) & (PN[:, 0] < bx1 + 2) & (PN[:, 1] > by0 - 2) & (PN[:, 1] < by1 + 2)
Rr = K.DUMP_RAMP; a, b = np.array(Rr['a']), np.array(Rr['b']); Ln = np.linalg.norm(b - a); uu = (b - a) / Ln; s = (PN - a) @ uu
works = (K.rrect_sdf(PN, K.DUMP['c'], K.DUMP['half'], K.DUMP['corner']) < 20) | ((np.abs((PN - a) @ np.array([-uu[1], uu[0]])) < Rr['hw'] + 40) & (s > -10) & (s < Ln + 10))
works |= np.abs(K.poly_dist(PN, G.pond)) < K.DAM['flat'] + K.DAM['rise'] + K.DAM['crest'] + K.DAM['fall'] + 6
# flat = must not change at all: one grid cell inside the 12 m preserved margin and inside the graded pit apron (LOD0 itself bends
# within one cell of those edges, like P0); the dam is works, not flat
flat = ((G.zone_distance(PN) <= K.FLAT_IN - K.CELL / 2) | (G.pit_rim_distance(PN) <= K.PIT_APRON[0] - K.CELL)) & ~works
cls = np.where(inpit, 'pit', np.where(flat, 'flat', np.where(works, 'works', 'natural')))
budget = {'natural': CFG['heightErrorBudgetM']['near'], 'works': [0.0] + CFG['analyticLineToleranceM'][1:], 'flat': [0.0, 0.005, 0.005]}
hz = {}; z0 = SN[0].z.ravel()
for lod in (1, 2):
    d = np.abs(SN[lod].z.ravel() - z0); out = {}
    for k in ('natural', 'works', 'flat'):
        m = (cls == k) & np.isfinite(d); i = np.nonzero(m)[0][int(np.argmax(d[m]))]
        out[k] = {'cells': int(m.sum()), 'maxM': round(float(d[i]), 3), 'p99M': round(float(np.percentile(d[m], 99)), 3), 'budgetM': budget[k][lod], 'atB': PN[i].tolist()}
    df = np.abs(SF[lod].z - SF[0].z); nf = SF[0].n; cf = (np.arange(nf) + 0.5) * CF - K.FAR; XF, YF = np.meshgrid(cf, cf)
    far = np.isfinite(df) & ((np.abs(XF) > K.NEAR + 8) | (np.abs(YF) > K.NEAR + 8))           # far raster cells clear of the near square
    jf, if_ = np.unravel_index(np.argmax(np.where(far, df, -1.0)), df.shape)
    out['far'] = {'cells': int(far.sum()), 'maxM': round(float(df[far].max()), 3), 'p99M': round(float(np.percentile(df[far], 99)), 3), 'budgetM': CFG['heightErrorBudgetM']['far'][lod],
                  'atB': [float(XF[jf, if_]), float(YF[jf, if_])]}
    hz['LOD%d' % lod] = out
for o in hz.values():
    o['far']['enforced'] = False; o['far']['note'] = 'information: far LODs follow the MAIN277 screen-error switch (w03p1_switch_check.py)'
chk('heightVsLod0', all(v['maxM'] <= v['budgetM'] + 1e-9 for o in hz.values() for k, v in o.items() if k != 'far'), hz)
# ---- pit chords and face angles
ring, th0, delta = K.pit_block(); Kn = len(ring); Jn = K.PIT['turns'] * Kn; jj = np.arange(Jn + 1); ph = 2 * np.pi * (jj // Kn) + delta[jj % Kn]
ang = th0 + K.PIT['dir'] * np.mod(ph, 2 * np.pi); rho_o = K.PIT['rho0'] - K.PIT['P'] * ph / (2 * np.pi); Bp, Pp = K.PIT['B'], K.PIT['P']
lines = {'toe(O)': K.pit_point(rho_o, ang), 'crest(N)': K.pit_point(rho_o - Bp, ang),
         'rimSpiral': K.pit_point(K.PIT['rho0'] - Bp * ph[:Kn + 1] / (2 * np.pi), ang[:Kn + 1]),
         'floorLoop': K.pit_point(rho_o[Jn - Kn:] - Bp - (Pp - Bp) * (ph[Jn] - ph[Jn - Kn:]) / (2 * np.pi), ang[Jn - Kn:])}
lat = CFG['pit']['crestToeLateralToleranceM']; pc = {}
for lod in (1, 2):                                         # the kept steps are read from the mesh itself (a vertex within 1 cm)
    u = L[lod]['SM_W03_Near_NW']; cell = {}
    for p in u['V'][:, :2].tolist():
        cell.setdefault((math.floor(p[0]), math.floor(p[1])), []).append(p)
    has = lambda q: any(abs(p[0] - q[0]) < 0.01 and abs(p[1] - q[1]) < 0.01 for di in (-1, 0, 1) for dj in (-1, 0, 1) for p in cell.get((math.floor(q[0]) + di, math.floor(q[1]) + dj), []))
    worst = {}
    for nm, P in lines.items():
        kept = [j for j in range(len(P)) if has(P[j])]; w = 0.0
        for a_, b_ in zip(kept[:-1], kept[1:]):
            if b_ > a_ + 1:
                d = P[b_] - P[a_]; Q = P[a_ + 1:b_] - P[a_]; w = max(w, float(np.abs(Q[:, 0] * d[1] - Q[:, 1] * d[0]).max() / np.linalg.norm(d)))
        worst[nm] = {'keptSteps': len(kept), 'of': len(P), 'maxLateralM': round(w, 3)}
    pc['LOD%d' % lod] = {'lines': worst, 'toleranceM': lat[lod]}
pc_ok = all(l['maxLateralM'] <= v['toleranceM'] and l['keptSteps'] >= 2 for v in pc.values() for l in v['lines'].values())
chk('pitChords', pc_ok, pc)
fa = {}; lo, hi = CFG['pit']['faceAngleRangeDeg']
for lod, U in enumerate(L):
    u = U['SM_W03_Near_NW']; T = u['V'][u['F']]; rho, _ = K.pit_local(T.mean(1)[:, :2]); nn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    sl = np.degrees(np.arccos(np.clip(np.abs(nn[:, 2]) / np.linalg.norm(nn, axis=1), 0, 1))); m = (rho < K.PIT['rho0'] - 0.5) & (sl > 45)
    fa['LOD%d' % lod] = {'faces': int(m.sum()), 'minDeg': round(float(sl[m].min()), 2), 'maxDeg': round(float(sl[m].max()), 2), 'rangeDeg': [lo, hi]}
chk('pitFaceAngle', all(lo <= v['minDeg'] and v['maxDeg'] <= hi for v in fa.values()), fa)
# ---- 石脊 crest
crest = np.vstack([np.array(p, float) for p in BE['classes']['shiji']['crest']['polylinesB'] if np.linalg.norm(np.diff(np.array(p)[:, :2], axis=0), axis=1).sum() >= 150.0])
sj = {}
for lod in (0, 1, 2):
    h = SF[lod].height(crest[:, :2]); ok = np.isfinite(h); sj['LOD%d' % lod] = {'points': int(ok.sum()), 'maxM': round(float(np.abs(h[ok] - crest[ok, 2]).max()), 3), 'budgetM': [0.5, 2.0, 8.0][lod]}
chk('shijiCrest', all(v['maxM'] <= v['budgetM'] for v in sj.values()), sj)
# ---- LOD0 against the P0 height function (information)
zf = G.height(PN); d0 = np.abs(z0 - zf); info = {}
for k in ('natural', 'works', 'flat'):
    dd = np.where((cls == k) & np.isfinite(d0), d0, -1.0); i = int(np.argmax(dd)); info[k] = {'maxM': round(float(dd[i]), 3), 'atB': PN[i].tolist()}
chk('lod0VsFormula', True, {'maxM': info, 'note': 'P0 itself samples the formula on an 8.125 m grid; LOD0 keeps its vertices where they matter'}, enforced=False)
ok = all(r['ok'] for r in R if r['enforced'])
json.dump({'mutate': A.mutate, 'ok': ok, 'checks': R}, open(REP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=str)
print('W03P1_TRIALCHECK', 'OK' if ok else 'FAILED', A.mutate, flush=True)
sys.exit(0 if ok else 1)
