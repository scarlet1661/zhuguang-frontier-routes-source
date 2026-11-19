# MAIN663 check of the candidate part_02484 against its source (a0426309): untouched faces bit-equal (corner vertices / positions, normals, both UV
# layers, tangents, binormals, slot), perimeter edges and positions identical, new triangles non-degenerate (|cross|^2 >= 1e-8 UE cm^4 and >= 0.01 mm2),
# plan winding and outward normals as the source, recess within 4 cm and never above the source surface, edge manifoldness inside the scope, clearance
# behind the new surface (inward rays to every other K-01 part from the survey), same-facing coplanar overlaps with the rest of the part.
# Usage: python c1_check.py <build dir> <survey dir>
import os, sys, json, math
import numpy as np
BD, SV = sys.argv[1:3]; GAME = r'C:\Users\A\Documents\ChatGPT\游戏'
P4S = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-K01-01-exterior-refinement-v1', 'candidate-stern-surface-p4', 'source'); sys.dont_write_bytecode = True; sys.path.insert(0, P4S); import k6_fbxio as F
SCOPE = json.load(open(os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Roof663', 'scope.json'), encoding='utf-8')); SEL = np.array(SCOPE['faceNumbersZeroBased'])
MAN = json.load(open(os.path.join(GAME, 'Starship-Unreal-Lab', 'SourceData', 'import-manifest.json'), encoding='utf-8')); ORG = np.array([p for p in MAN['parts'] if p['id'] == 'part_02484'][0]['origin'], float); SCL = np.array([100.0, -100.0, 100.0])
def load(p):
    d = F.read(p); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; A = lambda n: F.value(n.props[0]); out = {}
    out['V'] = A(g.one('Vertices')).reshape(-1, 3); P = A(g.one('PolygonVertexIndex')); C = P.copy(); C[2::3] = -C[2::3] - 1; out['T'] = C.reshape(-1, 3)
    ln = g.one('LayerElementNormal'); out['N'] = A(ln.one('Normals')).reshape(-1, 3)[A(ln.one('NormalsIndex'))]
    for u in g.find('LayerElementUV'): k = F.value(u.one('Name').props[0]).decode(); out['UV_' + k] = A(u.one('UV')).reshape(-1, 2)[A(u.one('UVIndex'))]
    for t in g.find('LayerElementTangent'): out['TAN_' + F.value(t.one('Name').props[0]).decode()] = A(t.one('Tangents')).reshape(-1, 3)
    for b in g.find('LayerElementBinormal'): out['BIN_' + F.value(b.one('Name').props[0]).decode()] = A(b.one('Binormals')).reshape(-1, 3)
    out['M'] = A(g.one('LayerElementMaterial').one('Materials')); out['E'] = A(g.one('Edges')); return out
S0, S1 = load(SCOPE['source']['path']), load(os.path.join(BD, 'fbx', 'part_02484.fbx')); NF0, NF1 = len(S0['T']), len(S1['T'])
keep = np.setdiff1d(np.arange(NF0), SEL); kc = np.array([3 * f + j for f in keep for j in range(3)])
R = {'facesSource': NF0, 'facesCandidate': NF1}
R['untouchedFaces'] = {'count': int(len(keep)), 'cornerVertexIndex': bool(np.array_equal(S0['T'][keep], S1['T'][keep])), 'positions': bool(np.array_equal(S0['V'][S0['T'][keep]], S1['V'][S1['T'][keep]])),
                       'normals': bool(np.array_equal(S0['N'][kc], S1['N'][kc])), 'slot': bool(np.array_equal(S0['M'][keep], S1['M'][keep]))}
for k in [k for k in S0 if k.startswith(('UV_', 'TAN_', 'BIN_'))]: R['untouchedFaces'][k] = bool(np.array_equal(S0[k][kc], S1[k][kc]))
R['verticesUsedOutsideScopeUnchanged'] = bool(np.array_equal(S0['V'][np.unique(S0['T'][keep])], S1['V'][np.unique(S0['T'][keep])]))
CH = np.r_[SEL, np.arange(NF0, NF1)]; UE1 = S1['V'] * SCL + ORG; UE0 = S0['V'] * SCL + ORG; T1 = UE1[S1['T'][CH]]
def edges(T, faces):
    E = {}
    for f in faces:
        for j in range(3): a, b = T[f][j], T[f][(j + 1) % 3]; E.setdefault((min(a, b), max(a, b)), []).append(int(f))
    return E
E0, E1 = edges(S0['T'], SEL), edges(S1['T'], CH); B0 = {e for e, fs in E0.items() if len(fs) == 1}; B1 = {e for e, fs in E1.items() if len(fs) == 1}
R['perimeter'] = {'edgesSource': len(B0), 'edgesCandidate': len(B1), 'identical': B0 == B1, 'positionsEqual': bool(all(np.array_equal(UE0[list(e)], UE1[list(e)]) for e in B0)), 'nonManifoldInside': int(sum(1 for fs in E1.values() if len(fs) > 2))}
cr = np.cross(T1[:, 1] - T1[:, 0], T1[:, 2] - T1[:, 0]); c2 = (cr ** 2).sum(1); area_mm2 = np.sqrt(c2) / 2 * 100
R['degenerate'] = {'minCross2': float(c2.min()), 'minAreaMm2': round(float(area_mm2.min()), 4), 'below1e-8': int((c2 < 1e-8).sum()), 'below0.01mm2': int((area_mm2 < 0.01).sum())}
nU = -cr / np.sqrt(c2)[:, None]; R['normalsUp'] = {'minNz': round(float(nU[:, 2].min()), 3), 'allUp': bool((nU[:, 2] > 0).all())}
# recess: height below the source surface along the panel normal; source surface = vertical ray onto the 69 source triangles
TS = UE0[S0['T'][SEL]]; N0 = np.array(json.load(open(os.path.join(BD, 'build-report.json')))['design']['recessAxis'])
def src_z(x, y):
    for t in TS:
        a, b, c = t; d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]); l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d; l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d; l3 = 1 - l1 - l2
        if min(l1, l2, l3) >= -1e-7: return l1 * a[2] + l2 * b[2] + l3 * c[2]
    return None
