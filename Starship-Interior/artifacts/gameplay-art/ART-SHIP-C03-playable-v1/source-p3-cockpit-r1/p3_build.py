# ART-SHIP-C03 cockpit instrument surfaces candidate-p3-cockpit (Claude, MAIN457): Blender step.
#   1  exports ONLY SM_C03_Interior (the r1 interior with the three instrument_*_plane groups replaced and three posts added);
#   2  occlusion from the fixed pilot eye by ray casting against the real triangles of the ship: every screen face, and the window outline
#      before and after (how much glass the forward view shows, and what the new pieces newly cover);
#   3  two CPU views from the pilot camera itself (forward; turned to instrument1). The lit screen faces are view props, not exported.
# Conventions as before: UE cm, node at the ship origin, build frame (ue_x, -ue_y, ue_z), export axis_forward -Y / axis_up Z / unit scale 1.
# Blender 5.2, background, CPU. Usage: run_bl.ps1 -Script p3_build.py -ScriptArgs "<work dir>|<ART-SHIP-C03-playable-v1 dir>|render"
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP = ARGS[0], ARGS[1]; RENDER = 'render' in ARGS[2:]; jl = lambda p: json.load(open(p, encoding='utf-8'))
D = jl(os.path.join(WORK, 'p3.json')); L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json')); M1 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms', 'data', 'm1.json')); M2 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms-r1', 'data', 'm2.json'))
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
def slot_of(file, name):                                                      # the rule of c3_build.py, unchanged: instrument_* stays on mat_0003, the console on mat_0028
    if file == 'SM_C03_Glass': return 'M_Glass_TwoSided'
    if name.startswith('gear_'): return 'mat_0000' if ('_pad' in name and 'lug' not in name) or '_door' in name else 'mat_0003'
    if name.endswith('_insulation') or name.startswith('cold_'): return 'mat_0004'
    if name.endswith('_dark') or name.startswith(('radiator', 'nozzle_lip', 'canopy', 'main_deck', 'flight_deck', 'stair_', 'robot_home')): return 'mat_0000'
    if name.startswith(('louvre', 'nozzle_', 'aux_exhaust', 'lift_', 'airstair_lower', 'instrument_')) and name != 'instrument_console' or name.endswith('_service_panel') or '_frame_' in name: return 'mat_0003'
    return 'mat_0028'
assert slot_of('SM_C03_Interior', 'instrument_console') == 'mat_0028' and slot_of('SM_C03_Interior', 'instrument_0_plane') == 'mat_0003'
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4; MATS = {}
for n, (rgb, rough, metal) in SLOTS.items():
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if n == 'M_Glass_TwoSided': b.inputs['Alpha'].default_value = 0.18
    MATS[n] = m
def make(fname, pieces):
    V, F, MI, SM, used, weld = [], [], [], [], [], set()
    for p in pieces:
        b = len(V); V += [(x, -y, z) for x, y, z in p['V']]; s = slot_of(fname, p['name']); rev = p.get('woundOutwardIn') == 'UE'
        if s not in used: used.append(s)
        loft = bool(p.get('loft')) or p['name'].startswith(('hull_shell', 'inner_liner'))
        for i, f in enumerate(p['F']): F.append([b + k for k in (f[::-1] if rev else f)]); MI.append(used.index(s)); SM.append(i in p.get('smooth', []) or loft)
        if loft: weld.update(range(b, len(V)))
    me = bpy.data.meshes.new(fname); me.from_pydata(V, [], F); me.update()
    for poly, mi, s in zip(me.polygons, MI, SM): poly.material_index = mi; poly.use_smooth = s
    for s in used: me.materials.append(MATS[s])
    bm = bmesh.new(); bm.from_mesh(me)
    if weld: bm.verts.ensure_lookup_table(); bmesh.ops.remove_doubles(bm, verts=[bm.verts[i] for i in sorted(weld)], dist=0.01)
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and all(f.smooth for f in e.link_faces) and e.calc_face_angle(0) < math.radians(15)
    bm.to_mesh(me); bm.free(); me.update()
    for nm in ('UVMap', 'UV1'):
        uv = me.uv_layers.new(name=nm)
        for poly in me.polygons:
            n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for li in poly.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; pr = [(co[1], co[2]), (co[0], co[2]), (co[0], co[1])][ax]; uv.data[li].uv = (pr[0] / 100.0, pr[1] / 100.0)
    ob = bpy.data.objects.new(fname, me); SC.collection.objects.link(ob); return ob, {'pieces': len(pieces), 'triangles': sum(len(p.vertices) - 2 for p in me.polygons), 'vertices': len(me.vertices), 'slots': used}
ob, rep = make('SM_C03_Interior', D['interiorPieces'])
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', 'SM_C03_Interior.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                         use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
CTXP = {}
for p in L0['pieces']:
    if p['file'] not in ('SM_C03_Hull', 'SM_C03_Interior') and not p['file'].startswith('SM_C03_Gear_'): CTXP.setdefault(p['file'], []).append(p)
