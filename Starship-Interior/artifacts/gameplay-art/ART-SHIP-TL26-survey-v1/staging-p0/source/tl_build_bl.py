# ART-SHIP-TL26 (Claude): Blender step. Builds one object per FBX part from data/pieces.npz (UE cm), every node at the ship origin with identity
# transform; build frame = (ue_x, -ue_y, ue_z) with the polygon order reversed (the pieces are authored in UE coordinates). UV0 'UVMap' = a small flat
# patch on the zone's swatch (T_TL26_Swatch_*), UV1 = box projection in metres. One slot per part: MI_TL26_Surface (glass part: M_Glass_TwoSided).
# Export as the C-03 parts (axis_forward -Y, axis_up Z, unit scale 1 -> file coordinates cm, UE = (file x, -file y, file z)).
# Modes after the work dir: export | render:<set>[:samples]   (render sets: grey, mat, views)
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK = ARGS[0]; MODES = ARGS[1:]
D = np.load(os.path.join(WORK, 'data', 'pieces.npz')); SW = json.load(open(os.path.join(WORK, 'data', 'swatches.json'), encoding='utf-8')); LAY = json.load(open(os.path.join(WORK, 'data', 'layout.json'), encoding='utf-8'))
MECH = {m['id']: m for m in json.load(open(os.path.join(WORK, 'data', 'mechanisms.json'), encoding='utf-8'))['mechanisms']}
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
TEX = os.path.join(WORK, 'textures')
def surface_material():
    m = bpy.data.materials.new('MI_TL26_Surface'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; T = []
    for f, cs in (('T_TL26_Swatch_BC.png', 'sRGB'), ('T_TL26_Swatch_ORM.png', 'Non-Color')):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, f)); t.image.colorspace_settings.name = cs; t.interpolation = 'Closest'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); T.append(t)
    nt.links.new(T[0].outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[1].outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic']); return m
def plain(name, rgb, rough=0.8, metal=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Alpha'].default_value = alpha; return m
def sheet_glass(name, tint, gloss=0.10):
    # preview glass for single-sheet panes: tinted straight-through transparency + a little gloss (no refraction, so nothing behind it is displaced)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); o = nt.nodes['Material Output']
    t = nt.nodes.new('ShaderNodeBsdfTransparent'); t.inputs['Color'].default_value = (*tint, 1); g = nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0.06; g.inputs['Color'].default_value = (0.9, 0.95, 1.0, 1)
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = gloss; nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs['Surface']); return m
SURF = surface_material(); GLASS = sheet_glass('M_Glass_TwoSided', (0.78, 0.86, 0.90))
n = D['n']; off = np.r_[0, np.cumsum(n)]; pts = D['pts']; PART = D['part']; ZONE = D['zone']; PIECE = D['piece']; parts = sorted(set(PART.tolist())); OBJ = {}; REP = {}
SMOOTH = ('shell', 'liner', 'nozzle', 'port_tube', 'port_collar', 'pad_', 'pedestal', 'cover', 'door', 'sampler', 'canister', 'hub', 'lab_stool', 'helm_seat_pedestal', 'mess_table_leg', 'outer_skin', 'leaf')
for part in parts:
    idx = np.flatnonzero(PART == part); V, F, uv0, uv1 = [], [], [], []
    for f in idx:
        P = pts[off[f]:off[f + 1]]; Pb = (P * [1, -1, 1])[::-1]; b = len(V); V += [tuple(p) for p in Pb]; F.append(list(range(b, b + len(Pb))))
        nrm = np.zeros(3)
        for i in range(len(Pb)): nrm += np.cross(Pb[i], Pb[(i + 1) % len(Pb)])
        nrm /= np.linalg.norm(nrm); t1 = Pb[1] - Pb[0]; t1 /= np.linalg.norm(t1); t2 = np.cross(nrm, t1); c = Pb.mean(0); L = np.c_[(Pb - c) @ t1, (Pb - c) @ t2]; ext = max(np.abs(L).max(), 1e-6)
        if part == 'SM_TL26_Glass': uv0.append(L / 100.0 + 0.5)
        else: s = min(0.02, SW['maxPatchHalfPx'] / ext) / SW['atlas'][0]; uv0.append(np.array(SW['zones'][str(ZONE[f])]['uv']) + L * s)
        ax = int(np.argmax(np.abs(nrm))); keep = [a for a in range(3) if a != ax]; uv1.append(Pb[:, keep] / 100.0)
    me = bpy.data.meshes.new(part); me.from_pydata(V, [], F); me.update(); me.materials.append(GLASS if part == 'SM_TL26_Glass' else SURF)
    for nm, uvs in (('UVMap', uv0), ('UV1', uv1)):
        lay = me.uv_layers.new(name=nm); k = 0
        for u in uvs:
            for q in u: lay.data[k].uv = (float(q[0]), float(q[1])); k += 1
    me.uv_layers['UVMap'].active = True; me.uv_layers['UVMap'].active_render = True
    sm = [any(str(PIECE[f]).startswith(s) or s in str(PIECE[f]) for s in SMOOTH) for f in idx]
    for poly, s in zip(me.polygons, sm): poly.use_smooth = bool(s)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and all(f.smooth for f in e.link_faces) and e.calc_face_angle(0) < math.radians(24)
    bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(part, me); SC.collection.objects.link(ob); OBJ[part] = ob
    REP[part] = {'triangles': int(sum(len(p.vertices) - 2 for p in me.polygons)), 'vertices': len(me.vertices), 'slot': me.materials[0].name, 'zones': sorted(set(ZONE[idx].tolist()))}
if 'export' in MODES:
    os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
    import io_scene_fbx.export_fbx_bin as fbx_export
    fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
    for part, ob in OBJ.items():
        for o2 in bpy.data.objects: o2.select_set(False)
        ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', part + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                                 use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='EDGE', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'TL26_survey.blend'), compress=True)
    json.dump({'blender': bpy.app.version_string, 'files': REP, 'totalTriangles': sum(r['triangles'] for r in REP.values())}, open(os.path.join(WORK, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
    print('TL_BUILD files', len(REP), 'tris', sum(r['triangles'] for r in REP.values()), flush=True)
# ------------------------------------------------------------------ renders
RSETS = [m.split(':') for m in MODES if m.startswith('render')]
if RSETS:
    SETS = RSETS[0][1].split(','); SAMPLES = int(RSETS[0][2]) if len(RSETS[0]) > 2 else 48; LIGHT_W = float(RSETS[0][3]) if len(RSETS[0]) > 3 else 300.0; ONLY = RSETS[0][4].split(',') if len(RSETS[0]) > 4 else None
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.seed = 3; SC.cycles.samples = SAMPLES; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 6
    try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
    except Exception: pass
    SC.render.resolution_x, SC.render.resolution_y = 1600, 900; SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0
    bf = lambda p: Vector((float(p[0]), -float(p[1]), float(p[2]))); S4 = Matrix.Diagonal((1, -1, 1, 1))
    CLAY = plain('clay', (0.55, 0.55, 0.54), 0.75); CLAYG = sheet_glass('clay_glass', (0.50, 0.56, 0.62), 0.14); PERSON = plain('person', (0.85, 0.36, 0.10), 0.7); GND = plain('ground', (0.40, 0.41, 0.41), 0.8); ZONEM = plain('zone', (0.9, 0.75, 0.1), 0.6)
    gz = LAY['groundZ']; gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-20000, -20000, gz), (20000, -20000, gz), (20000, 20000, gz), (-20000, 20000, gz)], [], [[0, 1, 2, 3]]); gm.materials.append(GND); ground = bpy.data.objects.new('ground', gm); SC.collection.objects.link(ground)
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.57, 0.60, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.55; SC.world = w
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(6); so = bpy.data.objects.new('sun', sun); SC.collection.objects.link(so); so.rotation_euler = (math.radians(48), 0, math.radians(-35))
    def room_light(p, e=LIGHT_W, r=25.0):
        # the scene is in centimetres (unit scale 0.01) and Cycles ignores the unit scale: a lamp of e watts at metre scale needs e * 1e4 here
        L = bpy.data.lights.new('room', 'POINT'); L.energy = e * 1e4; L.shadow_soft_size = r; o = bpy.data.objects.new('room', L); o.location = bf(p); SC.collection.objects.link(o)
    for p in ((1010, -270, 255), (790, -270, 250), (520, -270, 255), (300, -270, 255), (0, -270, 250), (-300, -270, 240), (527, 330, 290), (300, 330, 300), (100, 330, 300), (250, 10, 195)): room_light(p)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 2.0; cam.data.clip_end = 30000; SC.collection.objects.link(cam); SC.camera = cam
    def look(eye, target, hfov):
        cam.data.type = 'PERSP'; cam.data.angle = math.radians(hfov); e, t = bf(eye), bf(target); f = (t - e).normalized(); u = Vector((0, 0, 1)); r = f.cross(u).normalized(); u2 = r.cross(f).normalized(); M = Matrix((r, u2, -f)).transposed().to_4x4(); M.translation = e; cam.matrix_world = M
    def capsule(p, r=32.0, h=178.0, mat=PERSON):
        me = bpy.data.meshes.new('capsule'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r)
        for v in bm.verts: v.co.z = v.co.z + (h / 2 - r if v.co.z > 0 else -(h / 2 - r))
        bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new('capsule', me); o.location = bf((p[0], p[1], p[2] + h / 2)); SC.collection.objects.link(o); return o
    def pose(state):
        """state: mechanism id -> 't1' | 'tMid' | pose name (probe)"""
        for o in OBJ.values(): o.matrix_world = Matrix.Identity(4)
        for mid, st in state.items():
            m = MECH[mid]; src = m['poses'][st]['partTransforms'] if mid == 'probe' else (m['tMid'] if st == 'tMid' else {p: v[st] for p, v in m['partTransforms'].items()})
            for p, M in src.items(): OBJ[p].matrix_world = S4 @ Matrix(M) @ S4
    def materials(kind):
        for part, o in OBJ.items(): o.material_slots[0].material = (CLAYG if part == 'SM_TL26_Glass' else CLAY) if kind == 'grey' else (GLASS if part == 'SM_TL26_Glass' else SURF)
    out = os.path.join(WORK, 'views'); os.makedirs(out, exist_ok=True); RR = []
    def zone_ring():
        # illustration helper only (not part of the package): the near-field sampling zone outlined on the ground
        z = LAY['sight']['zone']; c = z['centre']; hx, hy = z['halfX'], z['halfY']; w = 6.0; V = []; F = []
        for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))): V += [(c[0] + sx * hx, -(c[1] + sy * hy), gz + 0.6), (c[0] + sx * (hx - w), -(c[1] + sy * (hy - w)), gz + 0.6)]
        for k in range(4): a, b = 2 * k, 2 * ((k + 1) % 4); F.append([a, b, b + 1, a + 1])
        me = bpy.data.meshes.new('zone'); me.from_pydata(V, [], F); me.materials.append(ZONEM); o = bpy.data.objects.new('zone', me); SC.collection.objects.link(o); return o
    def shot(name, kind, eye, target, hfov, state=None, hide=(), people=(), res=(1600, 900), note='', zone=False):
        if ONLY and name not in ONLY: return
        materials(kind); pose(state or {}); caps = [capsule(p) for p in people] + ([zone_ring()] if zone else [])
        for part, o in OBJ.items(): o.hide_render = part in hide
        SC.render.resolution_x, SC.render.resolution_y = res; look(eye, target, hfov); SC.render.filepath = os.path.join(out, 'TL26_%s_%s.png' % (name, kind)); bpy.ops.render.render(write_still=True)
        for c in caps: bpy.data.objects.remove(c, do_unlink=True)
        RR.append({'file': os.path.basename(SC.render.filepath), 'kind': 'grey model' if kind == 'grey' else 'material preview', 'eyeUECm': list(eye), 'targetUECm': list(target), 'hfov': hfov, 'state': state or {}, 'people': [list(p) for p in people], 'note': note}); print('TL_RENDER', name, kind, flush=True)
    G = LAY['sight']['zone']['centre']; EYE = LAY['sight']['eye']; PORT = LAY['port']['centre']; OPEN_ALL = {k: 't1' for k in MECH if k.startswith('door_')}
    landed = {'boarding_ramp': 't1'}
    if 'grey' in SETS or 'mat' in SETS:
        for kind in [k for k in ('grey', 'mat') if k in SETS]:
            shot('exterior_front_starboard', kind, (2600, 2700, 1300), (261, -242, -25), 40, landed, people=[(1400, 300, gz)], note='whole ship, front oblique from starboard: the open fork, platform, probe stowed; one standing figure (178 cm) on the ground beside the sampling zone')
            shot('exterior_rear_port', kind, (-2800, -2600, 1250), (17, -34, -31), 40, landed, people=[(790, -700, gz)], note='whole ship, rear oblique from port: drive section, boarding ramp down; one standing figure by the ramp foot')
    if 'views' in SETS:
        seat = {'helm_seat': 't1', 'probe': 'sample', 'port_cover': 't1'}
        for kind in ('mat', 'grey'):
            shot('pilot_eye_sampling', kind, EYE, (G[0], G[1], G[2] + 40), 76, seat, zone=True, note='(yellow outline on the ground = the sampling zone, drawn for this picture only) pilot seated in the observation seat (eye 120 cm above the deck), seat swivelled to starboard: looking down through the floor-deep window at the near-field sampling zone; the probe is at the sample pose')
        shot('pilot_eye_forward', 'mat', EYE, (EYE[0] + 400, EYE[1], EYE[2] - 20), 76, {}, note='same eye, seat forward: the helm console and the canopy')
        hand = {'pass_lid_prep': 't1', 'pass_lid_lab': 't1', 'pass_tray': 'tMid' if False else 't1', 'port_inner_door': 't1'}
        shot('handoff_prep_side', 'mat', (545, 300, 162), (425, 150, 100), 76, {'pass_lid_prep': 't1', 'pass_lid_lab': 't1', 'port_inner_door': 't1'}, note='prep room, standing eye 162 cm: the inboard bench runs to the pass hatch in the pressure bulkhead (both lids open, tray on the prep side); the window on the right looks across the fork to the crew hull')
        shot('handoff_lab_side', 'mat', (296, 215, 162), (392, 158, 98), 76, hand, note='analysis lab, standing eye at the analysis bench: the tray has come through the hatch onto the bench rails; the analyst never enters the prep room')
        shot('receiving_port_inside', 'mat', (560, 330, 162), (650, 280, 125), 70, {'port_inner_door': 't1', 'port_cover': 't1', 'probe': 'deliver'}, note='prep room: the receiving port inner door open, the probe head delivering at the outer mouth; receiving bench under it')
        shot('probe_service', 'mat', (1220, 520, 240), (870, 150, 80), 54, {'service_door': 't1'}, people=[(838, 224, -6)], note='service position seen from ahead of the fork (outside view): the stowed probe lies just outside the forward rail, 141 cm above the grating; a technician (64 x 178 cm capsule) stands at the end of the platform extension beside the beam; the service door behind is open')
        shot('probe_service_eye', 'mat', (730, -40, 156), (900, 180, 115), 76, {'service_door': 't1'}, note='service platform, standing eye 162 cm above the grating, just outside the service door: the stowed probe along the forward rail, shoulder and pedestal at its far end')
        shot('probe_service', 'grey', (1220, 520, 240), (870, 150, 80), 54, {'service_door': 't1'}, people=[(838, 224, -6)], note='service position seen from ahead of the fork, grey model')
        shot('fork_from_above', 'grey', (2100, 1000, 1700), (760, 160, -100), 52, {'probe': 'sample', 'helm_seat': 't1', 'boarding_ramp': 't1'}, people=[(800, 60, -6), (790, -640, gz)], zone=True, note='(yellow outline = sampling zone, picture only) looking down into the open front of the fork: platform, probe at the sampling zone, the two hulls and the neck behind')
        shot('duty_room_watch', 'mat', (300, -300, 162), (560, -150, 100), 80, OPEN_ALL, people=[], note='duty room from the junction lobby: watch console at the starboard window (sample hull bow and platform outside), mess to port, helm doors open ahead')
        shot('neck_from_lobby', 'mat', (250, -290, 162), (250, 200, 100), 70, {'door_neck_crew_a': 't1', 'door_neck_crew_b': 't1'}, note='junction lobby looking through the neck: crew-side leaves open, sample-side leaves closed - the corridor behind the camera stays free')
    rp = os.path.join(out, 'render-report.json'); OLD = json.load(open(rp, encoding='utf-8'))['renders'] if os.path.exists(rp) else []; NEWF = {r['file'] for r in RR}
    json.dump({'renders': [r for r in OLD if r['file'] not in NEWF] + RR, 'roomLightW': LIGHT_W, 'note': 'Blender Cycles CPU previews (4 threads, AgX, exposure 0, sun + grey world + plain room point lights); not client lighting'}, open(rp, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('TL_BL_DONE', flush=True)
