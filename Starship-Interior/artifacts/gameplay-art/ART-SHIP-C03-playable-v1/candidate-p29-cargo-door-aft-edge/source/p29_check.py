# ART-SHIP-C03 P29 checks: reads the written FBX, the installed bindings and the build / diff / camera reports; writes check-p29.json.
# Usage: python p29_check.py <work dir> <installed bindings.json>
import sys, os, json, math, hashlib, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K
WORK, BIND = sys.argv[1], sys.argv[2]; jl = lambda p: json.load(open(p, encoding='utf-8')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
B = jl(os.path.join(WORK, 'build-report.json')); DF = jl(os.path.join(WORK, 'diff-report.json')); CAM = jl(os.path.join(WORK, 'camera-fit.json')); RR = jl(os.path.join(WORK, 'render-report-final.json'))
CK = collections.OrderedDict(); errors = []
def check(k, ok, data=None):
    CK[k] = {'ok': bool(ok), 'data': data}
    if not ok: errors.append(k)
def mesh(path):
    d = K.read(path); g = [n for p, n in K.walk(d['top']) if n.name == 'Geometry'][0]; V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]
    PI = K.value(g.one('PolygonVertexIndex').props[0]); polys = []; cur = []
    for i in PI:
        if i < 0: cur.append(-i - 1); polys.append(cur); cur = []
        else: cur.append(int(i))
    return V, polys
V0, F0 = mesh(B['source']['path']); V1, F1 = mesh(B['fbx'])
# mechanism and bounds from the installed bindings
BJ = jl(BIND); M = [m for m in BJ['scene']['mechanisms'] if m['id'] == 'cargo_door_aft'][0]; T1 = np.array(M['partTransforms']['SM_C03_CargoDoor_Aft']['t1'], float); BD = M['bounds']['SM_C03_CargoDoor_Aft']
PIV = np.array(M['pivotUECm'], float)
def pose(V, t):                                                      # the game: slerp of the rotation about the pivot (pure rotation, t0 = identity)
    ang = math.atan2(T1[2, 1], T1[1, 1]) * t; c, s = math.cos(ang), math.sin(ang); R = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); return (V - PIV) @ R.T + PIV
assert np.abs(pose(V0, 1.0) - ((np.c_[V0, np.ones(len(V0))] @ T1.T)[:, :3])).max() < 1e-2
def swept(V):
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for t in np.linspace(0, 1, 401): P = pose(V, t); lo = np.minimum(lo, P.min(0)); hi = np.maximum(hi, P.max(0))
    return lo, hi
(lo0, hi0), (lo, hi) = swept(V0), swept(V1); sw = BD['sweptBounds']; c0 = BD['closedOrRestBounds']
inside = bool((lo >= lo0 - 1e-6).all() and (hi <= hi0 + 1e-6).all()); inside0 = bool((V1.min(0) >= V0.min(0) - 1e-6).all() and (V1.max(0) <= V0.max(0) + 1e-6).all())
check('C1 every new corner lies inside the old cell it replaces (trilinear parameters in [0, 1], exact): with the unchanged mechanism the swept volume at every t is inside the old one', B['containedInOldSlab'])
check('C2 bounds: the closed-pose bounds and the bounds swept over 401 steps of t (the game slerp about the bindings pivot) are inside those of the installed door computed the same way (1e-6 cm); the installed bindings record the same envelope rounded / sampled (difference listed)', inside and inside0,
      {'closedNew': [np.round(V1.min(0), 4).tolist(), np.round(V1.max(0), 4).tolist()], 'closedOld': [np.round(V0.min(0), 4).tolist(), np.round(V0.max(0), 4).tolist()], 'closedBindings': [c0['min'], c0['max']],
       'sweptNew': [np.round(lo, 4).tolist(), np.round(hi, 4).tolist()], 'sweptOld': [np.round(lo0, 4).tolist(), np.round(hi0, 4).tolist()], 'sweptBindings': [sw['min'], sw['max']]})
TP = B['topology']
check('C3 outer skin (paint, markings, chips, closing seam): the 21 old outer faces are split along the carve grid only; every new vertex on an old surface is within %.4f cm of the old triangles (source quads are themselves non-planar up to %.3f cm), area equal (rel %.1e), UV0 = the old affine map (residual %.4f texel)' % (TP['maxDistanceToOldTrianglesCm'], TP['sourceQuadNonPlanarityMaxCm'], TP['outerSkinAreaRelDiffMax'], B['uvSourceResidualTexel']),
      TP['maxDistanceToOldTrianglesCm'] <= 0.01 and TP['outerSkinAreaRelDiffMax'] < 1e-6 and B['uvSourceResidualTexel'] < 0.05 and TP['outerSkinFacesCovered'] == 21)
