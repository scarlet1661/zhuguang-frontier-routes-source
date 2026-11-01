# ART-WORLD-03 P1 terrain r2 (Claude): read-only re-check of the routes and protected zones of a candidate against a reference run
# (MAIN279). Near chunks, every LOD, 1 m plan raster:
#   ramp road    the dump-ramp road (|l| <= hw - 0.5 m, 0 <= s <= L): candidate surface against the candidate height function (10 m
#                fade; equal to P0 there), and its cross slope; then the centre-line run-out past the ramp end (L <= s <= L + 5 +
#                fade): steepest grade (P0 puts the ramp end 5 m outside the tier-3 crest, so this is the plateau edge, not road)
#   protected    every installed preserved zone + 12 m margin, the graded pit apron and the new surface haul roads (one 8.125 m cell
#                inside their edge): candidate against the reference run
#   preserved    P0's own definition (w03_verify.preserved_flat: installed zones + 12 m flat margin, roads skipped; cell centres
#                0.5 m inside the margin): candidate and the delivered P0 surface against the installed ground level GG
#   pit apron    the graded apron cells where the height function itself is GG (the pond dam and the dump stand on the apron in
#                the P0 function, so the apron is not a preserved zone): candidate and delivered P0 against GG, worst place
#   pit benches  the in-pit haul road lives in Near_NW: identical arrays to the reference means untouched
# Usage: python w03p1_route_check.py <reference work> <candidate work> <staging-p0> <游戏 root> <fade m> <report json>
import sys, os, json, math
import numpy as np
REF, CAN, P0, ROOT, FADE, REP = sys.argv[1], sys.argv[2], os.path.realpath(sys.argv[3]), sys.argv[4], float(sys.argv[5]), sys.argv[6]
HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(P0, 'source')); sys.dont_write_bytecode = True
import w03_kit as K, w03_verify as VF, w03p1_formula as WF, fbx_raw as FR
GF = WF.fade_ground(K, ROOT, FADE); R = K.DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); L = float(np.linalg.norm(b - a)); u = (b - a) / L; nv = np.array([-u[1], u[0]])
NEAR = ['SM_W03_Near_SW', 'SM_W03_Near_SE', 'SM_W03_Near_NW', 'SM_W03_Near_NE']


def surf(work, lod):
    U = {}
    for n in NEAR:
        z = np.load(os.path.join(work, 'lod%d' % lod, 'mesh', n + '.npz')); U[n] = {'rec': {'unit': n, 'group': 'nearTerrain', 'slots': ['t']}, 'V': z['V'], 'F': z['F'], 'S': np.zeros(len(z['F']), int)}
    return VF.Surface(U, half=K.NEAR, cell=1.0, groups=('nearTerrain',))


def surf_p0():
    U = {}
    for n in NEAR:
        m = FR.model_mesh(os.path.join(P0, 'fbx', n + '.fbx'), n); raw = np.array(m['vertices']); F = np.array(m['polygons'])
        U[n] = {'rec': {'unit': n, 'group': 'nearTerrain', 'slots': ['t']}, 'V': np.c_[-raw[:, 1], raw[:, 0], raw[:, 2]], 'F': F, 'S': np.zeros(len(F), int)}
    return VF.Surface(U, half=K.NEAR, cell=1.0, groups=('nearTerrain',))


def worst(d, m):
    d = np.where(m, d, 0.0); i = int(np.argmax(d)); return {'maxM': round(float(d[i]), 4), 'atB': [float(PN[i, 0]), float(PN[i, 1])], 'cellsOver10cm': int((d > 0.1).sum())}


