# TL26 helm seat B8 formal material, version A (Claude). Blender step:
#   1. builds SM_TL26_HelmSeat exactly as the B8 export did (same build rules, face order, smoothing, UV1 box projection);
#   2. lays a new UV0 'UVMap': smart projection per material group (pad, shell, arm, grip_band, metal, dark), each group scaled to its texel-density
#      weight, then all islands packed into 0..1 with a margin;
#   3. bakes, on that UV0, in Cycles CPU: group id (EMIT, 1 sample), height of the preview A surface pattern (EMIT), tangent-space normal of the preview A
#      material with its bump (NORMAL, OpenGL), ambient occlusion of the seat alone (AO);
#   4. exports SM_TL26_HelmSeat.fbx with one slot MI_TL26_HelmSeat (same export settings as B8).
# The preview A materials (colour, roughness, bump) come from matsets.A of t2_shots.json, so the bake reproduces what the players chose.
# Args after --: <staging-p0 dir> <B8 pieces.npz> <out dir> <t2_shots.json> <resolution>
# Writes <out>/bake/{id,height,normal,ao}.npy (float32 RES x RES x 4, Blender image order: row 0 = bottom), <out>/bake/uv0.npy (per loop),
#        <out>/fbx/SM_TL26_HelmSeat.fbx, <out>/blend/t3_seat.blend, <out>/data/uv-report.json
import bpy, bmesh, sys, os, json, math, time
import numpy as np
ARGS = sys.argv[sys.argv.index('--') + 1:]; P0, NPZ, OUT, SHOTS, RES = ARGS[:5]; RES = int(RES)
D = np.load(NPZ); jl = lambda p: json.load(open(p, encoding='utf-8')); SW = jl(os.path.join(P0, 'data', 'swatches.json')); MS = jl(SHOTS)['matsets']['A']
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
n = D['n']; off = np.r_[0, np.cumsum(n)]; pts = D['pts']; PART = D['part'].astype(str); ZONE = D['zone'].astype(str); PIECE = D['piece'].astype(str)
SMOOTH = ('_soft', 'shell', 'liner', 'nozzle', 'port_tube', 'port_collar', 'pad_', 'pedestal', 'cover', 'door', 'sampler', 'canister', 'hub', 'lab_stool', 'helm_seat_pedestal', 'mess_table_leg', 'outer_skin', 'leaf', '_rnd')
PT = 'SM_TL26_HelmSeat'; GORD = ['pad', 'shell', 'arm', 'grip_band', 'metal', 'dark']; WEIGHT = {'pad': 1.6, 'shell': 0.85, 'arm': 1.0, 'grip_band': 1.0, 'metal': 0.5, 'dark': 0.5}
def build(name, idx):                                                     # = t1/t2 build(), unchanged geometry, UV0 swatch patches (replaced below), UV1 box projection
    V, F, uv0, uv1 = [], [], [], []
    for f in idx:
        P = pts[off[f]:off[f + 1]]; Pb = (P * [1, -1, 1])[::-1]; b = len(V); V += [tuple(p) for p in Pb]; F.append(list(range(b, b + len(Pb))))
        nrm = np.zeros(3)
        for i in range(len(Pb)): nrm += np.cross(Pb[i], Pb[(i + 1) % len(Pb)])
        nrm /= np.linalg.norm(nrm); t1 = Pb[1] - Pb[0]; t1 /= np.linalg.norm(t1); t2 = np.cross(nrm, t1); c = Pb.mean(0); L = np.c_[(Pb - c) @ t1, (Pb - c) @ t2]; ext = max(np.abs(L).max(), 1e-6)
        s = min(0.02, SW['maxPatchHalfPx'] / ext) / SW['atlas'][0]; uv0.append(np.array(SW['zones'][ZONE[f]]['uv']) + L * s)
        ax = int(np.argmax(np.abs(nrm))); keep = [a for a in range(3) if a != ax]; uv1.append(Pb[:, keep] / 100.0)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    for nm, uvs in (('UVMap', uv0), ('UV1', uv1)):
        lay = me.uv_layers.new(name=nm); k = 0
        for u in uvs:
            for q in u: lay.data[k].uv = (float(q[0]), float(q[1])); k += 1
    me.uv_layers['UVMap'].active = True; me.uv_layers['UVMap'].active_render = True
    sm = [any(PIECE[f].startswith(s) or s in PIECE[f] for s in SMOOTH) for f in idx]
    for poly, s in zip(me.polygons, sm): poly.use_smooth = bool(s)
    bm = bmesh.new(); bm.from_mesh(me); cl = bm.faces.layers.int.new('cloth'); bm.faces.ensure_lookup_table()
    for fi, f in enumerate(idx): bm.faces[fi][cl] = 1 if ('_cloth' in PIECE[f] or '_soft' in PIECE[f]) else 0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and all(f.smooth for f in e.link_faces) and (all(f[cl] for f in e.link_faces) or e.calc_face_angle(0) < math.radians(24))
    bm.faces.layers.int.remove(cl); bm.to_mesh(me); bm.free(); me.update(); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
