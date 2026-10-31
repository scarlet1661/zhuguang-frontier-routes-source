# ART-WORLD-02 P1 (Claude): CPU Cycles renders from the editable P1 blend (LOD0 + the linked current hangar), K-01 reference hull at the
# native ship pose. 8 keyframes (data/keyframes.json: current-default vs proposed-chase, same ship position, both stations) to previews/,
# 4 diagnostic overviews (labelled diagnostic, not default views) to diagnostic/. CPU only; launched through run_bl.ps1.
# Usage: blender -b <P1 blend> --python w02m_render.py -- <work dir> <ship npz> <samples>
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP, SAMPLES = argv[0], argv[1], int(argv[2])
KF = json.load(open(os.path.join(WORK, 'data', 'keyframes.json'), encoding='utf-8'))
PRE, DIA = os.path.join(WORK, 'previews'), os.path.join(WORK, 'diagnostic'); os.makedirs(PRE, exist_ok=True); os.makedirs(DIA, exist_ok=True)
Z = np.load(SHIP); names = [str(n) for n in Z['names']]; glass = {i for i, n in enumerate(names) if n.split(' ', 1)[-1] in ('CanopyStarboard', 'CanopyWindshield', 'CanopyPort')}
T = Z['tris'].astype(np.float64)[:, :, [1, 0, 2]]; T = T[~np.array([o in glass for o in Z['obj']])]; n = len(T)         # UE ship cm -> site axes, cm
me = bpy.data.meshes.new('K01_reference'); me.vertices.add(n * 3); me.vertices.foreach_set('co', T.reshape(-1).astype(np.float32))
me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32)); me.polygons.add(n)
me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32)); me.update(calc_edges=True)
hm = bpy.data.materials.new('K01_reference'); hm.use_nodes = True; hm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.75, 0.55, 0.25, 1); me.materials.append(hm)
DIAG = {'meadow': (('overview', (-260.0, 700.0, 260.0), (205.0, 10.0, 20.0), 40.0), ('mouth', (-46.0, 118.0, 44.0), (2.0, 40.0, 24.0), 48.0),
                   ('modules', (360.0, -230.0, 60.0), (200.0, 20.0, 0.0), 55.0)),
        'relay': (('overview', (-700.0, 1100.0, 320.0), (150.0, 0.0, 110.0), 50.0), ('mouth', (-46.0, 118.0, 52.0), (2.0, 40.0, 30.0), 52.0),
                  ('modules', (-60.0, 200.0, 240.0), (165.0, 20.0, 140.0), 55.0))}
for m in bpy.data.materials:                                         # preview only: strong lamps would clip to white and hide their colour
    b = m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
    if b and b.inputs['Emission Strength'].default_value > 8.0:
        b.inputs['Emission Strength'].default_value = 8.0
done = []
for st in ('meadow', 'relay'):
    sc = bpy.data.scenes[st]; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'
    ship = bpy.data.objects.new('K01_reference_%s' % st, me); sc.collection.objects.link(ship)
    cd = bpy.data.cameras.new('CAM_%s' % st); cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 10.0; cd.clip_end = 1.0e7
    cam = bpy.data.objects.new('CAM_%s' % st, cd); sc.collection.objects.link(cam); sc.camera = cam

    def aim(loc_m, tgt_m, fov):
        cam.location = Vector(loc_m) * 100.0; d = Vector(tgt_m) * 100.0 - cam.location
        cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = d.to_track_quat('-Z', 'Y'); cd.angle = math.radians(fov)
    for f in [x for x in KF['frames'] if x['station'] == st]:
        ship.hide_render = False; ship.location = Vector(f['shipSiteM']) * 100.0; ship.rotation_euler = (0, 0, -f['yawRadians'])
        aim(f['cameraSiteM'], f['lookAtSiteM'], KF['fovHDeg'])
        sc.render.filepath = os.path.join(PRE, f['id'] + '.png'); bpy.ops.render.render(write_still=True, scene=st); done.append(f['id'])
    ship.location = (0, 0, 0); ship.rotation_euler = (0, 0, 0)                     # diagnostics: K-01 at the berth for scale
    for vid, loc, tgt, fov in DIAG[st]:
        aim(loc, tgt, fov); sc.render.filepath = os.path.join(DIA, '%s_%s.png' % (st, vid)); bpy.ops.render.render(write_still=True, scene=st); done.append(st + '_' + vid)
    print('W02M_RENDER', st, flush=True)
print('W02M_RENDER_OK', done, flush=True)
