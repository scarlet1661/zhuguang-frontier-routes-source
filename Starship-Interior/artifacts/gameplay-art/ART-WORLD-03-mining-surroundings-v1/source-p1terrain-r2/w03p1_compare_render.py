# ART-WORLD-03 P1 terrain r2 (Claude): same-camera before / after CPU renders of the dump-ramp top (Blender, background, CPU only;
# launched through freight-art-v132/run_bl.ps1). Loads the LOD0 meshes of all 8 chunks of a work dir (lod0/mesh/*.npz: positions,
# corner normals, UVs, slots), puts the delivered material sample on them (staging-p1-material-sample textures, read-only: Regolith /
# pit rock / dump rock with their tile sizes and the dump tint; installed flat colours for haul road / gravel / pond), lights them with
# the MAIN257 mine_surface sun (unchanged) plus a 3 % grey sky so the shaded side stays readable, and renders one fixed camera on the
# outer side of the ramp-top cut looking back at it. Nothing is saved but the two PNGs (no .blend).
# Usage: blender -b --python w03p1_compare_render.py -- <P0 source> <游戏 root> <material sample dir> <before work> <after work> <out dir> <samples>
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; P0SRC, ROOT, MAT, BEFORE, AFTER, OUT, SPP = argv[:6] + [int(argv[6])]
sys.path.insert(0, P0SRC); sys.dont_write_bytecode = True
import w03_kit as K
os.makedirs(OUT, exist_ok=True); MP = json.load(open(os.path.join(MAT, 'params', 'material_params.json'), encoding='utf-8'))['materials']
R = K.DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); L = float(np.linalg.norm(b - a)); u = (b - a) / L; nv = np.array([-u[1], u[0]])
G0 = K.Ground(ROOT)


def sock(node, ident, out=False):
    return next(s for s in (node.outputs if out else node.inputs) if s.identifier == ident)


def textured(name, set_, tile, tint=(1.0, 1.0, 1.0), rough_off=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; Lk = m.node_tree.links; bsdf = N['Principled BSDF']
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 4.0 / tile
    Lk.new(uv.outputs['UV'], sc.inputs[0])

    def tex(kind, srgb):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(MAT, 'textures', 'T_W03_%s_%s.png' % (set_, kind)), check_existing=True)
        t.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; Lk.new(sc.outputs['Vector'], t.inputs['Vector']); return t
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; sock(mx, 'Factor_Float').default_value = 1.0
    Lk.new(tex('BC', True).outputs['Color'], sock(mx, 'A_Color')); sock(mx, 'B_Color').default_value = (*tint, 1.0); Lk.new(sock(mx, 'Result_Color', True), bsdf.inputs['Base Color'])
    sp = N.new('ShaderNodeSeparateColor'); Lk.new(tex('N', False).outputs['Color'], sp.inputs['Color']); inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0; Lk.new(sp.outputs['Green'], inv.inputs[1]); cb = N.new('ShaderNodeCombineColor')                  # DirectX -> OpenGL green
    Lk.new(sp.outputs['Red'], cb.inputs['Red']); Lk.new(inv.outputs[0], cb.inputs['Green']); Lk.new(sp.outputs['Blue'], cb.inputs['Blue'])
    nm = N.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; Lk.new(cb.outputs['Color'], nm.inputs['Color']); Lk.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    so = N.new('ShaderNodeSeparateColor'); Lk.new(tex('ORM', False).outputs['Color'], so.inputs['Color']); ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'
    Lk.new(so.outputs['Green'], ad.inputs[0]); ad.inputs[1].default_value = rough_off; Lk.new(ad.outputs[0], bsdf.inputs['Roughness']); bsdf.inputs['Metallic'].default_value = 0.0
    return m


def flat(name, rgb, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*rgb, 1.0); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = 0.0; return m


