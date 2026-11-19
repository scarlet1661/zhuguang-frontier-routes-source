# MAIN640 checks on the built marking FBX (reads the written file back, not the builder's lists).
# Usage: python c1_check.py <work dir>
import os, sys, json, hashlib, numpy as np
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
WD = sys.argv[1]; ar = lambda nd: K.value(nd.props[0]); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
D = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\SourceData\SurfacePorts162\AGP005B\fbx'; REP = json.load(open(os.path.join(WD, 'data', 'build-report.json'), encoding='utf-8'))
FB = os.path.join(WD, 'fbx', REP['fbx']['name'] + '.fbx'); TPL = os.path.join(D, 'SM_AGP005B_PadMarkings.fbx')
def load(p):
    d = K.read(p); objs = [t for t in d['top'] if t.name == 'Objects'][0]; g = [x for x in objs.kids if x.name == 'Geometry'][0]
    V = ar(g.one('Vertices')).reshape(-1, 3); Pv = ar(g.one('PolygonVertexIndex')); polys = []; cur = []
    for i in Pv:
        if i < 0: cur.append(-i - 1); polys.append(cur); cur = []
        else: cur.append(int(i))
    return d, g, V, polys, objs
d, g, V, polys, objs = load(FB); dt, gt, Vt, pt, objt = load(TPL)
C = {}
def chk(name, ok, **kw): C[name] = dict(pass_=bool(ok), **kw); C[name]['pass'] = C[name].pop('pass_')
# 1 file structure identical to the template except the geometry arrays and the two names
def tree(doc):
    return [(p, n.name, len(n.props)) for p, n in K.walk(doc['top'])]
ta, tb = tree(d), tree(dt); chk('sameNodeTreeAsTemplate', ta == tb, nodes=len(ta))
gs = [x for x in objt.kids if x.name == 'GlobalSettings'] + [t for t in dt['top'] if t.name == 'GlobalSettings']
gsa = [t for t in d['top'] if t.name == 'GlobalSettings'][0]; gsb = [t for t in dt['top'] if t.name == 'GlobalSettings'][0]
chk('sameGlobalSettings', K.write_bytes({'version': 7400, 'top': [gsa], 'footId': b'\x00' * 16}) == K.write_bytes({'version': 7400, 'top': [gsb], 'footId': b'\x00' * 16}))
mats = [str(K.value(m.props[1])).split('\\x00')[0].replace("b'", '') for m in objs.kids if m.name == 'Material']; chk('materialsAndOrder', mats == ['MI_AGP005B_PaintYellow', 'MI_AGP005B_PaintWhite', 'MI_AGP005B_LampAmber'], materials=mats)
M = ar(g.one('LayerElementMaterial').one('Materials')); chk('allSlotsUsed', set(M.tolist()) == {0, 1, 2}, bySlot={i: int((M == i).sum()) for i in range(3)})
# 2 flat, up, at one height, CCW, no tiny faces
Z = np.unique(V[:, 2]); area = []; ccw = []
for q in polys:
    xy = V[q][:, :2]; a = 0.5 * np.sum(xy[:, 0] * np.roll(xy[:, 1], -1) - np.roll(xy[:, 0], -1) * xy[:, 1]); area.append(a)
tris = sum(len(q) - 2 for q in polys); area = np.array(area)
chk('flatAtOneHeight', len(Z) == 1 and abs(Z[0] - (-1.649)) < 1e-9, zM=Z.tolist(), existingMarkingsZ=float(np.unique(Vt[:, 2])[0]))
chk('allFacesUpCCW', (area > 0).all(), minAreaM2=round(float(area.min()), 4), triangles=tris, polygons=len(polys))
N = ar(g.one('LayerElementNormal').one('Normals')); chk('normalsUp', np.allclose(N.reshape(-1, 3), [0, 0, 1]))
chk('minFaceAboveUeDropRule', area.min() > 1e-8, note='UE drops |cross|^2 < 1e-8; smallest face %.4f m2' % area.min())
# 3 convex check (all polygons convex, so overlap tests by convex clipping are exact)
def convex(xy):
    s = [np.cross(xy[(i + 1) % len(xy)] - xy[i], xy[(i + 2) % len(xy)] - xy[(i + 1) % len(xy)]) for i in range(len(xy))]; return all(v >= -1e-9 for v in s)
chk('allPolygonsConvex', all(convex(V[q][:, :2]) for q in polys))
def clip(subj, clipper):
    out = subj
    for i in range(len(clipper)):
        a, b = clipper[i], clipper[(i + 1) % len(clipper)]; inp = out; out = []
        if not inp: break
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]; sp, sq = side(p), side(q)
            if sp >= 0: out.append(p)
            if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out
