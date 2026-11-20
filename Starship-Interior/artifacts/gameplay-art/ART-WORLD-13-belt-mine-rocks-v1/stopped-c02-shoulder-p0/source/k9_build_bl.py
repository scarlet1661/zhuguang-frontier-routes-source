# ART-WORLD-13 reshape-c00-cluster-p1 (Claude): build each reshaped private display in the site frame (metres). base = the installed display
# (survey <id>_src.npz) or a prior cut mesh (npz path) or "none"; precuts = planar half-space removals (as k8_cut_bl: n = [towards camera,
# screen right, screen up] in the instance view frame, depth below the outermost vertex); blocks = convex hulls of k9_design points, added by
# exact boolean UNION (or the first block is the base when base = "none"); postcuts as precuts. Labels: 0 kept base surface, 1..k precut /
# postcut planes, 100 + b faces on block b's hull planes. Outward orientation by signed volume.
# Usage: run_bl.ps1 -Script k9_build_bl.py -ScriptArgs "<survey.json>|<blocks3d.json>|<out dir>"
import bpy, bmesh, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; SVJ, BLK, OUT = A[:3]; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; B = lambda v: (float(v[0]), -float(v[1]), float(v[2]))
S = json.load(open(SVJ, encoding='utf-8')); D = json.load(open(BLK, encoding='utf-8'))
cam = S['camera']; E = np.array(cam['eyeCm']) / 100.0; FW, RT, UP = [np.array(x, float) for x in cam['basis']]
def mk(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata([B(v) for v in V], [], [tuple(map(int, f)) for f in F]); me.update(); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return ob
def hull(name, P):
    bm = bmesh.new(); vs = [bm.verts.new(B(p)) for p in P]; r = bmesh.ops.convex_hull(bm, input=vs)
    for g in r.get('geom_interior', []) + r.get('geom_unused', []):
        if isinstance(g, bmesh.types.BMVert) and g.is_valid: bm.verts.remove(g)
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
def frame(c):
    t = E - c; t /= np.linalg.norm(t); r = RT - t * (RT @ t); r /= np.linalg.norm(r); u = np.cross(r, t)
    if u @ UP < 0: u = -u
    return t, r, u
def apply(ob):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me
def cut(ob, W, cutspec, c, planes, tag):
    t, r, u = frame(c); R = float(np.linalg.norm(W - c, axis=1).max()) * 3 + 50
    for k, cs in enumerate(cutspec):
        a, b_, cc = cs['n']; n = a * t + b_ * r + cc * u; n /= np.linalg.norm(n); h = float((W @ n).max() - cs['depth']); planes.append((n, h))
        q = np.cross(n, [0.0, 0.0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0.0, 0.0]); q /= np.linalg.norm(q); w = np.cross(n, q); p0 = c + n * (h - c @ n)
        BV = [p0 + n * s0 + q * s1 + w * s2 for s0 in (0.0, 2 * R) for s1 in (-2 * R, 2 * R) for s2 in (-2 * R, 2 * R)]
        co = mk('cut_%s_%d' % (tag, k), BV, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        md = ob.modifiers.new('c%d' % k, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = co; co.hide_render = co.hide_viewport = True
    apply(ob)
def verts(ob): return np.array([B(v.co) for v in ob.data.vertices])
REP = {}
for iid, spec in D.items():
    z0 = np.load(os.path.join(os.path.dirname(SVJ), iid + '_src.npz')); W0, T0 = z0['W'], z0['T']
    if spec['base'] == 'installed': W, T = W0, T0
    elif spec['base'] == 'none': W, T = None, None
    else: zb = np.load(spec['base']); W, T = zb['V'], zb['F']
    planes = []; hulls = []
    if W is not None:
        ob = mk(iid + '_work', W, T); c = W.mean(0); cut(ob, W, spec['precuts'], c, planes, iid + 'pre')
    else: ob = None
    for bi, bl in enumerate(spec['blocks']):
        if 'plane' in bl:
            n, hh = planes[int(bl['plane'])]; R_ = np.array(bl['rays']); t_ = (hh - E @ n) / (R_ @ n); front = E + R_ * t_[:, None]; P = np.vstack([front, front - n * bl['thick']])
        else: P = np.array(bl['points'])
        h = hull('%s_b%d' % (iid, bi), P); HV = verts(h); HF = np.array([[v for v in p.vertices] for p in h.data.polygons])
        hn = np.cross(HV[HF[:, 1]] - HV[HF[:, 0]], HV[HF[:, 2]] - HV[HF[:, 0]]); hn /= np.linalg.norm(hn, axis=1)[:, None]
        if ((HV[HF].mean(1) - HV.mean(0)) * hn).sum(1).mean() < 0: hn = -hn
        sub = bl.get('mode') == 'subtract'
        hulls.append((-hn if sub else hn, (hn * HV[HF[:, 0]]).sum(1) * (-1 if sub else 1)))
        if ob is None: ob = h; ob.name = iid + '_work'; continue
        md = ob.modifiers.new('u%d' % bi, 'BOOLEAN'); md.operation = 'DIFFERENCE' if sub else 'UNION'; md.solver = 'EXACT'; md.object = h; h.hide_render = h.hide_viewport = True; apply(ob)
    Wc = verts(ob); cut(ob, Wc, spec['postcuts'], Wc.mean(0), planes, iid + 'post')
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:]); bmesh.ops.triangulate(bm, faces=bm.faces)
    V = np.array([B(v.co) for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    vol = np.einsum('ij,ij->i', V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6
    if vol < 0: F = F[:, [0, 2, 1]]
    cen = V[F].mean(1); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
    L = np.zeros(len(F), np.int16)
    for k, (n, h) in enumerate(planes): L[(np.abs(cen @ n - h) < 0.01) & (fn @ n > 0.999)] = k + 1
    for bi, (hn, ho) in enumerate(hulls):
        for n, o in zip(hn, ho): L[(L == 0) & (np.abs(cen @ n - o) < 0.01) & (fn @ n > 0.999)] = 100 + bi
    from collections import Counter
    ec = Counter(tuple(sorted((int(a_), int(b2)))) for f in F for a_, b2 in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))); nonman = sum(1 for v in ec.values() if v != 2)
    np.savez_compressed(os.path.join(OUT, iid + '.npz'), V=V, F=F, LAB=L, PN=np.array([p[0] for p in planes]).reshape(-1, 3), PH=np.array([p[1] for p in planes]), W0=W0, T0=T0)
    REP[iid] = dict(triangles=int(len(F)), before=int(len(T0)), volumeM3=round(float(abs(vol))), nonManifoldEdges=nonman, cutFaces=int(((L > 0) & (L < 100)).sum()), blockFaces=int((L >= 100).sum()))
    print('BUILD', iid, json.dumps(REP[iid]), flush=True)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w'), indent=1); print('BUILD_OK')