idx = np.flatnonzero(PART == PT); ob = build(PT, idx); me = ob.data
G = {}
for g, fs in MS['groups'].items():
    for f in fs: G[int(f)] = GORD.index(g)
GID = np.array([G[int(f)] for f in idx]); assert len(GID) == len(me.polygons)
# ---------------------------------------------------------------- bake materials (one per group): preview A material + emission switch + target image
def lin(c): return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)
IMG = bpy.data.images.new('bake', RES, RES, alpha=True, float_buffer=True); IMG.colorspace_settings.name = 'Non-Color'
MATS = []
for gi, g in enumerate(GORD):
    sp = MS['materials'][g]; m = bpy.data.materials.new('bk_' + g); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    b.inputs['Base Color'].default_value = (*lin(sp['srgb']), 1); b.inputs['Roughness'].default_value = sp['rough']; b.inputs['Metallic'].default_value = sp.get('metal', 0.0)
    bp = sp.get('bump'); hout = None
    if bp:
        tc = nt.nodes.new('ShaderNodeTexCoord'); per = bp['periodCm']
        if bp['type'] == 'weave':
            hs = []
            for ax in ('X', 'Y', 'Z'):
                wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = ax; wv.inputs['Scale'].default_value = 2 * math.pi / (20.0 * per); nt.links.new(tc.outputs['Object'], wv.inputs['Vector']); hs.append(wv.outputs['Fac'])
            a1 = nt.nodes.new('ShaderNodeMath'); a1.operation = 'ADD'; nt.links.new(hs[0], a1.inputs[0]); nt.links.new(hs[1], a1.inputs[1]); a2 = nt.nodes.new('ShaderNodeMath'); a2.operation = 'ADD'; nt.links.new(a1.outputs[0], a2.inputs[0]); nt.links.new(hs[2], a2.inputs[1])
            a3 = nt.nodes.new('ShaderNodeMath'); a3.operation = 'DIVIDE'; nt.links.new(a2.outputs[0], a3.inputs[0]); a3.inputs[1].default_value = 3.0; hout = a3.outputs[0]; hraw = a2.outputs[0]
        else:
            no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 1.0 / per; no.inputs['Detail'].default_value = 3.0; nt.links.new(tc.outputs['Object'], no.inputs['Vector']); hout = no.outputs['Fac']; hraw = hout
        bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bp['strength']; bu.inputs['Distance'].default_value = 0.05; nt.links.new(hraw, bu.inputs['Height']); nt.links.new(bu.outputs['Normal'], b.inputs['Normal'])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    cid = nt.nodes.new('ShaderNodeRGB'); cid.outputs[0].default_value = ((gi + 0.5) / 8.0, 0.0, 0.0, 1.0)
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = IMG; nt.nodes.active = tx
    MATS.append({'m': m, 'nt': nt, 'b': b, 'out': out, 'em': em, 'cid': cid, 'h': hout})
    me.materials.append(m)
for poly, gi in zip(me.polygons, GID): poly.material_index = int(gi)
# ---------------------------------------------------------------- UV0: smart projection per group, density weights, pack
t0 = time.time(); bpy.context.view_layer.objects.active = ob; ob.select_set(True); SC.tool_settings.use_uv_select_sync = True
at = me.uv_layers.new(name='atlas'); me.uv_layers.active = at
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE')
for gi, g in enumerate(GORD):
    bpy.ops.mesh.select_all(action='DESELECT'); ob.active_material_index = gi; bpy.ops.object.material_slot_select()
    bpy.ops.uv.smart_project(angle_limit=math.radians(55.0), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode='OBJECT')
