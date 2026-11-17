# ART-K01-04 (Claude, MAIN604): read-back check of the exported FBX on raw file values (float64 reader, no Blender). Only the risks this
# candidate adds are checked; accepted old evidence is not repeated.
#   identity   model = source node name (part id), one slot with the source slot name, Lcl transform as the source batch model, UV layers
#              UVMap + SourceProjection, triangles only
#   kept       every kept source triangle against the source FBX: corner positions (cm), corner normals (deg), both UV layers
#   added      area >= 0.01 mm2, UE degenerate-drop simulation, flat unit normals on the geometric side, UV0 / UV1 triangles not collapsed,
#              every feature a closed consistently wound solid with positive volume (outward), 0 open edges added to the part
#   domain     main: part_00122 added geometry at X >= 650; part_02241 below Z 187; part_02243 over triangles 0..3 only (inside the skin
#              quad); every feature between its embed depth and 3 cm toward the cabin.  backup: every rebuilt vertex inside or on the
#              source solid, source box unchanged, the three side quads only
#   coplanar   added / rebuilt triangles against the kept source triangles of the same part and against each other: parallel within 0.5
#              degrees and 0.005 cm, overlap area by exact polygon clipping; more than 1 mm2 fails
# Usage: python k4_verify.py <game root> <cand dir (npz)> <export dir> <group: main|return> <out json>
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
GAME, CAND, EXP, GROUP, OUT = sys.argv[1:6]; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); SD = os.path.join(LAB, 'SourceData'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, os.path.join(GA, 'ART-FUT-DETAIL-02-cockpit-equipment-v1', 'staging-p3', 'source')); sys.path.insert(2, os.path.join(GA, 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1', 'staging-p3', 'source'))
import fbx_raw, k4_geom as G
from d03_geom import winding, topo, tri_stats
PARTS = {p['id']: p for p in json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))['parts']}; FAIL = []; REP = {'group': GROUP, 'files': {}}
def read(path, model):
    m = fbx_raw.model_mesh(path, model); assert all(len(p) == 3 for p in m['polygons']), 'not triangles'; V = np.array(m['vertices'], float)[np.array(m['polygons'], int)] * 100.0
    N = np.array(m['normals'][next(iter(m['normals']))], float).reshape(-1, 3, 3); return m, V, N, np.array(m['uvs']['UVMap'], float).reshape(-1, 3, 2), np.array(m['uvs']['SourceProjection'], float).reshape(-1, 3, 2)
def lcl(m): return {k: [round(float(x), 4) for x in m['lcl'].get(k, [0, 0, 0] if k != 'Lcl Scaling' else [1, 1, 1])] for k in ('Lcl Translation', 'Lcl Rotation', 'Lcl Scaling')}
def clip_area(A, B, n):                                     # overlap area of two triangles projected on the plane with normal n (Sutherland-Hodgman)
    u = np.cross(n, [1.0, 0, 0]) if abs(n[0]) < 0.9 else np.cross(n, [0, 1.0, 0]); u /= np.linalg.norm(u); v = np.cross(n, u); a = [(p @ u, p @ v) for p in A]; b = [(p @ u, p @ v) for p in B]
    def ar(P): return 0.5 * sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    if ar(b) < 0: b = b[::-1]
    poly = a
    for i in range(3):
        p, q = b[i], b[(i + 1) % 3]; nxt = []; side = lambda s: (q[0] - p[0]) * (s[1] - p[1]) - (q[1] - p[1]) * (s[0] - p[0])
        for j in range(len(poly)):
            s, e = poly[j], poly[(j + 1) % len(poly)]; ds, de = side(s), side(e)
            if ds >= 0: nxt.append(s)
            if (ds >= 0) != (de >= 0): t = ds / (ds - de); nxt.append((s[0] + t * (e[0] - s[0]), s[1] + t * (e[1] - s[1])))
        poly = nxt
        if len(poly) < 3: return 0.0
    return abs(ar(poly))
def coplanar_pairs(TA, TB, same=False):
    def nrm(TR): n = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); return n / np.linalg.norm(n, axis=1, keepdims=True)
    nA, nB = nrm(TA), nrm(TB); loB, hiB = TB.min(1), TB.max(1); tot = 0.0; pairs = 0
    for i in range(len(TA)):
        c = np.where((np.abs(nB @ nA[i]) > math.cos(math.radians(0.5))) & (np.abs(((TB[:, 0] - TA[i, 0]) * nA[i]).sum(1)) < 0.005) & (loB <= TA[i].max(0) + 0.005).all(1) & (hiB >= TA[i].min(0) - 0.005).all(1))[0]
        for j in c:
            if same and j <= i: continue
            a = clip_area(TA[i], TB[j], nA[i]) * 100.0
            if a > 0.01: tot += a; pairs += 1
    return pairs, round(tot, 3)