CTXP['SM_C03_Hull'] = M1['hull']['pieces']; CTX = bpy.data.collections.new('frozen_context_not_exported'); SC.collection.children.link(CTX)
for fname, pieces in sorted(CTXP.items()): o, _ = make(fname, pieces); SC.collection.objects.unlink(o); CTX.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_cockpit_p3r1.blend'), compress=True)
# ------------------------------------------------------------------ occlusion from the fixed eye (ship UE cm, real triangles; glass is recorded, not treated as a blocker)
def bvh(piece_lists):
    V, F, OWN = [], [], []
    for fn, pcs in piece_lists:
        for p in pcs:
            b = len(V); V += [tuple(v) for v in p['V']]
            for fc in p['F']:
                for i in range(1, len(fc) - 1): F.append((b + fc[0], b + fc[i], b + fc[i + 1])); OWN.append((fn, p['name'], 1.0 if p.get('woundOutwardIn') == 'UE' else -1.0))   # frozen pieces keep concept winding: in UE coordinates their geometric normal points inward
    return BVHTree.FromPolygons(V, F, epsilon=0.0), OWN
OPAQUE_REST = [(fn, pcs) for fn, pcs in CTXP.items() if fn != 'SM_C03_Glass']; GLASS = [('SM_C03_Glass', CTXP['SM_C03_Glass'])]
NEW_T, NEW_O = bvh(OPAQUE_REST + [('SM_C03_Interior', D['interiorPieces'])]); OLD_T, OLD_O = bvh(OPAQUE_REST + [('SM_C03_Interior', M2['interiorPieces'])]); GL_T, _ = bvh(GLASS)
EYE = Vector(D['camera']['positionCm']); TH = math.tan(math.radians(D['camera']['horizontalFov'] / 2)); TV = TH * 9 / 16; OCC = {}
for sid, s in D['screens'].items():
    C = Vector(s['centerCm']); n = Vector(s['normal']); u = Vector(s['up']); r = Vector(s['right']); w, h = s['validSizeCm']; blocked = {}; tot = 0; own = s['authorMarker'] + '_plane'
    for iy in range(21):
        for ix in range(41):
            P = C + r * w * (ix / 40 - .5) * 0.998 + u * h * (iy / 20 - .5) * 0.998 + n * s['frontOffsetCm']; d = P - EYE; L = d.length; hit = NEW_T.ray_cast(EYE, d / L, L - 0.02); tot += 1
            if hit[0] is not None: k = '%s / %s' % NEW_O[hit[2]][:2]; blocked[k] = blocked.get(k, 0) + 1
    OCC[sid] = {'raysFromEye': tot, 'blocked': sum(blocked.values()), 'blockedBy': blocked, 'facesTheEye': bool(n.dot(EYE - C) > 0)}
def first_hit(T_, O_, d, cull):                                              # first opaque hit; with cull, faces seen from behind are skipped (one-sided materials), as an engine would draw them
    o = EYE.copy(); gone = 0.0
    for _ in range(12):
        h = T_.ray_cast(o, d, 5000.0)
        if h[0] is None: return None
        if not cull or O_[h[2]][2] * h[1].dot(d) < 0: return (h[2], gone + h[3])
        gone += h[3] + 0.01; o = h[0] + d * 0.01
    return None
NX, NY = 240, 135; tot = NX * NY; WIN = {'raysForwardView': tot, 'grid': [NX, NY], 'glassAnywhereInTheViewPyramid': 0}
grp = lambda own: (own[1].split('_plane')[0] if own[1].startswith('instrument_') and own[1] != 'instrument_console' else own[1] if own[1] in ('inner_liner', 'instrument_console') else own[0] + (' / canopy frame' if own[1].startswith('canopy_') else ''))
for mode, cull in (('allFacesOpaque', False), ('backFacesCulled', True)):
    cnt = {'old': 0, 'new': 0}; newly = 0; inst = {'old': 0, 'new': 0}; first = {'old': {}, 'new': {}}; blockers_of_glass = {}
    for j in range(NY):
        for i in range(NX):
            d = Vector((1.0, ((i + .5) / NX * 2 - 1) * TH, -((j + .5) / NY * 2 - 1) * TV)).normalized(); g = GL_T.ray_cast(EYE, d, 5000.0); res = {}
            if mode == 'allFacesOpaque' and g[0] is not None: WIN['glassAnywhereInTheViewPyramid'] += 1
            for key, T_, O_ in (('old', OLD_T, OLD_O), ('new', NEW_T, NEW_O)):
                h = first_hit(T_, O_, d, cull); res[key] = g[0] is not None and (h is None or h[1] > g[3]); cnt[key] += res[key]
                if h is not None:
                    k = grp(O_[h[0]]); first[key][k] = first[key].get(k, 0) + 1; inst[key] += k.startswith('instrument_') and k != 'instrument_console'
                    if key == 'old' and g[0] is not None and not res[key]: blockers_of_glass[k] = blockers_of_glass.get(k, 0) + 1
            newly += res['old'] and not res['new']
    WIN[mode] = {'windowFractionOfViewBefore': round(cnt['old'] / tot, 4), 'windowFractionOfViewAfter': round(cnt['new'] / tot, 4), 'windowRaysNewlyCovered': newly, 'instrumentPiecesFractionOfViewBefore': round(inst['old'] / tot, 4), 'instrumentPiecesFractionOfViewAfter': round(inst['new'] / tot, 4),
                 'whatStoodBeforeTheGlassBefore': {k: round(v / tot, 4) for k, v in sorted(blockers_of_glass.items(), key=lambda kv: -kv[1])}, 'firstHitBefore': {k: round(v / tot, 4) for k, v in sorted(first['old'].items(), key=lambda kv: -kv[1])}, 'firstHitAfter': {k: round(v / tot, 4) for k, v in sorted(first['new'].items(), key=lambda kv: -kv[1])}}
