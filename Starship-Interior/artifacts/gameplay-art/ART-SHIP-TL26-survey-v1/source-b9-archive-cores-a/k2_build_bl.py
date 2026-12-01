# TL26-B9 formal A (Claude): k1_build_bl.py plus tag F = the game meshes (k2_low.py) with the baked texture set (k2_tex.py), normal map DirectX converted back to OpenGL.
# TL26 archive cores (Claude): t2_build_bl.py with the B8 matsets replaced by core objects (k1_cores.py): a run whose tag is A or B shows that version's master and control
# cores (rock material: shared layer stack image, grain, drilled side / fresh fracture / drilled end slots, vein for B) in place of SM_TL26_SampleMain / Control. File prefix K1_.
# TL26 helm seat B8 material previews (Claude): t1_build_bl.py plus material sets ("matsets" in the shots file: per set, face groups of the seat with a preview material each,
# Principled with procedural bump: weave / grain / noise in object space, cm); a shot with "matset" shows that set in place of the seat part. File prefix T2_.
# TL26 helm seat round 2 (Claude): b5_build_bl.py with two additions. (1) Pieces whose name contains '_soft' are smoothed across every shared edge, whatever the angle (like the
# '_cloth' pieces of batch 06): the rounded shell bead, the pads and the armrest pads read as one smooth surface each. (2) A shot may ask for "light": "studio" (the room lights and the sun
# off, one large soft key from the side, a weak fill, a dim grey world) or "light": "cabin" (the preview room lights plus the same soft key placed in the cabin); with "grey": "mid" every
# part gets one mid-grey material. File prefix T1_.
# ART-SHIP-TL26 TL26-BATCH-04 (Claude): Blender step, unchanged from batch 03 except the file prefix: the batch 02 builder (b2_build_bl.py: same build rules, export settings and preview lights)
# with two additions for the movable parts of this batch: "follow" in the shots file (a part takes the pose of another part unless the shot poses
# it) and "xf" per shot (4x4 ship-frame transforms from data/placements.json, by state name or given directly).
# One object per FBX part at the ship origin; build frame = (ue_x, -ue_y, ue_z) with the polygon order reversed; UV0 'UVMap' = flat
# patch on the zone's swatch, UV1 = box projection in metres; one slot MI_TL26_Surface (glass part: M_Glass_TwoSided). Pieces whose name contains
# '_rnd' are smooth shaded.
# Args after --: <staging-p0 dir> <pieces.npz> <out dir> <tag> <mode>
#   mode  export:<part,part,...>:<blend name>          writes <out>/fbx/<part>.fbx, <out>/blend/<blend name>.blend, <out>/data/build-report.json
#         render:<samples>[:name,name] <shots.json>    writes <out>/views/raw/B4_<name>_<kind>_<tag>.png and a report per tag
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
ARGS = sys.argv[sys.argv.index('--') + 1:]; P0, NPZ, OUT, TAG, MODE = ARGS[:5]; MODE = MODE.split(':')
D = np.load(NPZ); jl = lambda p: json.load(open(p, encoding='utf-8')); SW = jl(os.path.join(P0, 'data', 'swatches.json')); LAY = jl(os.path.join(P0, 'data', 'layout.json')); MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'; TEX = os.path.join(P0, 'textures')
def surface_material():
    m = bpy.data.materials.new('MI_TL26_Surface'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; T = []
    for f, cs in (('T_TL26_Swatch_BC.png', 'sRGB'), ('T_TL26_Swatch_ORM.png', 'Non-Color')):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, f)); t.image.colorspace_settings.name = cs; t.interpolation = 'Closest'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); T.append(t)
    nt.links.new(T[0].outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[1].outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic']); return m
def plain(name, rgb, rough=0.8, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
def sheet_glass(name, tint, gloss=0.10):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); o = nt.nodes['Material Output']
    t = nt.nodes.new('ShaderNodeBsdfTransparent'); t.inputs['Color'].default_value = (*tint, 1); g = nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0.06; g.inputs['Color'].default_value = (0.9, 0.95, 1.0, 1)
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = gloss; nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs['Surface']); return m
SURF = surface_material(); GLASS = sheet_glass('M_Glass_TwoSided', (0.78, 0.86, 0.90))
n = D['n']; off = np.r_[0, np.cumsum(n)]; pts = D['pts']; PART = D['part'].astype(str); ZONE = D['zone'].astype(str); PIECE = D['piece'].astype(str); OBJ = {}; REP = {}
SMOOTH = ('_soft', 'shell', 'liner', 'nozzle', 'port_tube', 'port_collar', 'pad_', 'pedestal', 'cover', 'door', 'sampler', 'canister', 'hub', 'lab_stool', 'helm_seat_pedestal', 'mess_table_leg', 'outer_skin', 'leaf', '_rnd')
def build(name, idx, mat, glass=False):
    V, F, uv0, uv1 = [], [], [], []
    for f in idx:
        P = pts[off[f]:off[f + 1]]; Pb = (P * [1, -1, 1])[::-1]; b = len(V); V += [tuple(p) for p in Pb]; F.append(list(range(b, b + len(Pb))))
        nrm = np.zeros(3)
        for i in range(len(Pb)): nrm += np.cross(Pb[i], Pb[(i + 1) % len(Pb)])
        nrm /= np.linalg.norm(nrm); t1 = Pb[1] - Pb[0]; t1 /= np.linalg.norm(t1); t2 = np.cross(nrm, t1); c = Pb.mean(0); L = np.c_[(Pb - c) @ t1, (Pb - c) @ t2]; ext = max(np.abs(L).max(), 1e-6)
        if glass: uv0.append(L / 100.0 + 0.5)
        else: s = min(0.02, SW['maxPatchHalfPx'] / ext) / SW['atlas'][0]; uv0.append(np.array(SW['zones'][ZONE[f]]['uv']) + L * s)
        ax = int(np.argmax(np.abs(nrm))); keep = [a for a in range(3) if a != ax]; uv1.append(Pb[:, keep] / 100.0)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); me.materials.append(mat)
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
ALLP = sorted(set(PART.tolist())); WANT = MODE[1].split(',') if MODE[0] == 'export' else ALLP
for part in WANT:
    idx = np.flatnonzero(PART == part); g = part == 'SM_TL26_Glass'; ob = build(part, idx, GLASS if g else SURF, g); OBJ[part] = ob; me = ob.data
    REP[part] = {'triangles': int(sum(len(p.vertices) - 2 for p in me.polygons)), 'vertices': len(me.vertices), 'polygons': len(me.polygons), 'slot': me.materials[0].name, 'zones': sorted(set(ZONE[idx].tolist()))}