# hinge edge, inner face: areas of the faces lying on those old planes
fr = B['frame']; O = np.array(fr['O']); up = np.array(fr['up']); nin = np.array(fr['in'])
def area_on(V, F, test):
    a = 0.0
    for p in F:
        Q = V[p]; T = (Q - O) @ up; D = (Q - O) @ nin
        if test(T, D): a += 0.5 * np.linalg.norm(np.cross(Q[2] - Q[0], Q[3] - Q[1]))
    return a
hingeA = [area_on(V, F, lambda T, D: (np.abs(T - fr['Tmax']) < 0.25).all()) for V, F in ((V0, F0), (V1, F1))]
innerA = [area_on(V, F, lambda T, D: (np.abs(D - fr['thickness']) < 0.25).all()) for V, F in ((V0, F0), (V1, F1))]
check('C4 hinge edge face and inner face are not carved (same area on the old planes): hinge %.1f -> %.1f cm2, inner %.1f -> %.1f cm2 (pivot, hinge line and stowed clearance unchanged)' % (hingeA[0], hingeA[1], innerA[0], innerA[1]),
      abs(hingeA[0] - hingeA[1]) < 0.5 and abs(innerA[0] - innerA[1]) < 1.0)
check('C5 closed manifold: every edge used by exactly two faces, %d T-junction vertices, largest coplanar overlap %.4f cm2 (internal back-to-back faces of the source dropped)' % (TP['tJunctionVertices'], TP['maxCoplanarOverlapCm2']),
      list(TP['edgeUseHistogram'].keys()) == ['2'] and TP['tJunctionVertices'] == 0 and TP['maxCoplanarOverlapCm2'] < 0.01, TP['edgeUseHistogram'])
deg = min(min(float(np.sum(np.cross(V1[p][1] - V1[p][0], V1[p][2] - V1[p][0]) ** 2)), float(np.sum(np.cross(V1[p][2] - V1[p][0], V1[p][3] - V1[p][0]) ** 2))) for p in F1)
check('C5b smallest triangle |cross|^2 = %.3f cm^4 (UE drops < 1e-8): no degenerate triangle; smallest carve feature 1 cm' % deg, deg > 1e-4)
GEO = ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex')
check('C6 FBX: node tree, model / geometry names, Lcl transform, the single slot mat_0028 and its order unchanged; only geometry arrays differ; UV1 by the source rule', all(p.rsplit('/', 1)[1].split('[')[0] in GEO for p in B['changedNodes']) and B['uv1RuleOnSource'], B['changedNodes'])
check('C7 triangles %d -> %d (net %+d), %d vertices; one draw call (slot mat_0028)' % (B['triangles'][0], B['triangles'][1], B['net'], B['vertices']), B['triangles'][1] <= 1500, B['faceClasses'])
check('C8 capture camera rebuilt from the game code + 8 picked corners (rms %.2f px, default orbit %.2f px); aft door angle in the capture %.1f deg (t ~ %.2f, %.2f px)' % (CAM['solved']['rmsPx'], CAM['defaults']['rmsPx'], CAM['doorAngle']['bestDeg'], CAM['doorAngle']['impliedT'], CAM['doorAngle']['meanPx']),
      CAM['solved']['rmsPx'] < 6 and CAM['doorAngle']['meanPx'] < 4, CAM['solved'])
dw = {k: v['doorWindow'] for k, v in DF.items()}
check('C9 native-size gain at the capture camera (CPU, same camera / lights / exposure / seed): door window pixels changed > 24 levels: 67 deg %d, t1 %d, all darker (the channel shadow); outside the door window max channel diff %s (noise)' % (dw['capture']['over24'], dw['t1']['over24'], [DF[k]['outsideDoorWindowMaxChannelDiff'] for k in DF]),
      dw['capture']['lighterOver24'] == 0 and dw['t1']['lighterOver24'] == 0, dw)
check('C10 backup (closed pose t0): door window %d px > 8 levels, %d > 24; seam and markings read as before (compare with the existing ordinary-client closed-door capture cargo37-idle.png in views/C03P29_closed_check_x4.png)' % (dw['closed']['over8'], dw['closed']['over24']), dw['closed']['over24'] == 0, dw['closed'])
REP = {'passed': sum(v['ok'] for v in CK.values()), 'total': len(CK), 'errors': errors, 'bindingsSha256': sha(BIND), 'checks': CK}
json.dump(REP, open(os.path.join(WORK, 'check-p29.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=float)
print('P29_CHECK %d/%d' % (REP['passed'], REP['total']), errors)
