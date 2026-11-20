# Industrial port trade counter slot (Claude): Blender exact-boolean build. The counter (raw FBX cm) is a set of interpenetrating closed shells;
# every shell whose box meets a cutter gets the cutters subtracted on its own (exact solver), the others are kept untouched, so the visible
# union is "original minus slot" and nothing outside the slot is re-meshed.
# Usage: run_bl.ps1 -Script d1_build_bl.py -ScriptArgs "<in npz V,F>|<cutters json>|<out npz>"
import bpy, bmesh, sys, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; INP, CUT, OUT = A[:3]
z = np.load(INP); V, F = z['V'], z['F']; C = json.load(open(CUT))
SC = bpy.context.scene
# connected components by shared vertices
par = list(range(len(V)))
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for f in F:
    for a, b in ((f[0], f[1]), (f[1], f[2])):
        ra, rb = find(int(a)), find(int(b))
        if ra != rb: par[ra] = rb
comp = np.array([find(int(f[0])) for f in F]); ids = sorted(set(comp.tolist()))
cuts = [np.array(c['points'], float) for c in C['cutters']]
cmin = np.min([c.min(0) for c in cuts], 0); cmax = np.max([c.max(0) for c in cuts], 0)
def mk(name, Vv, Ff):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in Vv], [], [tuple(map(int, f)) for f in Ff]); me.update()
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
def hull(name, P):
    bm = bmesh.new(); vs = [bm.verts.new(tuple(map(float, p))) for p in P]; r = bmesh.ops.convex_hull(bm, input=vs)
    for g in r.get('geom_interior', []) + r.get('geom_unused', []):
        if isinstance(g, bmesh.types.BMVert) and g.is_valid: bm.verts.remove(g)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.hide_viewport = ob.hide_render = True; return ob
cutobs = [hull('cut%d' % i, c) for i, c in enumerate(cuts)]
outV, outF, outSrc, rep = [], [], [], []
hitV, hitF = [], []
vol = lambda X, T: np.einsum('ij,ij->i', X[T[:, 0]], np.cross(X[T[:, 1]], X[T[:, 2]])).sum()
for cid in ids:
    fidx = np.flatnonzero(comp == cid); vi = np.unique(F[fidx]); remap = {int(v): i for i, v in enumerate(vi)}
    Vc = V[vi]; Fc = np.array([[remap[int(x)] for x in F[f]] for f in fidx])
    hit = (Vc.max(0) > cmin).all() and (Vc.min(0) < cmax).all()
    if hit:
        # cut shells are merged and handled together below, so overlapping boxes give ONE set of cut faces (no coincident duplicates)
        hitF.append(Fc + sum(len(x) for x in hitV)); hitV.append(Vc)
        rep.append(dict(shell=int(cid), faces=int(len(fidx)), cut=True, bbox=[Vc.min(0).tolist(), Vc.max(0).tolist()])); continue
    src = fidx; rep.append(dict(shell=int(cid), faces=int(len(fidx)), cut=False))
    base = sum(len(x) for x in outV); outV.append(Vc); outF.append(Fc + base); outSrc.append(src)
Vh, Fh = np.vstack(hitV), np.vstack(hitF); ob = mk('cutshells', Vh, Fh)
for co in cutobs:
    md = ob.modifiers.new('d', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.use_self = True; md.object = co
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me
bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:]); bmesh.ops.triangulate(bm, faces=bm.faces)
Vn = np.array([tuple(v.co) for v in bm.verts]); Fn = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
if np.sign(vol(Vn, Fn)) != np.sign(vol(Vh, Fh)): Fn = Fn[:, [0, 2, 1]]
rep.append(dict(mergedCutShells=len(hitV), facesBefore=int(len(Fh)), facesAfter=int(len(Fn))))
base = sum(len(x) for x in outV); outV.append(Vn); outF.append(Fn + base); outSrc.append(np.full(len(Fn), -1))
np.savez(OUT, V=np.vstack(outV), F=np.vstack(outF), SRC=np.concatenate(outSrc))
json.dump(rep, open(OUT[:-4] + '_report.json', 'w'), indent=1); print('BUILD_OK', sum(1 for r in rep if r.get('cut')), 'shells cut of', len(rep) - 1)