dr = MP['MI_W03_DumpRock']
MATS = {'MI_W01_MoonRegolith': textured('MI_W01_MoonRegolith', 'Regolith', MP['MI_W01_MoonRegolith']['tileNearM']),
        'MI_W01_MinePitRock': textured('MI_W01_MinePitRock', 'Rock', MP['MI_W01_MinePitRock']['tileNearM']),
        'MI_W03_DumpRock': textured('MI_W03_DumpRock', 'Rock', dr['tileNearM'], tuple(dr['tint']), dr.get('roughnessOffset', 0.0)),
        'MI_AGP005B_VHaulRoad': flat('MI_AGP005B_VHaulRoad', (0.1812, 0.1384, 0.0976), 0.95), 'MI_AGP005B_VGravel': flat('MI_AGP005B_VGravel', (0.1384, 0.1274, 0.1119), 0.96),
        'MI_AGP005B_VPond': flat('MI_AGP005B_VPond', (0.0612, 0.0976, 0.107), 0.2)}


def load(work):
    for o in [o for o in bpy.data.objects if o.get('w03')]:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
    B = json.load(open(os.path.join(work, 'lod0', 'data', 'build.json'), encoding='utf-8'))
    for rec in B['units']:
        z = np.load(os.path.join(work, 'lod0', rec['npz'])); V, F, S, UV, Nn = z['V'], z['F'], z['S'], z['UV'], z['N']
        me = bpy.data.meshes.new(rec['unit']); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel().astype(np.float32)); me.loops.add(3 * len(F))
        me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, 3 * len(F), 3, dtype=np.int32))
        for s in rec['slots']:
            me.materials.append(MATS[s])
        me.polygons.foreach_set('material_index', S.astype(np.int32)); me.update(calc_edges=True)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', UV.astype(np.float32).ravel())
        me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.normals_split_custom_set([tuple(n) for n in Nn.reshape(-1, 3)])
        ob = bpy.data.objects.new(rec['unit'], me); ob['w03'] = True; bpy.context.scene.collection.objects.link(ob)


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, 900, 100; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 0.0
w = bpy.data.worlds.new('sky3'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.5, 0.5, 0.5, 1.0); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.06; sc.world = w
sun, _ = K.sun_dir(ROOT); ld = bpy.data.lights.new('SUN_MAIN257', 'SUN'); ld.energy = 4.0; ld.angle = math.radians(0.53); lo = bpy.data.objects.new('SUN_MAIN257', ld)
lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = Vector(sun).to_track_quat('Z', 'Y'); sc.collection.objects.link(lo)
Cxy = a + (L + 45.0) * u - 30.0 * nv; Txy = a + (L + 5.0) * u - 8.0 * nv                     # outside the cut, right of the road, looking back at it
C = Vector((Cxy[0], Cxy[1], max(32.0, float(G0.height(Cxy[None, :])[0]) + 3.0))); T = Vector((Txy[0], Txy[1], 23.0))
cd = bpy.data.cameras.new('CAM_rampTop'); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(50.0); cd.clip_start = 0.1; cd.clip_end = 20000.0
cam = bpy.data.objects.new('CAM_rampTop', cd); cam.location = C; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (T - C).to_track_quat('-Z', 'Y'); sc.collection.objects.link(cam); sc.camera = cam
for tag, work in (('before', BEFORE), ('after', AFTER)):
    load(work); sc.render.filepath = os.path.join(OUT, 'ramp-top-%s.png' % tag); bpy.ops.render.render(write_still=True); print('W03P1_COMPARE_RENDER', tag, flush=True)
json.dump({'cameraB': list(C), 'targetB': list(T), 'cameraUEcm': [round(100 * C[1]), round(100 * C[0]), round(100 * C[2])], 'targetUEcm': [round(100 * T[1]), round(100 * T[0]), round(100 * T[2])],
           'hfovDeg': 50.0, 'resolution': [1600, 900], 'sunB': list(sun), 'sunEnergy': 4.0, 'skyGrey': 0.06 * 0.5, 'samples': SPP},
          open(os.path.join(OUT, 'ramp-top-camera.json'), 'w', encoding='utf-8'), indent=1)
print('W03P1_COMPARE_RENDER_OK', flush=True)