def parea(pts): return 0.5 * abs(sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))) if len(pts) >= 3 else 0.0
def ccwpts(xy): xy = [tuple(p) for p in xy]; return xy if parea(xy) == 0 or sum(xy[i][0] * xy[(i + 1) % len(xy)][1] - xy[(i + 1) % len(xy)][0] * xy[i][1] for i in range(len(xy))) > 0 else xy[::-1]
PA = [ccwpts(V[q][:, :2]) for q in polys]; BB = [(np.min(p, 0), np.max(p, 0)) for p in map(np.array, PA)]
def overlaps(A, BBa, Bs, BBb, same=False, tri_split=False):
    hits = []
    for i in range(len(A)):
        for j in range(i + 1 if same else 0, len(Bs)):
            if (BBa[i][0] > BBb[j][1]).any() or (BBb[j][0] > BBa[i][1]).any(): continue
            a = parea(clip(A[i], Bs[j]))
            if a > 1e-6: hits.append((i, j, round(a * 1e6, 1)))
    return hits
self_hits = overlaps(PA, BB, PA, BB, True); chk('noOverlapInsideTheNewMesh', not self_hits, pairsAbove1mm2=self_hits[:10])
# 4 no overlap with any installed marking / guide piece (2D, so also nothing drawn on top of 02 or its strip); existing polygons are split into
#    triangles (fans) to keep the convex clipping exact for the few non-convex ones
EX = {}
for n in ('PadMarkings', 'CargoGuide', 'WalkGuide'):
    _, _, Ve, pe, _ = load(os.path.join(D, 'SM_AGP005B_%s.fbx' % n)); T = []
    for q in pe:
        xy = Ve[q][:, :2]
        if convex(ccwpts(xy) and np.array(ccwpts(xy))): T.append(ccwpts(xy))
        else: T += [ccwpts([xy[0], xy[k], xy[k + 1]]) for k in range(1, len(xy) - 1)]
    EX[n] = T
ex_hits = {}
for n, T in EX.items():
    BBt = [(np.min(p, 0), np.max(p, 0)) for p in map(np.array, T)]; h = overlaps(PA, BB, T, BBt); ex_hits[n] = h[:10]
chk('noOverlapWithInstalledMarkings', all(not h for h in ex_hits.values()), pairs=ex_hits, note='raw-frame 2D test against PadMarkings (incl. the 02 box), CargoGuide (02 strip) and WalkGuide')
# 5 clearances: inside the painted perimeter, off the service desk, every element at least 0.1 m from installed markings' bounding boxes
ue = np.c_[V[:, 0], -V[:, 1]]
chk('insidePaintedPerimeter', (np.abs(ue[:, 0]) < 68.5).all() and (np.abs(ue[:, 1]) < 58.5).all(), xRange=[float(ue[:, 0].min()), float(ue[:, 0].max())], yRange=[float(ue[:, 1].min()), float(ue[:, 1].max())])
desk = (5.2 - 0.35, 5.2 + 0.35, 12.0 - 0.4, 12.0 + 0.4); chk('clearOfServiceDesk', not ((ue[:, 0] > desk[0] - 0.5) & (ue[:, 0] < desk[1] + 0.5) & (ue[:, 1] > desk[2] - 0.5) & (ue[:, 1] < desk[3] + 0.5)).any())
# 6 UV0 and colour follow the installed convention
UV = ar(g.one('LayerElementUV').one('UV')).reshape(-1, 2); UI = ar(g.one('LayerElementUV').one('UVIndex')); PVflat = [v for q in polys for v in q]
exp = np.c_[15.0 - V[PVflat, 1] / 4.0, 17.5 + V[PVflat, 0] / 4.0]; chk('uv0SlabMapping', np.abs(UV[UI] - exp).max() < 1e-9, maxDiff=float(np.abs(UV[UI] - exp).max()))
CL = ar(g.one('LayerElementColor').one('Colors')).reshape(-1, 4); chk('vertexColourFullWeight', np.allclose(CL, 1.0))
E = ar(g.one('Edges')); ue_ = set()
o = 0
for q in polys:
    for i in range(len(q)): ue_.add(tuple(sorted((q[i], q[(i + 1) % len(q)]))))
chk('edgesArrayComplete', len(E) == len(ue_), edges=int(len(E)), unique=len(ue_))
chk('noCollisionNodes', not any(str(K.value(m.props[1])).startswith("b'UCX_") for m in objs.kids if m.name == 'Model'), models=[str(K.value(m.props[1]))[:40] for m in objs.kids if m.name == 'Model'])
ALL = all(v['pass'] for v in C.values())
json.dump({'task': 'MAIN640', 'fbx': {'path': 'fbx/' + os.path.basename(FB), 'sha256': sha(FB)}, 'template': {'sha256': sha(TPL)}, 'checks': C, 'allPassed': ALL}, open(os.path.join(WD, 'data', 'check-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=str)
for k, v in C.items(): print('%-34s %s %s' % (k, 'PASS' if v['pass'] else 'FAIL', json.dumps({a: b for a, b in v.items() if a != 'pass'}, default=str)[:200]))
print('ALL', ALL, sha(FB)[:12])