F = G.faces(); SKIN = F['skin']; skin_poly = G.ccw([SKIN.uv(p) for p in ((790, -300, 190), (790, -282.6, 73.9), (920, -271.8, 58.5), (920, -275, 80))])
def inside_convex(poly, P, tol=1e-6):
    ok = np.ones(len(P), bool)
    for i in range(len(poly)): a, b = poly[i], poly[(i + 1) % len(poly)]; ok &= ((b[0] - a[0]) * (P[:, 1] - a[1]) - (b[1] - a[1]) * (P[:, 0] - a[0])) >= -tol
    return ok
tot = {0: 0, 1: 0, 2: 0}
for lod in range(3):
    z = np.load(os.path.join(CAND, '%s_lod%d.npz' % (GROUP, lod))); meta = json.loads(str(z['meta']))
    for k, mt in enumerate(meta):
        pid = mt['id']; f = os.path.join(EXP, 'fbx', '%s_LOD%d.fbx' % (pid, lod)); m, V, N, U0, U1 = read(f, pid); src = z['src_%d' % k]; p = PARTS[pid]
        sm, SV, SN, SU0, SU1 = read(os.path.join(SD, 'FBX', p['fbx']), pid); r = {'part': pid, 'lod': lod, 'triangles': len(V), 'materials': m['materials'], 'uvLayers': list(m['uvs']), 'lcl': lcl(m), 'lclSameAsSource': lcl(m) == lcl(sm)}; tot[lod] += len(V); name = '%s LOD%d' % (pid, lod)
        if m['materials'] != p['slots'] or list(m['uvs']) != ['UVMap', 'SourceProjection'] or not r['lclSameAsSource'] or len(V) != mt['triangles']: FAIL.append(name + ': identity')
        kp = src >= 0; ks = src[kp]; dpos = float(np.abs(V[kp] - SV[ks]).max()); dn = float(np.degrees(np.arccos(np.clip((N[kp] * SN[ks]).sum(2), -1, 1))).max()); du0 = float(np.abs(U0[kp] - SU0[ks]).max()); du1 = float(np.abs(U1[kp] - SU1[ks]).max())
        r['kept'] = {'triangles': int(kp.sum()), 'ofSource': len(SV), 'sourceTrianglesNotKept': sorted(set(range(len(SV))) - set(ks.tolist())), 'maxPositionDifferenceCm': round(dpos, 7), 'maxNormalDifferenceDeg': round(dn, 4), 'maxUv0Difference': round(du0, 7), 'maxUv1Difference': round(du1, 7)}
        if dpos > 2e-4 or dn > 0.05 or du0 > 2e-6 or du1 > 2e-6: FAIL.append(name + ': kept source triangles differ %s' % r['kept'])
        A = V[~kp]; r['sourceBoxUnchanged'] = bool(np.abs(V.reshape(-1, 3).min(0) - SV.reshape(-1, 3).min(0)).max() < 2e-4 and np.abs(V.reshape(-1, 3).max(0) - SV.reshape(-1, 3).max(0)).max() < 2e-4) if GROUP == 'return' else None
        r['wholeMeshTopology'] = topo(V.reshape(-1, 3), np.arange(len(V) * 3).reshape(-1, 3)); r['sourceTopology'] = topo(SV.reshape(-1, 3), np.arange(len(SV) * 3).reshape(-1, 3))
        if r['wholeMeshTopology'] != r['sourceTopology']: FAIL.append(name + ': open / non-manifold edge counts differ from the source %s vs %s' % (r['wholeMeshTopology'], r['sourceTopology']))
        if len(A):
            fn = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); fn /= np.linalg.norm(fn, axis=1, keepdims=True); dev = np.degrees(np.arccos(np.clip((N[~kp] * fn[:, None, :]).sum(2), -1, 1)))
            a0 = np.abs(np.cross(U0[~kp][:, 1] - U0[~kp][:, 0], U0[~kp][:, 2] - U0[~kp][:, 0])); a1 = np.abs(np.cross(U1[~kp][:, 1] - U1[~kp][:, 0], U1[~kp][:, 2] - U1[~kp][:, 0])); area = np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1) / 2
            r['added'] = dict(triangles=len(A), maxNormalToFaceDeg=round(float(dev.max()), 4), minUv0AreaPerCm2=float('%.3g' % (a0 / 2 / area).min()), minUv1AreaPerCm2=float('%.3g' % (a1 / 2 / area).min()), **tri_stats(A))
            if dev.max() > 0.05 or r['added']['microBelow001mm2'] or r['added']['dropSimulated'] or r['added']['aspectOver1000'] or (a0 / 2 / area).min() < 2e-5 or (a1 / 2 / area).min() < 2e-5: FAIL.append(name + ': added triangle quality %s' % r['added'])
            cp = coplanar_pairs(A, V[kp]); cs = coplanar_pairs(A, A, same=True); r['coplanarOverlap'] = {'addedVsKeptSource': {'pairs': cp[0], 'areaMm2': cp[1]}, 'addedVsAdded': {'pairs': cs[0], 'areaMm2': cs[1]}}
            if cp[1] > 1.0 or cs[1] > 1.0: FAIL.append(name + ': coplanar overlap %s' % r['coplanarOverlap'])
            ue = A.reshape(-1, 3) * [1, -1, 1]
            if GROUP == 'main':
                feats = []; i0 = 0
                for nm, kd, n in mt['features']:
                    T = A[i0:i0 + n]; i0 += n; fc = F[G.FACE_OF[nm]]; h = (T.reshape(-1, 3) - fc.c) @ fc.n; tp = topo(T.reshape(-1, 3), np.arange(n * 3).reshape(-1, 3)); vol = float(np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6.0)
                    feats.append({'feature': nm, 'kind': kd, 'triangles': n, 'heightCm': [round(float(h.min()), 3), round(float(h.max()), 3)], 'closed': tp == {'open': 0, 'nonManifold': 0, 'inconsistentWinding': 0}, 'volumeCm3': round(vol, 1)})
                    if h.max() > G.MAXH + 1e-4 or h.min() < -0.5 - 1e-4 or not feats[-1]['closed'] or vol <= 0: FAIL.append(name + ': feature %s' % feats[-1])
                r['features'] = feats
                if pid == 'part_00122': r['domain'] = {'rule': 'X >= 650', 'minXUeCm': round(float(ue[:, 0].min()), 3)}; (ue[:, 0].min() < 650) and FAIL.append(name + ': domain')
                if pid == 'part_02241': r['domain'] = {'rule': 'below Z 187', 'maxZUeCm': round(float(ue[:, 2].max()), 3)}; (ue[:, 2].max() > 187) and FAIL.append(name + ': domain')
                if pid == 'part_02243': ins = inside_convex(skin_poly, np.array([SKIN.uv(q) for q in ue])); r['domain'] = {'rule': 'over source triangles 0..3 (inside the skin quad of triangles 2, 3)', 'verticesOutside': int((~ins).sum())}; (not ins.all()) and FAIL.append(name + ': domain')
                if pid == 'part_00127': r['domain'] = {'rule': 'cabin faces of the rib (triangles 36..39) within 3 cm', 'boxUeCm': [np.round(ue.min(0), 2).tolist(), np.round(ue.max(0), 2).tolist()]}
            else:
                nn = fn[:, None, :] * np.ones((1, 3, 1)); probe = (A - 0.02 * nn).reshape(-1, 3); wn = winding(probe, SV); r['insideSourceSolid'] = {'probe': 'every rebuilt corner moved 0.02 cm against its face normal', 'minWinding': round(float(wn.min()), 4), 'outside': int((wn < 0.5).sum())}
                if (wn < 0.5).any() or not r['sourceBoxUnchanged']: FAIL.append(name + ': envelope')
        REP['files']['fbx/%s_LOD%d.fbx' % (pid, lod)] = r
