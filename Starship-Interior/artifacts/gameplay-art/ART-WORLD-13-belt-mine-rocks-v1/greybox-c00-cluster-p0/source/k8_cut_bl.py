# ART-WORLD-13 greybox-c00-cluster-p0 (Claude): planar fracture cuts, one instance at a time, in the site frame (metres). Every cut removes the
# half-space beyond a plane (exact boolean with a box), so each new display lies inside its installed display / query envelope: no new material,
# no new collision, the C00 notch passage can only widen. A cut is given per instance as {"n": [towards camera, screen right, screen up],
# "depth": m}: the plane normal is that combination in the instance's own view frame (towards = unit vector from the instance centre to the eye),
# and the plane sits "depth" metres inside the outermost vertex along the normal. Writes <out>/<id>.npz: V (site m), F, LAB (0 kept surface,
# k = face on cut k), PLANES (n, h), plus the before mesh.
# Usage: run_bl.ps1 -Script k8_cut_bl.py -ScriptArgs "<survey.json>|<params.json>|<out dir>"
import bpy, bmesh, sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; SVJ, PRMJ, OUT = A[:3]; os.makedirs(OUT, exist_ok=True)
sys.dont_write_bytecode = True
SC =bpy.context.scene; B = lambda v: (float(v[0]), -float(v[1]), float(v[2]))
S = json.load(open(SVJ, encoding='utf-8')); P = json.load(open(PRMJ, encoding='utf-8'))
cam = S['camera']; E = np.array(cam['eyeCm']) / 100.0; FW, RT, UP = [np.array(x, float) for x in cam['basis']]
def mk(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata([B(v) for v in V], [], [tuple(map(int, f)) for f in F]); me.update(); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
def frame(c):
    t = E - c; t /= np.linalg.norm(t); r = RT - t * (RT @ t); r /= np.linalg.norm(r); u = np.cross(r, t)
    if u @ UP < 0: u = -u
    return t, r, u
REP = {}
for iid, spec in P['instances'].items():
    inst = S['instances'][iid]; row = inst['row']; AX = np.array([row[k + 'AxisUe'] for k in 'xyz'])
    z0 = np.load(os.path.join(os.path.dirname(SVJ), iid + '_src.npz')); W = z0['W']; T = z0['T']   # written by k8_survey.py from the display FBX
    c = W.mean(0); t, r, u = frame(c); R = float(np.linalg.norm(W - c, axis=1).max()) * 3 + 50
    ob = mk(iid + '_work', W, T); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    planes = []
    for k, cut in enumerate(spec['cuts']):
        a, b_, cc = cut['n']; n = a * t + b_ * r + cc * u; n /= np.linalg.norm(n); h = float((W @ n).max() - cut['depth']); planes.append((n, h))
        q = np.cross(n, [0.0, 0.0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0.0, 0.0]); q /= np.linalg.norm(q); w = np.cross(n, q); p0 = c + n * (h - c @ n)
        BV = [p0 + n * s0 + q * s1 + w * s2 for s0 in (0.0, 2 * R) for s1 in (-2 * R, 2 * R) for s2 in (-2 * R, 2 * R)]
        BF = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        co = mk('cut_%s_%d' % (iid, k), BV, BF); bm = bmesh.new(); bm.from_mesh(co.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(co.data); bm.free()
        md = ob.modifiers.new('cut%d' % k, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = co; co.hide_render = True; co.hide_viewport = True
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces)
    V = np.array([B(v.co) for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    cen = V[F].mean(1); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
    LABl = np.zeros(len(F), np.int16)
    for k, (n, h) in enumerate(planes):
        LABl[(np.abs(cen @ n - h) < 0.01) & (np.abs(fn @ n) > 0.999)] = k + 1
    if (LABl > 0).any():
        sgn = np.mean([fn[j] @ planes[LABl[j] - 1][0] for j in np.where(LABl > 0)[0]])
        if sgn < 0: F = F[:, [0, 2, 1]]
    else:   # no cut face: orient like the source (outward = away from the centroid on average)
        if ((cen - V.mean(0)) * fn).sum(1).mean() < 0: F = F[:, [0, 2, 1]]
    # closed 2-manifold check
    from collections import Counter
    ec = Counter(tuple(sorted((int(a_), int(b2)))) for f in F for a_, b2 in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))); nonman = sum(1 for v in ec.values() if v != 2)
    np.savez_compressed(os.path.join(OUT, iid + '.npz'), V=V, F=F, LAB=LABl, PN=np.array([p[0] for p in planes]).reshape(-1, 3), PH=np.array([p[1] for p in planes]), W0=W, T0=T, frame=np.array([t, r, u]))
    REP[iid] = dict(triangles=int(len(F)), before=int(len(T)), cutFaces=[int((LABl == k + 1).sum()) for k in range(len(planes))], nonManifoldEdges=nonman)
    print('CUT', iid, json.dumps(REP[iid]), flush=True)
    bpy.data.objects.remove(ob)
json.dump(REP, open(os.path.join(OUT, 'cut-report.json'), 'w'), indent=1); print('CUT_OK')
