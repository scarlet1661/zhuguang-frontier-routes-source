# ART-WORLD-13 uvfix of reshape-c00-cluster-p1 (Claude): one targeted UV0 fix for the NEW faces (smoothing group 0) of the six P1 displays.
# The material samples T_W13_BeltRock by UV0 (M_C03_Exterior TexCoord[0]); P1 gave every new triangle its own planar UV with its own integer
# offset, so 76-100 % of new-face samples fell outside the mesh's charts and coplanar neighbours jumped across shared edges.
# Fix: new faces are grouped by plane; each group gets ONE planar projection in the mesh-local (raw FBX) frame with image-up = local +Z (as the
# installed side charts and their 3D-baked bedding), at the instance's installed texel size, placed whole inside one inscribed rectangle of
# the installed charts on the shared 2048 page (own mesh first; RockMass and RockLoose sample the same page). Positions, indices, normals,
# smoothing and every other record stay identical; UV / Tangents / Binormals of the new faces change.
# Usage: python k10_uvfix.py <p1 package dir> <chart dir (k10_uvdiag)> <out dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
P1, CH, OUT = sys.argv[1:4]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k8_attr as KA
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as F_
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-13-belt-mine-rocks-v1'
arr = lambda nd: F_.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F_.array(t, np.asarray(a_).reshape(-1)))
M = json.load(open(os.path.join(P1, 'data', 'mapping.json'), encoding='utf-8')); N = 2048; ERODE = 4
def erode(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1): out &= np.roll(np.roll(m, dy, 0), dx, 1)
    return out
def largest_rect(m):
    """largest axis-aligned rectangle of True cells (histogram method); returns (x0, y0, w, h)"""
    H, W = m.shape; h = np.zeros(W, int); best = (0, 0, 0, 0, 0)
    for y in range(H):
        h = np.where(m[y], h + 1, 0); st = []
        for x in range(W + 1):
            cur = h[x] if x < W else 0; start = x
            while st and st[-1][1] >= cur:
                s, hh = st.pop(); a = hh * (x - s)
                if a > best[0]: best = (a, s, y - hh + 1, x - s, hh)
                start = s
            st.append((start, cur))
    return best[1:]
rects = {}
for kind in ('RockMain', 'RockB', 'Boulder'):
    m = erode(np.load(os.path.join(CH, 'charts_%s.npy' % kind)), ERODE)[::2, ::2]; lst = []      # half resolution search
    for _ in range(8):
        x0, y0, w, h = largest_rect(m)
        if w * h < 16: break
        lst.append((2 * int(x0), 2 * int(y0), 2 * int(w), 2 * int(h))); m[y0:y0 + h, x0:x0 + w] = False
    rects[kind] = lst; print(kind, lst[:4])