REP['totals'] = {'LOD%d' % l: tot[l] for l in range(3)}; CAP = {'main': (6000, 3000, 1200), 'return': (900, 450, 200)}[GROUP]; REP['budget'] = {'LOD%d' % l: CAP[l] for l in range(3)}
if any(tot[l] > CAP[l] for l in range(3)): FAIL.append('over the triangle budget %s' % REP['totals'])
REP['pass'] = not FAIL; REP['failures'] = FAIL; json.dump(REP, open(OUT, 'w', encoding='utf-8'), indent=1)
for f, r in REP['files'].items(): print(f, r['triangles'], 'kept', r['kept']['triangles'], 'dpos %.1e dn %.3f duv %.1e' % (r['kept']['maxPositionDifferenceCm'], r['kept']['maxNormalDifferenceDeg'], max(r['kept']['maxUv0Difference'], r['kept']['maxUv1Difference'])), '| added', {k: r['added'][k] for k in ('triangles', 'minAreaMm2', 'maxAspect', 'maxNormalToFaceDeg')} if 'added' in r else None, '| copl', r.get('coplanarOverlap'), '| dom', r.get('domain') or r.get('insideSourceSolid'), '| topo', r['wholeMeshTopology'])
print('TOTALS', REP['totals'], 'budget', REP['budget'], 'PASS' if REP['pass'] else 'FAIL', FAIL[:6])