vv = np.unique(S1['T'][CH]); rec = []
for v in vv:
    p = UE1[v]; zs = src_z(p[0], p[1]); rec.append((zs - p[2]) * N0[2] if zs is not None else np.nan)
rec = np.array(rec); R['recessCm'] = {'max': round(float(np.nanmax(rec)), 3), 'min': round(float(np.nanmin(rec)), 4), 'unmapped': int(np.isnan(rec).sum())}
# clearance behind: inward rays from the new triangles' centroids and corners-inset points to the other parts (survey geometry)
G = np.load(os.path.join(SV, 'geom.npz'), allow_pickle=True); OT, ON = G['OT'], G['ON']; noself = ON != 'part_02484 (other faces)'; OT2, ON2 = OT[noself], ON[noself]
v0 = OT2[:, 0]; e1 = OT2[:, 1] - v0; e2 = OT2[:, 2] - v0
def ray(o, d):
    pv = np.cross(d, e2); det = np.einsum('ij,ij->i', e1, pv); ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - v0
    u = np.einsum('ij,ij->i', tv, pv) * inv; q = np.cross(tv, e1); w = (q @ d) * inv; t = np.einsum('ij,ij->i', e2, q) * inv; m = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 0.001)
    if not m.any(): return 1e9, None
    k = np.where(m)[0][np.argmin(t[m])]; return float(t[k]), str(ON2[k])
cl = []
for i, t in enumerate(T1):
    for bc in ((1 / 3, 1 / 3), (0.7, 0.15), (0.15, 0.7), (0.15, 0.15)):
        p = t[0] + (t[1] - t[0]) * bc[0] + (t[2] - t[0]) * bc[1]; d, who = ray(p - nU[i] * 0.001, -nU[i]); zs = src_z(p[0], p[1]); cl.append((d, who, (zs - p[2]) if zs is not None else 0.0))
cl.sort(key=lambda r: r[0]); rz = [r for r in cl if r[2] > 0.05]; R['clearanceBehind'] = {'minCm': round(cl[0][0], 2), 'by': cl[0][1], 'below1cm': int(sum(1 for r in cl if r[0] < 1.0)), 'below1cmWhereRecessed': int(sum(1 for r in rz if r[0] < 1.0)), 'minWhereRecessedCm': round(min(r[0] for r in rz), 2) if rz else None, 'byWhereRecessed': min(rz, key=lambda r: r[0])[1] if rz else None}
# where is the clearance tight: report recess at those points (should be 0)
# same-facing coplanar overlaps between changed triangles and the untouched faces of the part
TO = UE1[S1['T'][keep]]; crO = np.cross(TO[:, 1] - TO[:, 0], TO[:, 2] - TO[:, 0]); nO = -crO / np.linalg.norm(crO, axis=1)[:, None]
cop = 0
for i, t in enumerate(T1):
    m = (nO @ nU[i] > 0.99999) & (np.abs((TO[:, 0] - t[0]) @ nU[i]) < 0.01)
    if m.any():
        lo, hi = t.min(0) - 0.01, t.max(0) + 0.01; mm = np.where(m & (TO.max(1) >= lo).all(1) & (TO.min(1) <= hi).all(1))[0]
        ax = int(np.abs(nU[i]).argmax()); kk = [c for c in range(3) if c != ax]
        def ccw(q): return q if (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) > 0 else q[::-1]
        def clip(poly, a, b):
            out = []
            for k_ in range(len(poly)):
                p_, q_ = poly[k_], poly[(k_ + 1) % len(poly)]; sd = lambda r: (b[0] - a[0]) * (r[1] - a[1]) - (b[1] - a[1]) * (r[0] - a[0]); sp, sq = sd(p_), sd(q_)
                if sp >= 0: out.append(p_)
                if (sp >= 0) != (sq >= 0): out.append(p_ + (q_ - p_) * (sp / (sp - sq)))
            return out
        A2 = ccw(t[:, kk])
        for j in mm:
            B2 = ccw(TO[j][:, kk]); poly = list(A2)
            for e in range(3):
                poly = clip(poly, B2[e], B2[(e + 1) % 3])
                if not poly: break
            if len(poly) > 2:
                ar = 0.5 * abs(sum(poly[k_][0] * poly[(k_ + 1) % len(poly)][1] - poly[(k_ + 1) % len(poly)][0] * poly[k_][1] for k_ in range(len(poly)))) * 100
                if ar > 1.0: cop += 1
R['coplanarSameFacingCandidates'] = cop
R['allPassed'] = bool(all(v for k, v in R['untouchedFaces'].items() if k != 'count') and R['verticesUsedOutsideScopeUnchanged'] and R['perimeter']['identical'] and R['perimeter']['positionsEqual'] and R['perimeter']['nonManifoldInside'] == 0
                      and R['degenerate']['below1e-8'] == 0 and R['degenerate']['below0.01mm2'] == 0 and R['normalsUp']['allUp'] and R['recessCm']['max'] <= 4.0 and R['recessCm']['min'] >= -1e-3 and R['clearanceBehind']['below1cmWhereRecessed'] == 0 and cop == 0)
json.dump(R, open(os.path.join(BD, 'check-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps(R, indent=0))
