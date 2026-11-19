# MAIN681 single-grey native test (Claude): the MAIN616 berth scene recipe (m1_render.py: berth-wide camera, one even ambient light, rock bodies open to
# the ambient, other rows in their flat colours) but the crew module in ONE grey for both states: before = shared LOD0; after = LOD0 without body faces
# 2 / 3 plus the w1_window geometry (glass left out). Full 1280 x 720 frames. Usage: run_bl.ps1 -Script r1_grey_bl.py -ScriptArgs "<out dir>|<samples>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; OUT = A[0]; SAMPLES = int(A[1]); sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from m1_common import *; import w1_window as WW
src = open(os.path.join(HERE, 'm1_render.py'), encoding='utf-8').read(); head = src.split('STATE = {}')[0].split("A = sys.argv")[0]
exec(compile(src.split('STATE = {}')[0].replace("A = sys.argv[sys.argv.index('--') + 1:]; CAND, OUT, TAG = A[:3]; SAMPLES = int(A[3]) if len(A) > 3 else 48; sys.dont_write_bytecode = True", "TAG = 'grey'"), 'm1_render_head', 'exec'))
GREY = [('GREY', (0.50, 0.50, 0.50))]
M0 = source(0); TS0 = s2site(M0.P)
keep = np.ones(len(TS0), bool); keep[[2, 3]] = False
WT = WW.triangles(WW.build()); new = np.array([t for t, n, r in WT if r != 'glass']); TSn = s2site(new)
STATE = {'before': add('CREW_before', TS0, np.zeros(len(TS0), int), GREY), 'after': add('CREW_after', np.concatenate([TS0[keep], TSn]), np.zeros(int(keep.sum()) + len(TSn), int), GREY)}
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (*AMBIENT, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
cm = berth_camera(); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 30000; cam.data.angle = math.radians(cm['fov']); SC.collection.objects.link(cam); SC.camera = cam
fb, ub = BD(cm['fw']).normalized(), BD(cm['up']).normalized(); Mx = Matrix((fb.cross(ub).normalized(), ub, -fb)).transposed().to_4x4(); Mx.translation = B3(cm['eye']); cam.matrix_world = Mx
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = SAMPLES; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.resolution_percentage = 100; SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
for st in ('before', 'after'):
    for k, o in STATE.items(): o.hide_render = k != st
    SC.render.filepath = os.path.join(OUT, 'grey_berth-wide_%s_720.png' % st); bpy.ops.render.render(write_still=True); print('GREY', st, flush=True)
P2, _ = project(cm, TSn.reshape(-1, 3)); json.dump({'newTriangles': len(TSn), 'removed': [2, 3], 'projectedBox': [float(P2[:, 0].min()), float(P2[:, 1].min()), float(P2[:, 0].max()), float(P2[:, 1].max())], 'samples': SAMPLES, 'ambient': AMBIENT,
           'rowsLoaded': len(loaded)}, open(os.path.join(OUT, 'grey-report.json'), 'w'), indent=1); print('GREY_OK', len(TSn), np.round(P2.min(0), 1), np.round(P2.max(0), 1))
