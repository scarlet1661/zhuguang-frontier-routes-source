# ART-WORLD-04 candidate-material-p1 (Claude, MAIN429): Blender side.
#   1 the four rock pieces: the frozen FBX is imported, UV0 is divided by 8 (4 m -> 32 m per UV unit), nothing else is touched, and the piece is exported with the
#     frozen exporter settings (tangents follow the new UV0). Every other piece keeps its frozen FBX (the terminal: the window candidate).
#   2 three "after" frames, one per site, with the camera, sun, world, colour transform and sample count of the frozen staging-p0 "arrival" frames; the pieces
#     carry the six preview materials (BaseColor x tint, ORM roughness / metallic, DirectX normal), the reused WORLD-02 units stay in the flat grey they had.
# Usage: blender -b --factory-startup --python w07_blend.py -- <游戏 root> <source dir> <work dir>
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, WORK = argv[:3]; sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w07_plan as PL, w05_fbx
SUGGEST = len(argv) > 3 and argv[3] == 'suggest'; T0 = time.time(); gp = lambda rel: os.path.join(G, rel.replace('/', os.sep)); ASM = json.load(open(gp(PL.W04 + '/data/assembly.json'), encoding='utf-8')); EXP0 = json.load(open(gp(PL.W04 + '/data/export.json'), encoding='utf-8'))
for d in ('fbx', 'frames', 'data'): os.makedirs(os.path.join(WORK, d), exist_ok=True)
PS = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, 1)))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KW = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
          object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False, path_mode='STRIP', embed_textures=False, use_custom_props=False, bake_anim=False, colors_type='NONE')
def fbx_of(piece): return gp(PL.WIN + '/fbx/' + piece + '.fbx') if piece == 'SM_W04_Hub_Terminal' else gp(PL.W04 + '/fbx/' + piece + '.fbx')
def imp(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1; me = new[0].data
    for o in [o for o in bpy.data.objects if o not in before]: bpy.data.objects.remove(o)
    for i, m in enumerate(list(me.materials)):                                        # the importer renames a material that already exists (.001): put the one canonical slot material back
        base = m.name.split('.')[0]; c = bpy.data.materials.get(base)
        if c is None: m.name = base
        elif c is not m: me.materials[i] = c
    return me
ME = {}; exported = {}
for s in ASM['sites'].values():
    for p in s['pieces']:
        if p['piece'] in ME: continue
        me = imp(fbx_of(p['piece'])); ME[p['piece']] = me; assert [m.name.split('.')[0] for m in me.materials] == p['slots'], (p['piece'], [m.name for m in me.materials])
        k = PL.UV_RESCALE.get(p['piece'])
        if k:
            uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); me.uv_layers[0].data.foreach_set('uv', uv / k); me.update()
            ob = bpy.data.objects.new(p['piece'], me); SC.collection.objects.link(ob); bpy.context.view_layer.update()
            for o in SC.objects: o.select_set(o is ob)
            bpy.context.view_layer.objects.active = ob; bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', p['piece'] + '.fbx'), **KW); SC.collection.objects.unlink(ob); bpy.data.objects.remove(ob); exported[p['piece']] = {'uv0DividedBy': k, 'triangles': len(me.polygons)}
print('W07_BLEND fbx', sorted(exported), flush=True)
IMG = {}
def img(rel, cs):
    if rel not in IMG: IMG[rel] = bpy.data.images.load(os.path.join(WORK, rel.replace('/', os.sep))); IMG[rel].colorspace_settings.name = cs
    return IMG[rel]
def lin(c): return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
def inst_mat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    p = PL.INSTANCES[name]; t = PL.IND if p['set'] == 'industrial' else PL.ROCK; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap')
    def tex(rel, cs): n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(rel, cs); nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
    bc = tex(t['bc'], 'sRGB'); mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0; nt.links.new(bc.outputs['Color'], mul.inputs['A']); mul.inputs['B'].default_value = (*lin(p['tintSrgb']), 1)
    nt.links.new(mul.outputs['Result'], b.inputs['Base Color']); orm = tex(t['orm'], 'Non-Color'); sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(orm.outputs['Color'], sep.inputs['Color'])
    rm = nt.nodes.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.use_clamp = True; rm.inputs[1].default_value = p['roughnessScale']; nt.links.new(sep.outputs['Green'], rm.inputs[0]); nt.links.new(rm.outputs['Value'], b.inputs['Roughness']); b.inputs['Metallic'].default_value = p['metallic']
    nm = tex(t['n'], 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(nm.outputs['Color'], sp.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sp.outputs['Green'], inv.inputs[1])
    cm = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sp.outputs['Red'], cm.inputs['Red']); nt.links.new(inv.outputs['Value'], cm.inputs['Green']); nt.links.new(sp.outputs['Blue'], cm.inputs['Blue'])
    nn = nt.nodes.new('ShaderNodeNormalMap'); nn.inputs['Strength'].default_value = p['normalStrength']; nt.links.new(cm.outputs['Color'], nn.inputs['Color']); nt.links.new(nn.outputs['Normal'], b.inputs['Normal']); return m