REP = dict(rectangles=rects, erodePx=ERODE, instances={})
for iid, r in M['instances'].items():
    kind = r['row']['asset'].split('_')[-1]; src_fbx = os.path.join(P1, r['proposedDisplay']['fbx']); scale = r['row']['scale']
    srcm = KA.unpack(os.path.join(GA, 'candidate-rocks-p0', 'fbx', 'SM_W04_Mine_%s.fbx' % kind)); sT = srcm['tris']
    dens = float(np.median(np.linalg.norm(srcm['uv'][:, 1] - srcm['uv'][:, 0], axis=1) * N / np.maximum(np.linalg.norm(sT[:, 1] - sT[:, 0], axis=1), 1e-9)))   # page px per raw cm
    d = F_.read(src_fbx); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
    V = arr(g.one('Vertices')).reshape(-1, 3); P = arr(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; T = P.reshape(-1, 3)
    LU = g.one('LayerElementUV'); UV = arr(LU.one('UV')).reshape(-1, 2).copy(); UI = arr(LU.one('UVIndex')); assert (UI == np.arange(len(UI))).all()
    NRM = arr(g.one('LayerElementNormal').one('Normals')).reshape(-1, 3); assert (arr(g.one('LayerElementNormal').one('NormalsIndex')) == np.arange(len(UI))).all()
    sm = arr(g.one('LayerElementSmoothing').one('Smoothing')); new = np.flatnonzero(sm == 0)
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
    # region growing over shared edges: a new triangle joins a group when its normal is within 25 deg of the group's area-weighted mean normal
    from collections import defaultdict
    adj = defaultdict(list); newset = set(new.tolist())
    for f in new:
        for j in range(3):
            adj[(min(T[f, j], T[f, (j + 1) % 3]), max(T[f, j], T[f, (j + 1) % 3]))].append(f)
    nb = defaultdict(list)
    for fs in adj.values():
        if len(fs) == 2: nb[fs[0]].append(fs[1]); nb[fs[1]].append(fs[0])
    area = 0.5 * np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    groups = []; done = set(); COS = np.cos(np.radians(25))
    for seed in sorted(new, key=lambda f: -area[f]):
        if seed in done: continue
        gf = [seed]; done.add(seed); acc = fn[seed] * area[seed]; front = [seed]
        while front:
            f = front.pop()
            for h_ in nb[f]:
                if h_ in done or h_ not in newset: continue
                mn = acc / np.linalg.norm(acc)
                if fn[h_] @ mn >= COS: done.add(h_); gf.append(h_); acc = acc + fn[h_] * area[h_]; front.append(h_)
        groups.append(dict(n=acc / np.linalg.norm(acc), f=gf))
    used = {k: 0 for k in rects}; grep = []
    for gi, gr in enumerate(sorted(groups, key=lambda q: -sum(area[f] for f in q['f']))):
        n = gr['n']; up = np.array([0, 0, 1.0]); w = up - n * (up @ n)
        if np.linalg.norm(w) < 0.2: w = np.array([1.0, 0, 0]) - n * n[0]
        w /= np.linalg.norm(w); q = np.cross(w, n)
        Pv = V[np.unique(T[gr['f']])]; a = Pv @ q * dens; b = Pv @ w * dens; ext = np.array([a.max() - a.min(), b.max() - b.min()])
        cand = [(k, rc) for k in [kind] + [x for x in rects if x != kind] for rc in rects[k]]
        own = [(k, rc) for k, rc in cand if k == kind and rc[2] >= ext[0] and rc[3] >= ext[1]]
        oth = [(k, rc) for k, rc in cand if k != kind and rc[2] >= ext[0] and rc[3] >= ext[1]]
        if own: k, rc = own[used[kind] % len(own)]; used[kind] += 1; s = 1.0              # own charts first, rotated so neighbours differ
        elif oth: k, rc = oth[used[oth[0][0]] % len(oth)]; used[oth[0][0]] += 1; s = 1.0
        else: k, rc = max(cand, key=lambda kr: min(kr[1][2] / ext[0], kr[1][3] / ext[1])); s = min(rc[2] / ext[0], rc[3] / ext[1])
        cx, cy = rc[0] + rc[2] / 2, rc[1] + rc[3] / 2
        for f in gr['f']:
            for j in range(3):
                c = 3 * f + j; p = V[T[f, j]]; px = cx + ((p @ q) * dens - (a.min() + a.max()) / 2) * s; py = cy - ((p @ w) * dens - (b.min() + b.max()) / 2) * s
                UV[c] = (px / N, 1 - py / N)
        Pg = V[T[gr['f']]].reshape(-1, 3); dev = float(np.degrees(np.arccos(np.clip(min(fn[f] @ n for f in gr['f']), -1, 1))))
        grep.append(dict(triangles=len(gr['f']), maxNormalDeviationDeg=round(dev, 1), maxStretch=round(1 / np.cos(np.radians(dev)), 3), extentPx=np.round(ext, 1).tolist(),
                         chartKind=k, rect=list(rc), scale=round(float(s), 3), texelCmSite=round(float(scale / (dens * s)), 1)))
    # tangents / binormals for the new faces from the new UVs (same construction as k9_fbx)
    TA = arr(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3).copy(); BI = arr(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3).copy()
    for f in new:
        p = V[T[f]]; e1, e2 = p[1] - p[0], p[2] - p[0]; uv = UV[3 * f:3 * f + 3]; d1, d2 = uv[1] - uv[0], uv[2] - uv[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
        Tt, Bt = ((e1 * d2[1] - e2 * d1[1]) / r_, (e2 * d1[0] - e1 * d2[0]) / r_) if abs(r_) > 1e-14 else (e1, e2)
        for j in range(3):
            nn = NRM[3 * f + j]; tt = Tt - nn * (Tt @ nn); tt = tt / max(np.linalg.norm(tt), 1e-12); sg = 1.0 if np.cross(nn, tt) @ Bt >= 0 else -1.0; TA[3 * f + j] = tt; BI[3 * f + j] = np.cross(nn, tt) * sg
    put(LU.one('UV'), 'd', UV); put(g.one('LayerElementTangent').one('Tangents'), 'd', TA); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BI)
    name = os.path.basename(src_fbx)[:-4] + 'UV'; data = F_.write_bytes(d); dst = os.path.join(OUT, 'fbx', name + '.fbx'); open(dst, 'wb').write(data)
    # identity of every other record: compare the re-read file with P1 record by record
    a_ = F_.read(src_fbx); b_ = F_.read(dst); diff = []
    def walk(x, y, path):
        if x.name != y.name or len(x.kids) != len(y.kids): diff.append(path + '/' + x.name + ':structure'); return
        if len(x.props) != len(y.props) or any(not np.array_equal(np.asarray(F_.value(p)), np.asarray(F_.value(q))) for p, q in zip(x.props, y.props)): diff.append(path + '/' + x.name)
        for cx_, cy_ in zip(x.kids, y.kids): walk(cx_, cy_, path + '/' + x.name)
    for x, y in zip(a_['top'], b_['top']): walk(x, y, '')
    REP['instances'][iid] = dict(source=dict(fbx=r['proposedDisplay']['fbx'], sha256=r['proposedDisplay']['sha256']), fbx='fbx/%s.fbx' % name, sha256=hashlib.sha256(data).hexdigest(),
                                 newTriangles=int(len(new)), planeGroups=grep, changedRecords=sorted(set(diff)), installedTexelCmSite=round(float(scale / dens), 1))
    print(iid, len(new), 'groups', len(grep), 'changed', sorted(set(diff)), [(x['chartKind'], x['scale'], x['texelCmSite']) for x in grep][:6])
json.dump(REP, open(os.path.join(OUT, 'uvfix-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