ss, ll = np.arange(0.0, L + 0.01, 1.0), np.arange(-R['hw'] + 0.5, R['hw'] - 0.49, 1.0); S_, L_ = np.meshgrid(ss, ll); PR = a + S_.ravel()[:, None] * u + L_.ravel()[:, None] * nv
so = np.arange(L, L + 5 + FADE + 0.01, 0.5); PO = a + so[:, None] * u; zf_road = GF.height(PR); out = {'fadeM': FADE, 'lods': {}}
n_ = (2 * K.NEAR / 1.0); c = (np.arange(int(n_)) + 0.5) - K.NEAR; X, Y = np.meshgrid(c, c); PN = np.c_[X.ravel(), Y.ravel()]
G0zone = K.Ground(ROOT); rho, _ = K.pit_local(PN)
apron = (rho > K.PIT['rho0'] + 1.0) & (G0zone.pit_rim_distance(PN) <= K.PIT_APRON[0] - K.CELL)                                   # apron outside the rim only
nodam = np.abs(K.poly_dist(PN, G0zone.pond)) > K.DAM['flat'] + K.DAM['rise'] + K.DAM['crest'] + K.DAM['fall'] + 6                # the dam is works, not flat
prot = ((G0zone.zone_distance(PN) <= K.FLAT_IN - K.CELL / 2) | apron) & nodam               # broad: + the new surface haul roads (against the reference)
pres = G0zone.zone_distance(PN, skip=('roads',)) <= K.FLAT_IN - 0.5                           # P0 preserved_flat (against GG)
gg = K.GG - np.maximum(np.hypot(PN[:, 0], PN[:, 1]) - K.CURV0, 0) ** 2 / (2 * K.R_MOON); apronGG = apron & (np.abs(G0zone.height(PN) - gg) < 1e-3)
z0 = surf_p0().z.ravel(); ok0 = np.isfinite(z0)
out['p0Delivered'] = {'preservedVsGG': worst(np.abs(z0 - gg), pres & ok0), 'pitApronAtGG': worst(np.abs(z0 - gg), apronGG & ok0)}; print('P0', json.dumps(out['p0Delivered']), flush=True)
for lod in (0, 1, 2):
    Sc, Sr = surf(CAN, lod), surf(REF, lod); zr = Sc.height(PR); dz = np.abs(zr - zf_road); cross = np.abs(zr.reshape(S_.shape)[-1] - zr.reshape(S_.shape)[0]) / (ll[-1] - ll[0])
    zfc = np.abs(zf_road.reshape(S_.shape)[-1] - zf_road.reshape(S_.shape)[0]) / (ll[-1] - ll[0]); zo = Sc.height(PO); grade = np.degrees(np.arctan(np.abs(np.diff(zo)) / 0.5))
    zc, zrf = Sc.z.ravel(), Sr.z.ravel(); m = prot & np.isfinite(zc) & np.isfinite(zrf); okc = np.isfinite(zc)
    out['lods']['LOD%d' % lod] = {'rampRoad': {'points': int(np.isfinite(zr).sum()), 'maxVsFunctionM': round(float(np.nanmax(dz)), 3), 'p99VsFunctionM': round(float(np.nanpercentile(dz, 99)), 3),
                                               'maxCrossSlopePct': round(100 * float(np.nanmax(cross)), 2), 'functionMaxCrossSlopePct': round(100 * float(np.nanmax(zfc)), 2)},
                                  'rampTopRunOut': {'steepestGradeDeg': round(float(np.nanmax(grade)), 1), 'sRangeM': [round(L, 1), round(L + 5 + FADE, 1)]},
                                  'protected': {'cells': int(m.sum()), 'maxVsReferenceM': round(float(np.abs(zc[m] - zrf[m]).max()), 4)},
                                  'preservedVsGG': dict(cells=int((pres & okc).sum()), **worst(np.abs(zc - gg), pres & okc)),
                                  'pitApronAtGG': dict(cells=int((apronGG & okc).sum()), **worst(np.abs(zc - gg), apronGG & okc))}
    print('LOD%d' % lod, json.dumps(out['lods']['LOD%d' % lod]), flush=True)
same = all(np.array_equal(np.load(os.path.join(REF, 'lod%d' % k, 'mesh', 'SM_W03_Near_NW.npz'))[a_], np.load(os.path.join(CAN, 'lod%d' % k, 'mesh', 'SM_W03_Near_NW.npz'))[a_])
           for k in (0, 1, 2) for a_ in ('V', 'F', 'N', 'UV'))
out['pitBenchesUntouched'] = bool(same); Lv = out['lods'].values(); p0d = out['p0Delivered']
out['verdict'] = {'protectedUnchangedWithin1cm': all(v['protected']['maxVsReferenceM'] <= 0.01 for v in Lv),
                  'preservedNoWorseThanP0': all(v['preservedVsGG']['maxM'] <= p0d['preservedVsGG']['maxM'] + 1e-3 for v in Lv),
                  'pitApronNoWorseThanP0': all(v['pitApronAtGG']['maxM'] <= p0d['pitApronAtGG']['maxM'] + 1e-3 for v in Lv), 'pitBenchesUntouched': bool(same)}
REP = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(REP))), os.path.basename(REP))
for d in (P0, os.path.join(os.path.dirname(P0), 'prep-p1'), os.path.join(os.path.dirname(P0), 'staging-p1-material-sample')):
    if os.path.normcase(os.path.commonpath([os.path.realpath(d), REP])) == os.path.normcase(os.path.realpath(d)):
        raise SystemExit('the report must be written outside %s' % d)
json.dump(out, open(REP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False); print('W03P1_ROUTE', json.dumps(out['verdict']), flush=True)
if not all(out['verdict'].values()):
    raise SystemExit(1)
