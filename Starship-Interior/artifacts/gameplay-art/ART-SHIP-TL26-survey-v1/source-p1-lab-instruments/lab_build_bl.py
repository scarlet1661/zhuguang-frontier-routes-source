# ART-SHIP-TL26 TL26-LAB-01 (Claude): Blender step, derived from source-p0/tl_build_bl.py (same build rules, same export settings, same preview lights).
# Builds the ship parts from a pieces.npz: tag 'p0' = the frozen staging-p0 pieces, tag 'cand' = <work>/data/pieces.npz (the two instruments replaced).
# One object per FBX part at the ship origin; build frame = (ue_x, -ue_y, ue_z) with the polygon order reversed; UV0 'UVMap' = flat patch on the zone's
# swatch, UV1 = box projection in metres; one slot MI_TL26_Surface. Only change to the build rules: pieces whose name contains '_rnd' are smooth shaded
# (no P0 piece name contains it).
# Args after --: <staging-p0 dir> <work dir> <tag p0|cand> modes...     modes: export | render:<sets>[:samples[:only,names]]   sets: pair, grey
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
ARGS = sys.argv[sys.argv.index('--') + 1:]; P0, WORK, TAG = ARGS[0], ARGS[1], ARGS[2]; MODES = ARGS[3:]; PARTX = 'SM_TL26_Interior_Sample'
D = np.load(os.path.join(P0 if TAG == 'p0' else WORK, 'data', 'pieces.npz')); jl = lambda p: json.load(open(p, encoding='utf-8')); SW = jl(os.path.join(P0, 'data', 'swatches.json')); LAY = jl(os.path.join(P0, 'data', 'layout.json'))
MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
TEX = os.path.join(P0, 'textures')
def surface_material():
    m = bpy.data.materials.new('MI_TL26_Surface'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; T = []
    for f, cs in (('T_TL26_Swatch_BC.png', 'sRGB'), ('T_TL26_Swatch_ORM.png', 'Non-Color')):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, f)); t.image.colorspace_settings.name = cs; t.interpolation = 'Closest'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); T.append(t)
    nt.links.new(T[0].outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[1].outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic']); return m
def plain(name, rgb, rough=0.8, metal=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Alpha'].default_value = alpha; return m
def sheet_glass(name, tint, gloss=0.10):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); o = nt.nodes['Material Output']
    t = nt.nodes.new('ShaderNodeBsdfTransparent'); t.inputs['Color'].default_value = (*tint, 1); g = nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0.06; g.inputs['Color'].default_value = (0.9, 0.95, 1.0, 1)
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = gloss; nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs['Surface']); return m
SURF = surface_material(); GLASS = sheet_glass('M_Glass_TwoSided', (0.78, 0.86, 0.90))
n = D['n']; off = np.r_[0, np.cumsum(n)]; pts = D['pts']; PART = D['part']; ZONE = D['zone']; PIECE = D['piece']; OBJ = {}; REP = {}
SMOOTH = ('shell', 'liner', 'nozzle', 'port_tube', 'port_collar', 'pad_', 'pedestal', 'cover', 'door', 'sampler', 'canister', 'hub', 'lab_stool', 'helm_seat_pedestal', 'mess_table_leg', 'outer_skin', 'leaf', '_rnd')
def build(name, idx, mat):
    V, F, uv0, uv1 = [], [], [], []
    for f in idx:
        P = pts[off[f]:off[f + 1]]; Pb = (P * [1, -1, 1])[::-1]; b = len(V); V += [tuple(p) for p in Pb]; F.append(list(range(b, b + len(Pb))))
        nrm = np.zeros(3)
        for i in range(len(Pb)): nrm += np.cross(Pb[i], Pb[(i + 1) % len(Pb)])
        nrm /= np.linalg.norm(nrm); t1 = Pb[1] - Pb[0]; t1 /= np.linalg.norm(t1); t2 = np.cross(nrm, t1); c = Pb.mean(0); L = np.c_[(Pb - c) @ t1, (Pb - c) @ t2]; ext = max(np.abs(L).max(), 1e-6)
        if str(PART[f]) == 'SM_TL26_Glass': uv0.append(L / 100.0 + 0.5)
        else: s = min(0.02, SW['maxPatchHalfPx'] / ext) / SW['atlas'][0]; uv0.append(np.array(SW['zones'][str(ZONE[f])]['uv']) + L * s)
        ax = int(np.argmax(np.abs(nrm))); keep = [a for a in range(3) if a != ax]; uv1.append(Pb[:, keep] / 100.0)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); me.materials.append(mat)
    for nm, uvs in (('UVMap', uv0), ('UV1', uv1)):
        lay = me.uv_layers.new(name=nm); k = 0
        for u in uvs:
            for q in u: lay.data[k].uv = (float(q[0]), float(q[1])); k += 1
    me.uv_layers['UVMap'].active = True; me.uv_layers['UVMap'].active_render = True
    sm = [any(str(PIECE[f]).startswith(s) or s in str(PIECE[f]) for s in SMOOTH) for f in idx]
    for poly, s in zip(me.polygons, sm): poly.use_smooth = bool(s)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and all(f.smooth for f in e.link_faces) and e.calc_face_angle(0) < math.radians(24)
    bm.to_mesh(me); bm.free(); me.update(); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