WIN['glassAnywhereInTheViewPyramid'] = round(WIN['glassAnywhereInTheViewPyramid'] / tot, 4)
json.dump({'blender': bpy.app.version_string, 'exported': {'SM_C03_Interior': rep}, 'occlusion': OCC, 'window': WIN}, open(os.path.join(WORK, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('P3_BUILD tris', rep['triangles'], '| occlusion', {k: (v['blocked'], v['blockedBy']) for k, v in OCC.items()}, '| window', WIN)
# ------------------------------------------------------------------ two CPU views from the pilot camera
if RENDER:
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_adaptive_sampling = True; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 1600, 900; SC.render.image_settings.file_format = 'PNG'
    try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
    except Exception: pass
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.45, 0.52, 0.60, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.4; SC.world = w
    scr = bpy.data.materials.new('view_prop_screen_face'); scr.use_nodes = True; b = scr.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.004, 0.02, 0.03, 1); b.inputs['Emission Color'].default_value = (0.08, 0.55, 0.60, 1); b.inputs['Emission Strength'].default_value = 1.6
    for n_, m_ in MATS.items():                                                  # the views draw every slot one-sided (faces seen from behind are not drawn), the reading under which the window is visible at all
        nt = m_.node_tree; out = nt.nodes['Material Output']; pb = nt.nodes['Principled BSDF']; geo = nt.nodes.new('ShaderNodeNewGeometry'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(geo.outputs['Backfacing'], mx.inputs[0]); nt.links.new(pb.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    SC.cycles.transparent_max_bounces = 24
    bf = lambda p: (p[0], -p[1], p[2])
    for sid, s in D['screens'].items():                                          # the active rectangle as a lit face 0.1 cm in front of the slab, with a darker inner field so its outline reads
        C = Vector(s['centerCm']); n = Vector(s['normal']); u = Vector(s['up']); r = Vector(s['right']); w_, h_ = s['validSizeCm']; P = [C + n * 0.1 + r * w_ / 2 * a + u * h_ / 2 * b_ for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        me = bpy.data.meshes.new('prop_' + sid); me.from_pydata([bf(p) for p in P], [], [[0, 3, 2, 1]]); me.materials.append(scr); SC.collection.objects.link(bpy.data.objects.new('prop_' + sid, me))
    cam = bpy.data.objects.new('pilot_camera', bpy.data.cameras.new('pilot_camera')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(D['camera']['horizontalFov']); cam.data.clip_start = 2; cam.data.clip_end = 30000; SC.collection.objects.link(cam); SC.camera = cam; cam.location = bf(D['camera']['positionCm'])
    lt = bpy.data.lights.new('fill', 'POINT'); lt.energy = 6.0e5; lt.shadow_soft_size = 40; lo = bpy.data.objects.new('fill', lt); lo.location = bf((800, 0, 300)); SC.collection.objects.link(lo); os.makedirs(os.path.join(WORK, 'views'), exist_ok=True)
    def aim(yaw, pitch_down): y, p = math.radians(yaw), math.radians(pitch_down); f = Vector(bf((math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), -math.sin(p)))); cam.rotation_euler = f.to_track_quat('-Z', 'Y').to_euler()
    aim(0, 0); SC.render.filepath = os.path.join(WORK, 'views', 'view-1-pilot-forward.png'); bpy.ops.render.render(write_still=True); print('P3_RENDER 1')
    yw = D['screens']['instrument1']['frustum']['fullWithYawPitchDown'][0]; aim(yw - 8, 6); SC.render.filepath = os.path.join(WORK, 'views', 'view-2-pilot-turned-to-instrument1.png'); bpy.ops.render.render(write_still=True); print('P3_RENDER 2', yw - 8)