at = me.uv_layers['atlas']; NL = len(me.loops); uv = np.zeros(NL * 2); at.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)            # layer references go stale across edit-mode round trips: fetch again
lstart = np.array([p.loop_start for p in me.polygons]); ltot = np.array([p.loop_total for p in me.polygons]); A3 = np.array([p.area for p in me.polygons])
def uv_area(u, s, t): return 0.5 * abs(sum(u[s + i, 0] * u[s + (i + 1) % t, 1] - u[s + (i + 1) % t, 0] * u[s + i, 1] for i in range(t)))
for gi, g in enumerate(GORD):
    ps = np.flatnonzero(GID == gi); au = sum(uv_area(uv, lstart[p], ltot[p]) for p in ps); a3 = A3[ps].sum(); k = WEIGHT[g] * math.sqrt(a3 / au)
    lo = np.concatenate([np.arange(lstart[p], lstart[p] + ltot[p]) for p in ps]); uv[lo] *= k
at.data.foreach_set('uv', uv.ravel()); me.update()
def pack():
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    r = bpy.ops.uv.pack_islands(shape_method='CONCAVE', rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=0.003); print('T3_PACK', r, flush=True)
    bpy.ops.object.mode_set(mode='OBJECT'); u = np.zeros(NL * 2); me.uv_layers['atlas'].data.foreach_get('uv', u); return u.reshape(-1, 2)
def overlaps(u, res=2048):                                                 # polygons whose UV0 covers a texel centre another polygon already covers (strict inside): the later one of each pair
    own = np.full((res, res), -1, np.int32); bad = set()
    for p in range(len(lstart)):
        P = u[lstart[p]:lstart[p] + ltot[p]] * res
        for k in range(1, len(P) - 1):
            T = np.array([P[0], P[k], P[k + 1]]); lo = np.clip(np.floor(T.min(0)).astype(int), 0, res - 1); hi = np.clip(np.ceil(T.max(0)).astype(int), 0, res - 1)
            xs, ys = np.meshgrid(np.arange(lo[0], hi[0] + 1) + 0.5, np.arange(lo[1], hi[1] + 1) + 0.5); (x0, y0), (x1, y1), (x2, y2) = T; d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(d) < 1e-12: continue
            l0 = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / d; l1 = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / d; ins = (l0 > 1e-6) & (l1 > 1e-6) & (1 - l0 - l1 > 1e-6)
            cy = (ys[ins] - 0.5).astype(int); cx = (xs[ins] - 0.5).astype(int); o = own[cy, cx]
            if ((o >= 0) & (o != p)).any(): bad.add(p)
            own[cy, cx] = p
    return sorted(bad)