EXPORT = 'export' in MODES
for part in ([PARTX] if EXPORT else sorted(set(PART.tolist()))):
    idx = np.flatnonzero(PART == part); ob = build(part, idx, GLASS if part == 'SM_TL26_Glass' else SURF); OBJ[part] = ob; me = ob.data
    REP[part] = {'triangles': int(sum(len(p.vertices) - 2 for p in me.polygons)), 'vertices': len(me.vertices), 'polygons': len(me.polygons), 'slot': me.materials[0].name, 'zones': sorted(set(ZONE[idx].tolist()))}
if EXPORT:
    os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
    import io_scene_fbx.export_fbx_bin as fbx_export
    fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
    ob = OBJ[PARTX]; ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', PARTX + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                             use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='EDGE', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'TL26_lab_instruments.blend'), compress=True)
    json.dump({'blender': bpy.app.version_string, 'files': REP}, open(os.path.join(WORK, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('LAB_BUILD', REP[PARTX], flush=True)
RSETS = [m.split(':') for m in MODES if m.startswith('render')]
if RSETS:
    SETS = RSETS[0][1].split(','); SAMPLES = int(RSETS[0][2]) if len(RSETS[0]) > 2 else 64; LIGHT_W = 300.0; ONLY = RSETS[0][3].split(',') if len(RSETS[0]) > 3 else None
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.seed = 3; SC.cycles.samples = SAMPLES; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 6
    try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
    except Exception: pass
    SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0
    bf = lambda p: Vector((float(p[0]), -float(p[1]), float(p[2]))); S4 = Matrix.Diagonal((1, -1, 1, 1))
    CLAY = plain('clay', (0.55, 0.55, 0.54), 0.75); CLAYG = sheet_glass('clay_glass', (0.50, 0.56, 0.62), 0.14); GND = plain('ground', (0.40, 0.41, 0.41), 0.8)
    gz = LAY['groundZ']; gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-20000, -20000, gz), (20000, -20000, gz), (20000, 20000, gz), (-20000, 20000, gz)], [], [[0, 1, 2, 3]]); gm.materials.append(GND); ground = bpy.data.objects.new('ground', gm); SC.collection.objects.link(ground)
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.57, 0.60, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.55; SC.world = w
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(6); so = bpy.data.objects.new('sun', sun); SC.collection.objects.link(so); so.rotation_euler = (math.radians(48), 0, math.radians(-35))
    def room_light(p, e=LIGHT_W, r=25.0):
        L = bpy.data.lights.new('room', 'POINT'); L.energy = e * 1e4; L.shadow_soft_size = r; o = bpy.data.objects.new('room', L); o.location = bf(p); SC.collection.objects.link(o)
    for p in ((1010, -270, 255), (790, -270, 250), (520, -270, 255), (300, -270, 255), (0, -270, 250), (-300, -270, 240), (527, 330, 290), (300, 330, 300), (100, 330, 300), (250, 10, 195)): room_light(p)      # the P0 preview lights, unchanged
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 2.0; cam.data.clip_end = 30000; SC.collection.objects.link(cam); SC.camera = cam
    def look(eye, target, hfov):
        cam.data.type = 'PERSP'; cam.data.angle = math.radians(hfov); e, t = bf(eye), bf(target); f = (t - e).normalized(); u = Vector((0, 0, 1)); r = f.cross(u).normalized(); u2 = r.cross(f).normalized(); M = Matrix((r, u2, -f)).transposed().to_4x4(); M.translation = e; cam.matrix_world = M
    def pose(state):
        for o in OBJ.values(): o.matrix_world = Matrix.Identity(4)
        for mid, st in state.items():
            for p, v in MECH[mid]['partTransforms'].items(): OBJ[p].matrix_world = S4 @ Matrix(v[st]) @ S4
    out = os.path.join(WORK, 'views', 'raw'); os.makedirs(out, exist_ok=True); RR = []
    def shot(name, kind, eye, target, hfov, state=None, show=None, note=''):
        if ONLY and name not in ONLY: return
        pose(state or {})
        for part, o in OBJ.items(): o.hide_render = show is not None and part not in show; o.material_slots[0].material = (CLAYG if part == 'SM_TL26_Glass' else CLAY) if kind == 'grey' else (GLASS if part == 'SM_TL26_Glass' else SURF)
        look(eye, target, hfov); fn = 'LAB_%s_%s_%s.png' % (name, kind, TAG); SC.render.filepath = os.path.join(out, fn); bpy.ops.render.render(write_still=True)
        RR.append({'file': fn, 'model': 'P0 (staging-p0, 17b844aa)' if TAG == 'p0' else 'candidate-p1-lab-instruments', 'kind': 'grey model' if kind == 'grey' else 'material preview', 'eyeUECm': list(eye), 'targetUECm': list(target), 'hfov': hfov, 'size': [1280, 720],
                   'state': state or {}, 'shown': 'whole ship' if show is None else sorted(show), 'detailObjects': 'detail = new instrument faces + analysis_bench, tray_rail_lab, lab_stool, deck faces of the part; detail_analyser = the same without the microscope', 'note': note}); print('LAB_RENDER', fn, flush=True)
    HAND = {'pass_lid_prep': 't1', 'pass_lid_lab': 't1', 'pass_tray': 't1'}
    if 'pair' in SETS:
        shot('bench_wide', 'mat', (69, 459, 161), (360, 216, 108), 83, {}, note='the bench panorama of the brief: lids closed, tray on the prep side')
        shot('tray_lids', 'mat', (296, 215, 162), (392, 158, 98), 76, HAND, note='second camera (the P0 hand-off view): both lids open, tray at the end of its 66 cm travel on the analysis bench')
        shot('operator', 'mat', (286, 262, 162), (366, 262, 103), 76, HAND, note='standing eye 162 cm in front of the bench, looking down at the two instruments')
        shot('seated', 'mat', (300, 232, 124), (366, 240, 104), 70, HAND, note='seated eye 124 cm (55 cm stool) between the two instruments')
    if 'grey' in SETS:
        # the changed pieces with the bench they stand on: a separate object made from the same faces (new instrument faces + analysis_bench + tray rails + stool + deck)
        newf = np.array([str(PIECE[f]).startswith(('microscope', 'analyser')) or str(PIECE[f]) in ('analysis_bench', 'tray_rail_lab', 'lab_stool', 'deck') for f in range(len(n))]) & (PART == PARTX)
        OBJ['detail'] = build('detail', np.flatnonzero(newf), SURF); SUB = {'detail'}; SUBT = {'detail', 'SM_TL26_PassTray', 'SM_TL26_PassLid_Lab'}
        OBJ['detail_analyser'] = build('detail_analyser', np.flatnonzero(newf & ~np.array([str(p).startswith('microscope') for p in PIECE])), SURF); SUBA = {'detail_analyser'}
        shot('front', 'grey', (212, 266, 124), (366, 266, 110), 54, {}, SUB, 'front, from the operator side (-X): microscope left, analyser right')
        shot('side_microscope', 'grey', (364, 60, 120), (364, 217, 105), 34, {}, SUB, 'side from -Y: the microscope profile (base, pillar, carriage, head over the stage), analyser behind')
        shot('side_analyser', 'grey', (366, 95, 122), (366, 270, 110), 34, {}, SUBA, 'side from -Y with the microscope left out: the analyser profile (low front, sloped front with the mouth frame, hatch drawn open with its pull bar, end hold-down angle, tower behind)')
        shot('back', 'grey', (520, 266, 128), (366, 266, 108), 54, {}, SUB, 'back, from +X with the bulkhead left out: lugs and bolts of the microscope, the two back hold-down angles and the gland of the analyser')
        shot('assembly', 'grey', (236, 380, 178), (366, 258, 100), 54, HAND, SUBT, 'assembly oblique: instruments on the bench with the tray at the end of its travel and the lab-side lid open')
        shot('microscope_close', 'grey', (300, 180, 138), (362, 217, 104), 40, {}, SUB, 'close view of the microscope from the operator side')
        shot('analyser_close', 'grey', (288, 240, 150), (362, 280, 108), 46, {}, SUB, 'close view of the analyser loading mouth, sample seat and hatch')
    rp = os.path.join(out, 'render-report-%s-%s.json' % (TAG, '-'.join(SETS)))
    OLD = json.load(open(rp, encoding='utf-8'))['renders'] if os.path.exists(rp) else []; NEWF = {r['file'] for r in RR}; RR = [r for r in OLD if r['file'] not in NEWF] + RR
    json.dump({'renders': RR, 'roomLightW': LIGHT_W, 'samples': SAMPLES, 'note': 'Blender Cycles CPU previews (4 threads, AgX, exposure 0, sun + grey world + the plain room point lights of the P0 previews); not client lighting'}, open(rp, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('LAB_BL_DONE', flush=True)
