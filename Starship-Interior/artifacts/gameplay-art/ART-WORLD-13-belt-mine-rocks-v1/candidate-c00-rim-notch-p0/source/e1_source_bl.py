# MAIN669 editable source (Claude): one .blend in the RockMain raw FBX frame (centimetres, unit scale 0.01): the source mesh, the wedge cutter, a live
# (unapplied) exact Boolean on a copy, and the delivered result with its UV0 and custom split normals. Also re-checks the delivered FBX against the
# source: triangles kept verbatim must carry the source corner normals and UVs. Usage: run_bl.ps1 -Script e1_source_bl.py -ScriptArgs "<raw npz>|<src fbx>|<new fbx>|<out blend>|<check json>"
import bpy, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; RAW, SRC, NEW, OUTB, CHK = A[:5]
sys.dont_write_bytecode = True; sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
def geo(p):
    d = K.read(p); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; av = lambda n: K.value(n.props[0])
    V = av(g.one('Vertices')).reshape(-1, 3); P = av(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; T = P.reshape(-1, 3); ln = g.one('LayerElementNormal'); lu = g.one('LayerElementUV')
    return V, T, av(ln.one('Normals')).reshape(-1, 3)[av(ln.one('NormalsIndex'))].reshape(-1, 3, 3), av(lu.one('UV')).reshape(-1, 2)[av(lu.one('UVIndex'))].reshape(-1, 3, 2)
V0, T0, N0, U0 = geo(SRC); V1, T1, N1, U1 = geo(NEW)
k0 = {tuple(np.round(V0[t], 4).ravel()): i for i, t in enumerate(T0)}; dn = du = 0.0; nk = 0
for i, t in enumerate(T1):
    j = k0.get(tuple(np.round(V1[t], 4).ravel()))
    if j is not None: nk += 1; dn = max(dn, float(np.abs(N1[i] - N0[j]).max())); du = max(du, float(np.abs(U1[i] - U0[j]).max()))
json.dump({'trianglesKeptSameCornerOrder': nk, 'maxNormalDiff': dn, 'maxUvDiff': du}, open(CHK, 'w'), indent=1); print('CHECK', nk, dn, du, flush=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
R = np.load(RAW)
def mk(name, V, F, NC=None, UV=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); me.update()
    if UV is not None: L = me.uv_layers.new(name='UV0'); L.data.foreach_set('uv', np.asarray(UV, np.float32).reshape(-1))
    if NC is not None: me.normals_split_custom_set([tuple(map(float, n)) for n in np.asarray(NC).reshape(-1, 3)])
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
src = mk('SM_W04_Mine_RockMain_source', V0, T0, N0, U0)
cut = mk('C00_notch_cutter', R['CUT'], R['CUTF']); cut.display_type = 'WIRE'; cut.hide_render = True
live = mk('C00_notch_live_boolean', V0, T0, N0, U0); m = live.modifiers.new('notch', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = cut; live.hide_set(True)
res = mk('SM_W04_Mine_RockMain_C00Notch', V1, T1, N1, U1); src.hide_set(True)
txt = bpy.data.texts.new('README_MAIN669'); txt.write('Raw RockMain FBX frame (cm). C00_notch_cutter is the wedge prism; C00_notch_live_boolean keeps the cut editable (exact Boolean, unapplied).\n'
                                                     'SM_W04_Mine_RockMain_C00Notch = the delivered FBX geometry (UV0 + custom split normals). The C00 instance transform is unchanged.\n')
bpy.ops.wm.save_as_mainfile(filepath=OUTB, compress=True); print('SOURCE_OK', OUTB)
