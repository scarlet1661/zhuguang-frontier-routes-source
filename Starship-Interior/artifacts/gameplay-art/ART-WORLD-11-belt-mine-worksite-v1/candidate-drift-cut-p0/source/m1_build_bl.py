# 砾环 drift cut faces (Claude): closed meshes of the selected design (design-drift-depth-p0 params), site metres. Each slab = front skin along the
# plan polyline, back skin offset by depth along backDir, top (back skin 2 m higher), bottom at z0, two end caps; quads -> Blender, normals
# recalculated outward, triangulated. Face class tags: front / cap -> cut face (slot 1), top / back / bottom -> rock mass (slot 0).
# Usage: run_bl.ps1 -Script m1_build_bl.py -ScriptArgs "<params.json>|<out npz>"
import bpy, bmesh, sys, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; PR = json.load(open(A[0])); OUT = A[1]
allV, allF, allC, allS = [], [], [], []
for si, key in enumerate(('shoulder', 'backwall')):
    s = PR[key]; P = np.array(s['plan'], float); Q = P + np.array(s['backDir'], float) * s['depth']; n = len(P); z0 = s['z0']; zt = np.array(s['ztop'], float)
    V = []
    for i in range(n): V += [[P[i][0], P[i][1], z0], [P[i][0], P[i][1], zt[i]], [Q[i][0], Q[i][1], z0], [Q[i][0], Q[i][1], zt[i] + 2]]
    fb, ft, bb, bt = (lambda i: 4 * i), (lambda i: 4 * i + 1), (lambda i: 4 * i + 2), (lambda i: 4 * i + 3)
    F, C = [], []
    for i in range(n - 1):
        F += [[fb(i), fb(i + 1), ft(i + 1), ft(i)], [ft(i), ft(i + 1), bt(i + 1), bt(i)], [bb(i + 1), bb(i), bt(i), bt(i + 1)], [fb(i + 1), fb(i), bb(i), bb(i + 1)]]; C += ['front', 'top', 'back', 'bottom']
    F += [[fb(0), ft(0), bt(0), bb(0)], [fb(n - 1), bb(n - 1), bt(n - 1), ft(n - 1)]]; C += ['cap', 'cap']
    me = bpy.data.meshes.new(key); me.from_pydata([tuple(v) for v in V], [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    lay = bm.faces.layers.int.new('cls')
    for f, c in zip(bm.faces, C): f[lay] = {'front': 0, 'top': 1, 'back': 2, 'bottom': 3, 'cap': 4}[c]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); res = bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table(); base = sum(len(v) for v in allV)
    Vt = np.array([tuple(v.co) for v in bm.verts]); Ft = np.array([[v.index for v in f.verts] for f in bm.faces]); Ct = np.array([f[lay] for f in bm.faces])
    vol = np.einsum('ij,ij->i', Vt[Ft[:, 0]], np.cross(Vt[Ft[:, 1]], Vt[Ft[:, 2]])).sum() / 6
    if vol < 0: Ft = Ft[:, [0, 2, 1]]
    allV.append(Vt); allF.append(Ft + base); allC.append(Ct); allS.append(np.full(len(Ft), si)); bm.free()
    print('SLAB', key, len(Vt), 'verts', len(Ft), 'tris', 'volume m3 %.0f' % abs(vol))
np.savez(OUT, V=np.vstack(allV), F=np.vstack(allF), CLS=np.concatenate(allC), PART=np.concatenate(allS)); print('BUILD_OK')
