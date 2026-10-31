# ART-WORLD-02 P1 (Claude): Blender side. Builds every unit x LOD from the build data (no geometry is created here), exports one FBX
# per unit and LOD, then saves the editable source .blend with every object at its pivot (relative texture paths).
#   units       native centimetres (scene scale_length 0.01), vertices = 100 * (site - pivot), object at the origin while exporting
#   FBX         Blender's exporter, -Y forward / Z up (the accepted 005 / 006 / FLIGHT-01 axis convention), FBX_SCALE_UNITS with the unit
#               factor fixed to 1.0 -> UnitScaleFactor 1 (cm), NoCollision (no UCX), triangles, tangent space, smoothing by face
#   normals     smooth polygons + sharp edges above 35 degrees (set_sharp_from_angle): lathes shade round, boxes stay crisp
#   slots       every LOD of a unit carries the same ordered material list (build.json slots)
#   .blend      collections per station x LOD (LOD1 / LOD2 hidden), collision proposals and the MAIN262 reserves / mounts as hidden
#               reference; materials with preview values (HullPanel with the shared W02 maps)
# Usage: blender -b --python w02m_export.py -- <source-p1 dir> <work dir> <fbx out dir> <blend out path> <游戏 root>
import bpy, sys, os, json, math
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]; SRC, WORK, FBXD, BLEND = argv[:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w02m_materials as MT
os.makedirs(FBXD, exist_ok=True); os.makedirs(os.path.dirname(BLEND), exist_ok=True)
ROOT = argv[4]
bpy.context.preferences.filepaths.save_version = 0
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
SCN = {'meadow': bpy.data.scenes[0], 'relay': bpy.data.scenes.new('relay')}; SCN['meadow'].name = 'meadow'
for sc_ in SCN.values():
    sc_.unit_settings.system = 'METRIC'; sc_.unit_settings.scale_length = 0.01; sc_.unit_settings.length_unit = 'CENTIMETERS'
BJ =json.load(open(os.path.join(WORK, 'data', 'build.json'), encoding='utf-8'))
TEX = os.path.join(WORK, 'textures')
K257 = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json'), encoding='utf-8'))
SUN = {r['locationId']: r['toSunLocalUE'] for r in K257['sun']['ports']}
CURRENT_WORLD = 'Starship-Interior/artifacts/stellar-concepts-main165/work/current-world.blend'
CURRENT_ORIGINS = {'relay': (0.0, 6000.0, 0.0), 'meadow': (-4800.0, 3000.0, 0.0)}


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    p = MT.MATERIALS[name]; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*p['base'], 1); b.inputs['Roughness'].default_value = p['rough']; b.inputs['Metallic'].default_value = p['metal']
    if p.get('emit'):
        b.inputs['Emission Color'].default_value = (*p['emit'], 1); b.inputs['Emission Strength'].default_value = p['preview']
    if p.get('textures'):                                             # shared detail maps (preview binding; relative paths after save)
        uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV0'
        def img(fn, cs):
            n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.join(TEX, fn)); n.image.colorspace_settings.name = cs
            nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
        bc = img('T_W02_HullPanel_BaseColor.png', 'sRGB'); nt.links.new(bc.outputs['Color'], b.inputs['Base Color'])
        orm = img('T_W02_HullPanel_ORM.png', 'Non-Color'); sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(orm.outputs['Color'], sep.inputs['Color'])
        nt.links.new(sep.outputs['Green'], b.inputs['Roughness']); nt.links.new(sep.outputs['Blue'], b.inputs['Metallic'])
        nm = img('T_W02_HullPanel_Normal.png', 'Non-Color')           # DirectX map: flip green for Blender's OpenGL normal node
        sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(nm.outputs['Color'], sp.inputs['Color'])
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sp.outputs['Green'], inv.inputs[1])
        cm = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sp.outputs['Red'], cm.inputs['Red']); nt.links.new(inv.outputs['Value'], cm.inputs['Green'])
        nt.links.new(sp.outputs['Blue'], cm.inputs['Blue'])
        nn = nt.nodes.new('ShaderNodeNormalMap'); nn.uv_map = 'UV0'; nt.links.new(cm.outputs['Color'], nn.inputs['Color']); nt.links.new(nn.outputs['Normal'], b.inputs['Normal'])
    return m


def mesh_object(name, V, F, S, UV, slots):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
    for s in slots:
        me.materials.append(material(s))
    me.polygons.foreach_set('material_index', np.asarray(S, np.int32))
    uv = me.uv_layers.new(name='UV0'); uv.data.foreach_set('uv', np.asarray(UV, np.float32).reshape(-1))
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.set_sharp_from_angle(angle=math.radians(35.0)); me.update()
    return bpy.data.objects.new(name, me)


import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KW = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
          use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True,
          add_leaf_bones=False, path_mode='STRIP', embed_textures=False, use_custom_props=False, bake_anim=False, colors_type='NONE')
