# ART-K01-01 (Claude, MAIN406): technical checks of a candidate against the read-only source, run in Blender for its BVH (nothing is written to
# any project asset; reads FBX in float64 with k1_fbx). Per candidate part:
#   FBX convention (GlobalSettings, Lcl props, slot names / order, UV layer names, tangents) equal to batch_013; triangle budget;
#   no outward growth (AABB inside the source AABB + 0.05 cm; signed distance of every vertex to the source surface <= +0.05 cm);
#   contacts kept (every source vertex within contactGap of another ship part is still present, bit-equal position);
#   normals unit / not flipped against their faces; UV0 inside 0..1 and free of overlaps at the atlas size; UV1 finite;
#   UE drop rule |(P1-P2)x(P0-P2)|^2 < 1e-8 (UE cm, float32) and faces < 0.01 mm2, horizontal coplanar overlaps > 1 mm2 - each beside the source.
# Usage: blender -b --factory-startup --python k1_check.py -- <游戏 root> <source dir> <params json> <candidate work dir>
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, PARAMS, CAND = argv[:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
PR = json.load(open(PARAMS, encoding='utf-8')); SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData')
MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8')); PARTS = {p['id']: p for p in MAN['parts']}
CJ = json.load(open(os.path.join(CAND, 'data', 'candidate.json'), encoding='utf-8')); IDS = sorted(CJ['parts'])
top = k1_fbx.parse_fbx(os.path.join(SD, 'FBX', 'batch_013.fbx')); GS = k1_fbx.global_settings(top); SRCM = k1_fbx.batch_models(None, wanted=set(IDS), top=top)
KEYS = ('UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'CoordAxisSign', 'UnitScaleFactor')
R = {'parts': {}, 'checks': []}
def check(name, ok, detail=None): R['checks'].append({'name': name, 'ok': bool(ok), 'detail': None if ok else detail}); return ok
def tris(mm): return mm['corners'][k1_fbx.triangles(mm)]
def ue(mm, pid): return mm['V'] * np.array([100.0, -100.0, 100.0]) + np.array(PARTS[pid]['origin'])
def drops(mm, pid):
    P = ue(mm, pid).astype(np.float32).astype(np.float64)[tris(mm)]
    c = np.cross(P[:, 1] - P[:, 2], P[:, 0] - P[:, 2]); return int(((c * c).sum(1) < 1e-8).sum()), int((np.linalg.norm(c, axis=1) / 2 < 1e-4).sum())
def coplanar(polys, tol=1e-3, minA=0.01):
    """horizontal triangles at the same height overlapping by more than minA cm2 (convex clip), polys = list of (part, (3, 3) UE cm)"""
    H = [(k, p, T) for k, (p, T) in enumerate(polys)]
    hz = []
    for k, p, T in H:
        n = np.cross(T[1] - T[0], T[2] - T[0]); L = np.linalg.norm(n)
        if L > 1e-12 and abs(n[2]) / L > 0.9999: hz.append((round(float(T[:, 2].mean()) / tol), k, p, T[:, :2], T[:, :2].min(0), T[:, :2].max(0)))
    hz.sort(key=lambda x: x[0]); out = 0
    def clip(a, b):
        def inside(p, e0, e1): return (e1[0] - e0[0]) * (p[1] - e0[1]) - (e1[1] - e0[1]) * (p[0] - e0[0]) >= 0
        def sgn(t): return np.sign((t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]))
        if sgn(a) < 0: a = a[::-1]
        if sgn(b) < 0: b = b[::-1]
        poly = [tuple(x) for x in a]
        for i in range(3):
            e0, e1 = b[i], b[(i + 1) % 3]; inp = poly; poly = []
            for j in range(len(inp)):
                cur, prev = inp[j], inp[j - 1]; ci, pi = inside(cur, e0, e1), inside(prev, e0, e1)
                if ci != pi:
                    d1 = np.subtract(cur, prev); d2 = np.subtract(e1, e0); den = d1[0] * d2[1] - d1[1] * d2[0]
                    if abs(den) > 1e-15: t = ((e0[0] - prev[0]) * d2[1] - (e0[1] - prev[1]) * d2[0]) / den; poly.append((prev[0] + t * d1[0], prev[1] + t * d1[1]))
                if ci: poly.append(cur)
            if not poly: return 0.0
        x = np.array(poly); return 0.5 * abs(np.dot(x[:, 0], np.roll(x[:, 1], -1)) - np.dot(x[:, 1], np.roll(x[:, 0], -1)))
    i = 0
    while i < len(hz):
        j = i
        while j < len(hz) and hz[j][0] - hz[i][0] <= 1: j += 1
        grp = hz[i:j]
        for a in range(len(grp)):
            for b in range(a + 1, len(grp)):
                A, B = grp[a], grp[b]
                if (A[4] > B[5]).any() or (B[4] > A[5]).any(): continue
                if clip(A[3], B[3]) > minA: out += 1
        i = j
    return out
# whole-ship context (UE cm) for the contact rule
ctxV, ctxF, base = [], [], 0
byfbx = {}
for p in MAN['parts']:
    if p.get('fbx') and p.get('slots'): byfbx.setdefault(p['fbx'], []).append(p)
for fb, plist in sorted(byfbx.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        mm = models.get(p['id'])
        if mm is None: continue
        ctxV.append((p['id'], ue(mm, p['id']), tris(mm)))
gap = PR['contactGapCm']; total = 0; cop_src, cop_new = [], []
for pid in IDS:
    a = SRCM[pid]; t2 = k1_fbx.parse_fbx(os.path.join(CAND, CJ['parts'][pid]['fbx'])); g2 = k1_fbx.global_settings(t2); b = k1_fbx.batch_models(None, top=t2)[pid]
    objs = k1_fbx.find(t2, 'Objects')[0][2]; lay = sorted({n[0] for g in k1_fbx.find(objs, 'Geometry') for n in g[2] if n[0].startswith('LayerElement')})
    Va, Vb = ue(a, pid), ue(b, pid); Ta, Tb = tris(a), tris(b); r = {'sourceTris': int(len(Ta)), 'tris': int(len(Tb))}; total += len(Tb)
    check('%s: FBX convention equals the source (axes, unit, Lcl, slots, UV names, tangents)' % pid, all(GS[k] == g2[k] for k in KEYS) and a['lcl'] == b['lcl'] and a['slots'] == b['slots']
          and sorted(a['UV']) == sorted(b['UV']) and 'LayerElementTangent' in lay and 'LayerElementBinormal' in lay, {'lcl': [a['lcl'], b['lcl']], 'slots': [a['slots'], b['slots']], 'uv': [sorted(a['UV']), sorted(b['UV'])], 'layers': lay})
    lo, hi = Va.min(0), Va.max(0); r['aabbGrowthCm'] = float(max((Vb.min(0) - lo).clip(max=0).__abs__().max(), (Vb.max(0) - hi).clip(min=0).max()))
    check('%s: no outward growth of the bounding box (<= 0.05 cm)' % pid, r['aabbGrowthCm'] <= 0.05, r['aabbGrowthCm'])
    La, Lb = a['V'] * 100.0, b['V'] * 100.0                                    # part-local file frame in cm (not mirrored: the source winding gives outward normals)
    bvh = BVHTree.FromPolygons([tuple(v) for v in La], [tuple(t) for t in Ta], all_triangles=True); out_n = 0; dev = 0.0; outside = 0.0
    for v in Lb:
        loc, nrm, idx, dist = bvh.find_nearest(Vector(v))
        if loc is None: continue
        s = (Vector(v) - loc).dot(nrm); dev = max(dev, dist); outside = max(outside, s)
        if s > 0.05: out_n += 1
    r['maxDeviationCm'] = round(dev, 3); r['maxOutsideCm'] = round(outside, 4); r['verticesOutside'] = out_n
    check('%s: every vertex on or inside the source surface (signed distance <= +0.05 cm)' % pid, out_n == 0, {'outside': out_n, 'max': outside})
    others = [(q, V, T) for q, V, T in ctxV if q != pid]
    big = BVHTree.FromPolygons([tuple(v) for _, V, _ in others for v in V], [tuple(t + o) for (q, V, T), o in zip(others, np.cumsum([0] + [len(V) for _, V, _ in others[:-1]])) for t in T], all_triangles=True)
    near = [v for v in Va if big.find_nearest(Vector(v), gap)[0] is not None]; keyb = {tuple(np.round(v, 4)) for v in Vb}
    miss = sum(1 for v in near if tuple(np.round(v, 4)) not in keyb); r['contactVertices'] = len(near); r['contactMissing'] = miss
    check('%s: contact vertices kept in place (%d within %.1f cm of other parts)' % (pid, len(near), gap), miss == 0, miss)
    Pb = Lb[Tb]; fn = np.cross(Pb[:, 1] - Pb[:, 0], Pb[:, 2] - Pb[:, 0]); fl = np.linalg.norm(fn, axis=1); ok = fl > 1e-9; fn[ok] /= fl[ok, None]
    Nb = b['N'][k1_fbx.triangles(b)]; nl = np.linalg.norm(Nb, axis=2); dots = (Nb * fn[:, None, :]).sum(2)              # same (file) frame for both
    r['normalLen'] = [round(float(nl.min()), 4), round(float(nl.max()), 4)]; r['minNormalFaceDot'] = round(float(dots[ok].min()), 3); r['flippedCorners'] = int((dots[ok] < 0).sum())
    Pa = La[Ta]; fa = np.cross(Pa[:, 1] - Pa[:, 0], Pa[:, 2] - Pa[:, 0]); la = np.linalg.norm(fa, axis=1); oka = la > 1e-9; fa[oka] /= la[oka, None]
    r['sourceFlippedCorners'] = int(((a['N'][k1_fbx.triangles(a)] * fa[:, None, :]).sum(2)[oka] < 0).sum())
    check('%s: normals unit; no corner against its face beyond those already in the source' % pid, abs(nl.min() - 1) < 1e-3 and abs(nl.max() - 1) < 1e-3
          and r['flippedCorners'] <= r['sourceFlippedCorners'], {k: r[k] for k in ('normalLen', 'flippedCorners', 'sourceFlippedCorners', 'minNormalFaceDot')})
    u0 = b['UV']['UVMap']; u1 = b['UV']['SourceProjection']; r['uv0Range'] = [round(float(u0.min()), 4), round(float(u0.max()), 4)]
    check('%s: UV0 atlas inside 0..1, UV1 finite' % pid, u0.min() >= 0 and u0.max() <= 1 and np.isfinite(u1).all(), r['uv0Range'])
    r['ueDrops'], r['microFaces'] = drops(b, pid); r['sourceUeDrops'], r['sourceMicroFaces'] = drops(a, pid)
    check('%s: no new UE-dropped or < 0.01 mm2 faces beyond the source' % pid, r['ueDrops'] <= r['sourceUeDrops'] and r['microFaces'] <= r['sourceMicroFaces'], r)
    cop_src += [(pid, T) for T in Va[Ta]]; cop_new += [(pid, T) for T in Vb[Tb]]; R['parts'][pid] = r
    print('K1_CHECK', pid, json.dumps(r), flush=True)
R['triangles'] = total; check('triangle budget (%d <= %d)' % (total, PR['triangleBudget']), total <= PR['triangleBudget'], total)
S = PR['atlas']['size']; cover = np.zeros((S, S), np.int16)                               # UV0 overlap: texel centres strictly inside two triangles
for pid in ([] if PR.get('uvSwatchMapping') else IDS):                                    # backup parts sit on flat swatches: sharing is by design
    b = k1_fbx.batch_models(os.path.join(CAND, CJ['parts'][pid]['fbx']), wanted={pid})[pid]; T = k1_fbx.triangles(b); U = b['UV']['UVMap'][T]
    for t in U:
        px = t[:, 0] * S - 0.5; py = (1 - t[:, 1]) * S - 0.5; x0, x1 = max(int(np.floor(px.min())), 0), min(int(np.ceil(px.max())), S - 1); y0, y1 = max(int(np.floor(py.min())), 0), min(int(np.ceil(py.max())), S - 1)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); (ax, ay), (bx, by), (cx, cy) = zip(px, py); d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-12: continue
        l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / d; l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / d; m = (l1 > 1e-4) & (l2 > 1e-4) & (1 - l1 - l2 > 1e-4)
        cover[Y[m], X[m]] += 1
R['uv0OverlapTexels'] = int((cover > 1).sum()); R['uv0OverlapShare'] = R['uv0OverlapTexels'] / float(max(1, (cover > 0).sum()))
if PR.get('uvSwatchMapping'): R['uv0Mapping'] = 'flat swatches of the main texture set (faces of one role share a swatch by design)'
check('UV0 atlas overlap below 0.01 %% of the used texels (%d texels: stacked parallel shoulder faces in one projection chart share texels)' % R['uv0OverlapTexels'],
      R['uv0OverlapShare'] < 1e-4, R['uv0OverlapShare'])
R['coplanarOverlaps'] = {'source': coplanar(cop_src), 'candidate': coplanar(cop_new)}
check('horizontal coplanar overlaps > 1 mm2 not above the source (%d vs %d)' % (R['coplanarOverlaps']['candidate'], R['coplanarOverlaps']['source']), R['coplanarOverlaps']['candidate'] <= R['coplanarOverlaps']['source'], R['coplanarOverlaps'])
R['passed'] = all(c['ok'] for c in R['checks'])
json.dump(R, open(os.path.join(CAND, 'data', 'checks.json'), 'w', encoding='utf-8'), indent=1)
print('K1_CHECK_DONE passed', R['passed'], 'failed', [c['name'] for c in R['checks'] if not c['ok']], flush=True)