def flat(name, col):
    m = bpy.data.materials.get(name)
    if not m: m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.72
    return m
def place(ob, e):
    R = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; M = R.to_4x4() @ Matrix.Diagonal((e.get('scale', 1.0),) * 3).to_4x4(); M.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = M
def boxmesh(name, lo, hi, mat):
    lo, hi = PS @ Vector(lo), PS @ Vector(hi); lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi)); V = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    F = [t for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)) for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat); return me
V0 = next(f for f in EXP0['frames'] if f['view'] == 'arrival'); SUN = Vector(EXP0['render']['sunFromUe']); frames = []; RM = {}
for sid, s in ASM['sites'].items():
    sc = bpy.data.scenes.new(sid); sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
    for e in s['instances']:
        me = ME[e['piece']].copy(); grey = s['greyPreviewColours']
        for i, sl in enumerate(next(p['slots'] for p in s['pieces'] if p['piece'] == e['piece'])): me.materials[i] = flat('KEEP_' + sl, grey.get(sl, (0.42, 0.44, 0.46))) if e['piece'] in PL.EXCLUDED else inst_mat(PL.bind(e['piece'], sl, sid))
        ob = bpy.data.objects.new(e['id'].replace('/', '_'), me); sc.collection.objects.link(ob); place(ob, e)
    for e in s['reuse']:
        if e['unit'] not in RM: RM[e['unit']] = imp(gp(e['fbx']))
        me = RM[e['unit']].copy(); g0 = s['greyPreviewColours'][s['greySlots'][0]]
        for i, m in enumerate(list(me.materials)):                                    # compatibility suggestion (PL.REUSE_SUGGESTION): two slots of the reused units follow the site, the others keep what they have (flat grey here, as before)
            k = PL.REUSE_SUGGESTION.get(m.name.split('.')[0]); me.materials[i] = inst_mat(PL.SITE_PAINT[sid] if k == 'sitePaint' else k) if (k and SUGGEST) else flat('KEEP_' + s['greySlots'][0] + '_' + sid, g0)
        ob = bpy.data.objects.new(e['id'].replace('/', '_'), me); sc.collection.objects.link(ob); place(ob, e)
    sc.collection.objects.link(bpy.data.objects.new('REF_Pad_' + sid, boxmesh('REF_Pad_' + sid, (-7000, -6000, -215), (7000, 6000, -165), flat('REF_Pad', (0.20, 0.21, 0.22))))); sc.collection.objects.link(bpy.data.objects.new('REF_Ship_' + sid, boxmesh('REF_Ship_' + sid, (-900, -362, -165), (905, 362, 284), flat('REF_Ship', (0.75, 0.74, 0.70)))))
    d = bpy.data.lights.new('SUN_' + sid, 'SUN'); d.energy = 3.4; d.angle = math.radians(2.0); so = bpy.data.objects.new('SUN_' + sid, d); sc.collection.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = (PS @ SUN).normalized().to_track_quat('Z', 'Y')
    w = bpy.data.worlds.new('W_' + sid); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.035, 0.04, 0.05, 1); sc.world = w
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = EXP0['render']['samples']; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 720, 100; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.view_settings.view_transform = 'AgX'
    cd = bpy.data.cameras.new(sid); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(V0['fovH']); cd.clip_start = 50; cd.clip_end = 2.0e6; co = bpy.data.objects.new('CAM_' + sid, cd); sc.collection.objects.link(co)
    co.location = PS @ Vector(V0['eyeUeCm']); co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (PS @ (Vector(V0['targetUeCm']) - Vector(V0['eyeUeCm']))).normalized().to_track_quat('-Z', 'Y'); sc.camera = co
    fn = 'W04P1_%s_arrival_after.png' % sid; sc.render.filepath = os.path.join(WORK, 'frames', fn); bpy.ops.render.render(write_still=True, scene=sc.name)
    frames.append({'site': sid, 'after': 'frames/' + fn, 'before': PL.W04 + '/frames/W04P0_%s_arrival.png' % sid, 'eyeUeCm': V0['eyeUeCm'], 'targetUeCm': V0['targetUeCm'], 'fovH': V0['fovH']}); print('W07_BLEND frame', fn, flush=True)
json.dump({'reexported': exported, 'frames': frames, 'reusedUnitsShownWithTheCompatibilitySuggestion': SUGGEST, 'render': dict(EXP0['render'], note='same camera, sun, world, colour transform and samples as the frozen staging-p0 arrival frames; the before frames are those frozen files (flat grey, terminal without the window opening); reused WORLD-02 units stay flat grey in both'),
           'blender': bpy.app.version_string, 'seconds': round(time.time() - T0, 1)}, open(os.path.join(WORK, 'data', 'export.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('W07_BLEND_OK', flush=True)