if MODE[0] == 'export':
    os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'blend'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
    import io_scene_fbx.export_fbx_bin as fbx_export
    fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
    for part, ob in OBJ.items():
        for o2 in bpy.data.objects: o2.select_set(False)
        ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'fbx', part + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                                 use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='EDGE', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'blend', MODE[2] + '.blend'), compress=True)
    json.dump({'blender': bpy.app.version_string, 'files': REP}, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('B5_BUILD', {k: v['triangles'] for k, v in REP.items()}, flush=True)
if MODE[0] == 'render':
    SH = jl(ARGS[5]); SAMPLES = int(MODE[1]) if len(MODE) > 1 else 64; ONLY = MODE[2].split(',') if len(MODE) > 2 else None; LIGHT_W = 300.0
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.seed = 3; SC.cycles.samples = SAMPLES; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 6
    try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
    except Exception: pass
    SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'; SC.render.image_settings.compression = 60; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0
    bf = lambda p: Vector((float(p[0]), -float(p[1]), float(p[2]))); S4 = Matrix.Diagonal((1, -1, 1, 1))
    CLAY = plain('clay', (0.55, 0.55, 0.54), 0.75); CLAYG = sheet_glass('clay_glass', (0.50, 0.56, 0.62), 0.14); GND = plain('ground', (0.40, 0.41, 0.41), 0.8); PERSON = plain('person', (0.85, 0.36, 0.10), 0.7)
    gz = LAY['groundZ']; gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-20000, -20000, gz), (20000, -20000, gz), (20000, 20000, gz), (-20000, 20000, gz)], [], [[0, 1, 2, 3]]); gm.materials.append(GND); ground = bpy.data.objects.new('ground', gm); SC.collection.objects.link(ground)
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.57, 0.60, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.55; SC.world = w
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(6); so = bpy.data.objects.new('sun', sun); SC.collection.objects.link(so); so.rotation_euler = (math.radians(48), 0, math.radians(-35))
    ROOM = []
    for p in ((1010, -270, 255), (790, -270, 250), (520, -270, 255), (300, -270, 255), (0, -270, 250), (-300, -270, 240), (527, 330, 290), (300, 330, 300), (100, 330, 300), (250, 10, 195)):
        L = bpy.data.lights.new('room', 'POINT'); L.energy = LIGHT_W * 1e4; L.shadow_soft_size = 25.0; o = bpy.data.objects.new('room', L); o.location = bf(p); SC.collection.objects.link(o); ROOM.append(o)
    MID = plain('mid_grey', (0.24, 0.24, 0.235), 0.5)
    def area(name, size, energy):
        L = bpy.data.lights.new(name, 'AREA'); L.shape = 'DISK'; L.size = size; L.energy = energy; o = bpy.data.objects.new(name, L); SC.collection.objects.link(o); return o
    KEY, FILL = area('key', 160.0, 0.0), area('fill', 220.0, 0.0)
    def aim(o, p, t):
        e, tt = bf(p), bf(t); f = (tt - e).normalized(); u = Vector((0, 0, 1)); r = f.cross(u).normalized(); u2 = r.cross(f).normalized(); M = Matrix((r, u2, -f)).transposed().to_4x4(); M.translation = e; o.matrix_world = M
    def lights(s):
        lt = s.get('light'); W0 = (0.55, 0.57, 0.60, 1)
        for o in ROOM: o.hide_render = lt == 'studio'
        so.hide_render = lt == 'studio'; KEY.data.energy = 0.0; FILL.data.energy = 0.0; w.node_tree.nodes['Background'].inputs[0].default_value = W0; w.node_tree.nodes['Background'].inputs[1].default_value = 0.55
        if lt in ('studio', 'cabin'):
            k = s['key']; aim(KEY, k['pos'], k['at']); KEY.data.size = k.get('size', 160.0); KEY.data.energy = k['w']
            if 'fill' in s: f_ = s['fill']; aim(FILL, f_['pos'], f_['at']); FILL.data.size = f_.get('size', 220.0); FILL.data.energy = f_['w']
            if lt == 'studio': w.node_tree.nodes['Background'].inputs[0].default_value = (0.30, 0.32, 0.34, 1); w.node_tree.nodes['Background'].inputs[1].default_value = s.get('world', 0.35)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 2.0; cam.data.clip_end = 30000; SC.collection.objects.link(cam); SC.camera = cam
    def look(eye, target, hfov):
        cam.data.type = 'PERSP'; cam.data.angle = math.radians(hfov); e, t = bf(eye), bf(target); f = (t - e).normalized(); u = Vector((0, 0, 1)); r = f.cross(u).normalized(); u2 = r.cross(f).normalized(); M = Matrix((r, u2, -f)).transposed().to_4x4(); M.translation = e; cam.matrix_world = M
    def capsule(p, r=32.0, h=178.0):
        me = bpy.data.meshes.new('capsule'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r)
        for v in bm.verts: v.co.z = v.co.z + (h / 2 - r if v.co.z > 0 else -(h / 2 - r))
        bm.to_mesh(me); bm.free(); me.materials.append(PERSON); o = bpy.data.objects.new('capsule', me); o.location = bf((p[0], p[1], p[2] + h / 2)); SC.collection.objects.link(o); return o
    DET = {}
    for dn, dd in SH.get('details', {}).items():                          # detail objects: a subset of faces (parts + piece prefixes), posed like their part
        m = np.zeros(len(n), bool)
        for sel in dd['select']: m |= (PART == sel['part']) & (np.array([any(p.startswith(q) for q in sel['pieces']) for p in PIECE]) if 'pieces' in sel else True)
        if m.any(): OBJ[dn] = build(dn, np.flatnonzero(m), SURF, bool((PART[m] == 'SM_TL26_Glass').all())); DET[dn] = dd.get('follow')     # a detail made of panes only gets glass UVs (it is still drawn opaque)
    FOLLOW = {k: v for k, v in SH.get('follow', {}).items() if k != 'note'}; PLP = [p for p in (os.path.join(d, 'placements.json') for d in (os.path.join(OUT, 'data'), os.path.join(os.path.dirname(OUT), 'data'), os.path.dirname(NPZ))) if os.path.exists(p)]; PLS = jl(PLP[0])['states'] if PLP else {}
    def pose(state, xf):
        for o in OBJ.values(): o.matrix_world = Matrix.Identity(4)
        for mid, st in state.items():
            src = MECH[mid]['poses'][st]['partTransforms'] if mid == 'probe' else {p: v[st] for p, v in MECH[mid]['partTransforms'].items()}
            for p, M in src.items():
                if p in OBJ: OBJ[p].matrix_world = S4 @ Matrix(M) @ S4
        for child, parent in FOLLOW.items():                              # the cartridge and the carrier ride on the probe head
            if child in OBJ and parent in OBJ: OBJ[child].matrix_world = OBJ[parent].matrix_world.copy()
        if isinstance(xf, str): xf = PLS.get(xf, {})                      # states of data/placements.json (the work dir's file, also for the base scene, whose parts simply lack the new ones)
        for p, M in (xf or {}).items():
            if p in OBJ: OBJ[p].matrix_world = S4 @ Matrix(M) @ S4
        for dn, fol in DET.items():
            if fol in OBJ: OBJ[dn].matrix_world = OBJ[fol].matrix_world.copy()
    # archive cores (k1): per version A / B, the master sample and the control core as their own objects with a rock material; they ride on the sample parts and
    # replace them in a run whose tag is that version (tag 'now' shows the current parts)
    def lin(c): return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)
    CJ = jl(SH['cores']['spec']); CD = os.path.dirname(SH['cores']['spec']); ROCK = SH['cores']['materials']; CORES = {}
    def node(nt, kind, **kw):
        nd = nt.nodes.new(kind)
        for k, v in kw.items(): setattr(nd, k, v)
        return nd
    def rockmat(name, var, cs, slot):
        rk = ROCK[var]; sl = rk[slot]; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new; tc = nt.nodes.new('ShaderNodeTexCoord')
        dt = node(nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT'); dt.inputs[1].default_value = cs['stackBuild']; L(tc.outputs['Object'], dt.inputs[0])
        ma = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); ma.inputs[1].default_value = 1.0 / CJ['span']; ma.inputs[2].default_value = cs['stackOffset'] / CJ['span']; L(dt.outputs['Value'], ma.inputs[0])
        cx = nt.nodes.new('ShaderNodeCombineXYZ'); cx.inputs['Y'].default_value = 0.5; L(ma.outputs[0], cx.inputs['X'])
        im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.join(CD, 'stack_%s.png' % var), check_existing=True); im.image.colorspace_settings.name = 'sRGB'; im.extension = 'EXTEND'; im.interpolation = 'Linear'; L(cx.outputs[0], im.inputs['Vector'])
        gn = node(nt, 'ShaderNodeTexNoise'); gn.inputs['Scale'].default_value = 1.0 / rk['grainCm']; gn.inputs['Detail'].default_value = 2.0; L(tc.outputs['Object'], gn.inputs['Vector'])
        gm = node(nt, 'ShaderNodeMapRange'); gm.inputs['To Min'].default_value = 1 - rk['grainTone']; gm.inputs['To Max'].default_value = 1 + rk['grainTone']; L(gn.outputs['Fac'], gm.inputs['Value'])
        c1 = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); c1.inputs['Factor'].default_value = 1.0; L(im.outputs['Color'], c1.inputs['A']); L(gm.outputs['Result'], c1.inputs['B'])
        c2 = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); c2.inputs['Factor'].default_value = 1.0; L(c1.outputs['Result'], c2.inputs['A']); c2.inputs['B'].default_value = (sl['tone'], sl['tone'], sl['tone'], 1); col = c2.outputs['Result']; rough = None
        if var == 'B':                                                     # the light vein
            dv = node(nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT'); dv.inputs[1].default_value = cs['veinBuild']; L(tc.outputs['Object'], dv.inputs[0])
            vn = node(nt, 'ShaderNodeTexNoise'); vn.inputs['Scale'].default_value = 2.2; L(tc.outputs['Object'], vn.inputs['Vector'])
            va = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); va.inputs[1].default_value = 0.09; L(vn.outputs['Fac'], va.inputs[0]); va.inputs[2].default_value = cs['veinOffset'] - 0.045
            vs = node(nt, 'ShaderNodeMath', operation='ADD'); L(dv.outputs['Value'], vs.inputs[0]); L(va.outputs[0], vs.inputs[1])
            ab = node(nt, 'ShaderNodeMath', operation='ABSOLUTE'); L(vs.outputs[0], ab.inputs[0]); hw = CJ['veinHalfWidth']
            mr = node(nt, 'ShaderNodeMapRange'); mr.inputs['From Min'].default_value = hw - 0.03; mr.inputs['From Max'].default_value = hw + 0.04; mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0; L(ab.outputs[0], mr.inputs['Value'])
            vc = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(mr.outputs['Result'], vc.inputs['Factor']); L(col, vc.inputs['A']); vcol = [x * sl.get('veinTone', 1.0) for x in lin(rk['vein'])]; vc.inputs['B'].default_value = (*vcol, 1); col = vc.outputs['Result']
            rm = node(nt, 'ShaderNodeMapRange'); rm.inputs['To Min'].default_value = sl['rough']; rm.inputs['To Max'].default_value = rk['veinRough']; L(mr.outputs['Result'], rm.inputs['Value']); rough = rm.outputs['Result']
        L(col, b.inputs['Base Color'])
        if rough is not None: L(rough, b.inputs['Roughness'])
        else: b.inputs['Roughness'].default_value = sl['rough']
        bp = sl['bump']; hs = []
        if bp.get('drillPeriodCm'):
            wv = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X'); wv.inputs['Scale'].default_value = 2 * math.pi / (20.0 * bp['drillPeriodCm']); wv.inputs['Distortion'].default_value = 1.5; L(tc.outputs['Object'], wv.inputs['Vector']); hs.append((wv.outputs['Fac'], bp['drillStrength']))
        fn = node(nt, 'ShaderNodeTexNoise'); fn.inputs['Scale'].default_value = 1.0 / bp['noiseCm']; fn.inputs['Detail'].default_value = 4.0; fn.inputs['Roughness'].default_value = 0.6; L(tc.outputs['Object'], fn.inputs['Vector']); hs.append((fn.outputs['Fac'], bp['noiseStrength']))
        nrm = None
        for h, st in hs:
            bu = node(nt, 'ShaderNodeBump'); bu.inputs['Strength'].default_value = st; bu.inputs['Distance'].default_value = 0.03; L(h, bu.inputs['Height'])
            if nrm is not None: L(nrm, bu.inputs['Normal'])
            nrm = bu.outputs['Normal']
        L(nrm, b.inputs['Normal']); return m
    for key, cs in CJ['cores'].items():
        var, core = key.split('_'); Z = np.load(os.path.join(CD, cs['npz'])); Vs = Z['verts'] * [1, -1, 1]; cnt = Z['faces']; ix = Z['idx']; st_ = np.r_[0, np.cumsum(cnt)]
        Fs = [list(ix[st_[k]:st_[k + 1]][::-1]) for k in range(len(cnt))]
        me = bpy.data.meshes.new('core_' + key); me.from_pydata([tuple(v) for v in Vs], [], Fs); me.update()
        for slot in ('side', 'fracture', 'end'): me.materials.append(rockmat('rock_%s_%s' % (key, slot), var, cs, slot))
        mats = Z['mat']; me.polygons.foreach_set('material_index', mats.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(cnt), bool))
        bm = bmesh.new(); bm.from_mesh(me)
        for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and e.link_faces[0].material_index != e.link_faces[1].material_index and e.calc_face_angle(0) > math.radians(40))
        bm.to_mesh(me); bm.free(); me.update(); ob = bpy.data.objects.new('core_' + key, me); SC.collection.objects.link(ob); CORES[ob.name] = (var, 'SM_TL26_SampleMain' if core == 'main' else 'SM_TL26_SampleControl')
    FORM = SH['cores'].get('formal')                                       # formal A (k2): the game meshes with the baked texture set, tag F
    if FORM:
        FMAT = bpy.data.materials.new('MI_TL26_ArchiveCore'); FMAT.use_nodes = True; nt = FMAT.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; TX = {}
        for k, cs_ in (('BC', 'sRGB'), ('ORM', 'Non-Color'), ('N', 'Non-Color')):
            tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.join(FORM['tex'], 'T_TL26_ArchiveCore_%s.png' % k)); tx.image.colorspace_settings.name = cs_; nt.links.new(uvn.outputs['UV'], tx.inputs['Vector']); TX[k] = tx
        nt.links.new(TX['BC'].outputs['Color'], b.inputs['Base Color']); sorm = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(TX['ORM'].outputs['Color'], sorm.inputs['Color']); nt.links.new(sorm.outputs['Green'], b.inputs['Roughness']); nt.links.new(sorm.outputs['Blue'], b.inputs['Metallic'])
        snrm = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(TX['N'].outputs['Color'], snrm.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(snrm.outputs['Green'], inv.inputs[1])
        cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(snrm.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs[0], cn.inputs['Green']); nt.links.new(snrm.outputs['Blue'], cn.inputs['Blue'])
        nmp = nt.nodes.new('ShaderNodeNormalMap'); nmp.space = 'TANGENT'; nmp.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nmp.inputs['Color']); nt.links.new(nmp.outputs['Normal'], b.inputs['Normal'])
        for core in ('main', 'control'):
            Z = np.load(os.path.join(FORM['low'], 'low_A_%s.npz' % core)); Vs = Z['verts'] * [1, -1, 1]; cnt = Z['faces']; ix = Z['idx']; uvz = Z['uv']; st_ = np.r_[0, np.cumsum(cnt)]
            Fs = [list(ix[st_[k]:st_[k + 1]][::-1]) for k in range(len(cnt))]; U0 = np.concatenate([uvz[st_[k]:st_[k + 1]][::-1] for k in range(len(cnt))])
            me = bpy.data.meshes.new('formal_' + core); me.from_pydata([tuple(v) for v in Vs], [], Fs); me.update(); lay = me.uv_layers.new(name='UVMap'); lay.data.foreach_set('uv', U0.astype(np.float32).ravel())
            me.polygons.foreach_set('use_smooth', np.ones(len(cnt), bool)); bm = bmesh.new(); bm.from_mesh(me)
            for e in bm.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(45)
            bm.to_mesh(me); bm.free(); me.update(); me.materials.append(FMAT); ob = bpy.data.objects.new('core_F_' + core, me); SC.collection.objects.link(ob); CORES[ob.name] = ('F', 'SM_TL26_SampleMain' if core == 'main' else 'SM_TL26_SampleControl')
    out = os.path.join(OUT, 'views', 'raw'); os.makedirs(out, exist_ok=True); RR = []
    for s in SH['shots']:
        if ONLY and s['name'] not in ONLY: continue
        if TAG not in s.get('tags', [TAG]): continue
        show = s.get('show'); pose(s.get('state', {}), s.get('xf')); kind = s['kind']; caps = [capsule(p) for p in s.get('people', [])]
        for name, o in OBJ.items():
            o.hide_render = (name in DET or name in s.get('hide', [])) if show is None else (name not in show); g = name == 'SM_TL26_Glass'; o.material_slots[0].material = ((CLAYG if g else (MID if s.get('grey') == 'mid' else CLAY)) if kind == 'grey' else (GLASS if g else SURF))
        mset = TAG if TAG in ('A', 'B', 'F') else None                          # cores of this version replace the sample parts
        for name, (var, prt) in CORES.items():
            o = bpy.data.objects[name]; o.hide_render = var != mset; o.matrix_world = OBJ[prt].matrix_world.copy()
            if mset: OBJ[prt].hide_render = True
        lights(s); ground.hide_render = bool(s.get('noGround')); SC.view_settings.exposure = float(s.get('exposure', 0.0)); look(s['eye'], s['target'], s['hfov']); fn = 'K1_%s_%s_%s.png' % (s['name'], kind, TAG); SC.render.filepath = os.path.join(out, fn); bpy.ops.render.render(write_still=True)
        for c in caps: bpy.data.objects.remove(c, do_unlink=True)
        RR.append({'file': fn, 'tag': TAG, 'kind': 'grey model' if kind == 'grey' else 'material preview', 'eyeUECm': s['eye'], 'targetUECm': s['target'], 'hfov': s['hfov'], 'size': [1280, 720], 'state': s.get('state', {}), 'placement': s.get('xf') if isinstance(s.get('xf'), str) else ('given in the shots file' if s.get('xf') else 'as authored'), 'shown': 'whole ship' if show is None else show,
                   'people': s.get('people', []), 'exposure': float(s.get('exposure', 0.0)), 'light': s.get('light', 'preview'), 'coreVersion': mset, 'key': s.get('key'), 'fill': s.get('fill'), 'material': 'one mid grey (linear 0.24, roughness 0.5)' if s.get('grey') == 'mid' else kind, 'note': s.get('note', '')}); print('T1_RENDER', fn, flush=True)
    rp = os.path.join(out, 'render-report-%s.json' % TAG); OLD = jl(rp)['renders'] if os.path.exists(rp) else []; NEWF = {r['file'] for r in RR}
    json.dump({'renders': [r for r in OLD if r['file'] not in NEWF] + RR, 'roomLightW': LIGHT_W, 'samples': SAMPLES, 'note': 'Blender Cycles CPU previews (4 threads, AgX, exposure 0, sun + grey world + the plain room point lights of the P0 previews); not client lighting'},
              open(rp, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('B5_BL_DONE', flush=True)