cols = {}; rep = {}
CTX = bpy.context.scene                                              # background mode: the context scene ('meadow'); nothing else selected
for u in BJ['units']:
    piv = np.array(u['pivotSiteM'], float); sc_ = SCN[u['station']]
    for L in u['lods']:
        z = np.load(os.path.join(WORK, L['npz'])); name = '%s_LOD%d' % (u['unit'], L['lod'])
        ob = mesh_object(name, (z['V'] - piv) * 100.0, z['F'], z['S'], z['UV'], u['slots'])
        CTX.collection.objects.link(ob); bpy.context.view_layer.update()
        for o in CTX.objects:
            if o is not None and o is not ob:
                o.select_set(False)
        ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(FBXD, name + '.fbx'), **KW)
        CTX.collection.objects.unlink(ob); ob.location = tuple(piv * 100.0)
        key = 'W02_%s_LOD%d' % (u['station'].capitalize(), L['lod'])
        if key not in cols:
            cols[key] = bpy.data.collections.new(key); sc_.collection.children.link(cols[key])
        cols[key].objects.link(ob)
        rep[name] = {'triangles': len(ob.data.polygons), 'materials': [m.name for m in ob.data.materials]}
for key, c in cols.items():                                          # LOD1 / LOD2 hidden in the editable scenes
    sc_ = SCN['meadow' if 'Meadow' in key else 'relay']; lc = sc_.view_layers[0].layer_collection.children[key]
    lc.hide_viewport = not key.endswith('LOD0'); c.hide_render = not key.endswith('LOD0')
# context: the shared original assembly, LINKED read-only from the MAIN165 current-world.blend (metres -> scaled 100 into the cm scene)
with bpy.data.libraries.load(os.path.join(ROOT, CURRENT_WORLD), link=True, relative=True) as (src, dst):
    dst.collections = ['Stations']
cw = [o for o in dst.collections[0].objects if o.type == 'MESH']
from mathutils import Vector
centre = lambda o: sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8
for st, sc_ in SCN.items():
    org = Vector(CURRENT_ORIGINS[st]); src_c = bpy.data.collections.new('SRC_current_%s (linked, read-only)' % st)
    for o in cw:
        if (centre(o) - org).length < 1500:
            src_c.objects.link(o)
    ref = bpy.data.collections.new('REF_current_hangar_%s' % st); sc_.collection.children.link(ref)
    e = bpy.data.objects.new('REF_current_hangar_%s (MAIN165 current-world, not the installed asset)' % st, None); e.instance_type = 'COLLECTION'
    e.instance_collection = src_c; e.location = -org * 100.0; e.scale = (100.0, 100.0, 100.0); ref.objects.link(e)
    d = bpy.data.lights.new('SUN_' + st, 'SUN'); d.energy = 3.2; d.angle = math.radians(1.0); so = bpy.data.objects.new('SUN_' + st, d); sc_.collection.objects.link(so)
    v = SUN[st]; vv = Vector((v[1], v[0], v[2])).normalized(); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = vv.to_track_quat('Z', 'Y')
    w = bpy.data.worlds.new('W_' + st); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.022, 0.03, 1); sc_.world = w
    sc_['frame'] = 'station165 site, scene in native cm (x right, y outbound, z up; origin = berth reference point)'
# reference: collision proposals (wire), per station scene, hidden
for st in ('meadow', 'relay'):
    ref = bpy.data.collections.new('W02_%s_Reference_MAIN262' % st.capitalize()); SCN[st].collection.children.link(ref)
    rows = json.load(open(os.path.join(WORK, 'data', 'collision_%s.json' % st), encoding='utf-8'))['proposals']; cc = bpy.data.collections.new('W02_%s_Collision' % st.capitalize())
    ref.children.link(cc)
    for r in rows:
        if r['shape'] == 'box':
            c, h, ax, az = np.array(r['centre']), np.array(r['half']), np.array(r['axisX']), np.array(r['axisZ']); A = np.array([ax, np.cross(az, ax), az])
            P_ = [c + sx * h[0] * A[0] + sy * h[1] * A[1] + sz * h[2] * A[2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
            F_ = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        else:
            P_, F_ = r['pointsSiteM'], r['hullFaces']
        me = bpy.data.meshes.new(r['id']); me.from_pydata((np.asarray(P_) * 100.0).tolist(), [], [tuple(f) for f in F_]); ob = bpy.data.objects.new(r['id'], me)
        ob.display_type = 'WIRE'; ob.hide_render = True; cc.objects.link(ob)
    SCN[st].view_layers[0].layer_collection.children['W02_%s_Reference_MAIN262' % st.capitalize()].hide_viewport = True
bpy.ops.wm.save_as_mainfile(filepath=BLEND, relative_remap=True)
bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()
json.dump(rep, open(os.path.join(WORK, 'data', 'export.json'), 'w', encoding='utf-8'), indent=1)
print('W02M_EXPORT_OK', len(rep), 'fbx', flush=True)