uv = pack(); REPROJ = []
for it in range(3):                                                        # self-overlapping islands (a curled bead strip folds onto itself in projection): project the overlapping faces again as their own islands, repack
    X = overlaps(uv); print('T3_OVERLAP', it, len(X), flush=True)
    if not X: break
    REPROJ.append(len(X)); Xs = set(X)
    for p in me.polygons: p.select = p.index in Xs
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.smart_project(angle_limit=math.radians(30.0), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    u = np.zeros(NL * 2); me.uv_layers['atlas'].data.foreach_get('uv', u); u = u.reshape(-1, 2)
    for gi, g in enumerate(GORD):                                          # bring the re-projected faces back to the density their group has in the packed layout
        ps = [p for p in X if GID[p] == gi]
        if not ps: continue
        old = np.flatnonzero(GID == gi); kd = math.sqrt(sum(uv_area(uv, lstart[p], ltot[p]) for p in old) / A3[old].sum()); au = sum(uv_area(u, lstart[p], ltot[p]) for p in ps); k = kd * math.sqrt(A3[ps].sum() / au)
        lo = np.concatenate([np.arange(lstart[p], lstart[p] + ltot[p]) for p in ps]); u[lo] *= k; u[lo] += 2.0
    me.uv_layers['atlas'].data.foreach_set('uv', u.ravel()); me.update(); uv = pack()
at = me.uv_layers['atlas']; print('T3_UVRANGE', uv.min(0), uv.max(0), flush=True)
assert uv.min() >= -1e-6 and uv.max() <= 1 + 1e-6, 'pack failed'
me.uv_layers['UVMap'].data.foreach_set('uv', uv.ravel()); me.uv_layers.remove(me.uv_layers['atlas']); me.uv_layers['UVMap'].active = True; me.uv_layers['UVMap'].active_render = True
assert [l.name for l in me.uv_layers] == ['UVMap', 'UV1']
rep = {'resolution': RES, 'loops': NL, 'polygons': len(me.polygons), 'uvMin': uv.min(0).tolist(), 'uvMax': uv.max(0).tolist(), 'groups': {}, 'unwrapSeconds': round(time.time() - t0, 1), 'reprojectedOverlapFaces': REPROJ,
       'method': 'smart projection per group (angle 55 deg), group scale = weight x sqrt(3D area / UV area), pack_islands concave shape, any rotation, scale, margin fraction 0.003', 'weights': WEIGHT}
cov = 0.0
for gi, g in enumerate(GORD):
    ps = np.flatnonzero(GID == gi); au = sum(uv_area(uv, lstart[p], ltot[p]) for p in ps); a3 = A3[ps].sum(); cov += au
    rep['groups'][g] = {'polygons': int(len(ps)), 'areaCm2': round(float(a3), 1), 'uvArea': round(float(au), 5), 'pxPerCm': round(RES * math.sqrt(au / a3), 2)}
rep['uvCoverage'] = round(float(cov), 4); print('T3_UV', json.dumps(rep['groups']), rep['uvCoverage'], flush=True)
os.makedirs(os.path.join(OUT, 'bake'), exist_ok=True); np.save(os.path.join(OUT, 'bake', 'uv0.npy'), uv.astype(np.float64)); np.save(os.path.join(OUT, 'bake', 'gid.npy'), GID)
# ---------------------------------------------------------------- bakes
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.seed = 3; SC.cycles.use_denoising = False
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); SC.world = w; w.light_settings.distance = 8.0
bk = SC.render.bake; bk.target = 'IMAGE_TEXTURES'; bk.margin = 8; bk.margin_type = 'EXTEND'; bk.use_clear = False                          # cleared by hand to alpha 0 before each bake: alpha marks the baked texels
def link_surface(kind):
    for M in MATS:
        nt = M['nt']
        for l in list(M['out'].inputs['Surface'].links): nt.links.remove(l)
        for l in list(M['em'].inputs['Color'].links): nt.links.remove(l)
        if kind == 'id': nt.links.new(M['cid'].outputs[0], M['em'].inputs['Color']); nt.links.new(M['em'].outputs[0], M['out'].inputs['Surface'])
        elif kind == 'height':
            if M['h'] is not None: nt.links.new(M['h'], M['em'].inputs['Color'])
            else: M['em'].inputs['Color'].default_value = (0.5, 0.5, 0.5, 1)
            nt.links.new(M['em'].outputs[0], M['out'].inputs['Surface'])
        else: nt.links.new(M['b'].outputs[0], M['out'].inputs['Surface'])
def bake(name, kind, btype, samples, **kw):
    t = time.time(); link_surface(kind); SC.cycles.samples = samples; IMG.pixels.foreach_set(np.zeros(RES * RES * 4, np.float32))
    SC.cycles.filter_width = 0.01 if kind == 'id' else 1.5
    bpy.ops.object.bake(type=btype, **kw); px = np.empty(RES * RES * 4, np.float32); IMG.pixels.foreach_get(px); np.save(os.path.join(OUT, 'bake', name + '.npy'), px.reshape(RES, RES, 4)); print('T3_BAKE', name, round(time.time() - t, 1), flush=True)
for o2 in bpy.data.objects: o2.select_set(False)
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bake('id', 'id', 'EMIT', 1)
bake('height', 'height', 'EMIT', 4)
bake('normal', 'normal', 'NORMAL', 16, normal_space='TANGENT', normal_r='POS_X', normal_g='POS_Y', normal_b='POS_Z')
bake('ao', 'normal', 'AO', 64)
# ---------------------------------------------------------------- export: one slot MI_TL26_HelmSeat
FM = bpy.data.materials.new('MI_TL26_HelmSeat'); me.materials.clear(); me.materials.append(FM)
for poly in me.polygons: poly.material_index = 0
os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'blend'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'fbx', PT + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                         use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='EDGE', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'blend', 't3_seat.blend'), compress=True)
rep['blender'] = bpy.app.version_string; rep['triangles'] = int(sum(len(p.vertices) - 2 for p in me.polygons)); rep['slot'] = 'MI_TL26_HelmSeat'
json.dump(rep, open(os.path.join(OUT, 'data', 'uv-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('T3_DONE', rep['triangles'], flush=True)
