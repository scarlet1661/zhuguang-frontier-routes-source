# ART-SHIP-C03 MAIN516 backup (Claude): read-only visibility of the windshield liner / front wall at the two contract cameras. NO render.
# Installed geometry (P17 Interior, P18r1 hull, staging-p0 glass, P8 deck, P16 cooling); 320 x 180 first-hit rays per view (the same grid as the
# P17 coverage). Each hit -> object, face index, piece (Interior: P17 fbx-report ranges), slot, whether the face is seen from its back, UV0 of the face
# (mean of its corners) and the hit point. Writes <work>/liner-rays-<view>.json (+ .npy category grid). Usage: run_bl.ps1 -Script p22_liner_rays.py -ScriptArgs "<work>|<ship>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP = ARGS[0], ARGS[1]
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
def imp(path, tag):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1; o = new[0]; o.name = tag; return o
P17 = os.path.join(SHIP, 'candidate-p17-cockpit-detail')
OB = {'Interior': imp(os.path.join(P17, 'fbx', 'SM_C03_Interior.fbx'), 'Interior'), 'Hull': imp(os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'), 'Hull'),
      'Glass': imp(os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx'), 'Glass'), 'Deck': imp(os.path.join(SHIP, 'candidate-p8-interior-material', 'fbx', 'SM_C03_Deck.fbx'), 'Deck')}
for k in ('SM_C03_Cooling_A', 'SM_C03_Cooling_B'): OB[k] = imp(os.path.join(SHIP, 'candidate-p16-coldchain-detail', 'fbx', k + '.fbx'), k)
FR = json.load(open(os.path.join(P17, 'reports', 'fbx-report.json'), encoding='utf-8'))['pieces']; IP = {}
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): IP[f] = p
H = OB['Hull']; MW = H.matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2])); s = (W((100, 0, 0)) - W((0, 0, 0))).length / 100; MI = MW.inverted()
UEof = lambda v: (lambda q: (q.x, -q.y, q.z))(MI @ v)
VIEWS = json.load(open(os.path.join(WORK, 'views.json'), encoding='utf-8-sig')); dg = bpy.context.evaluated_depsgraph_get(); out = {}
cam_angle = math.radians(76); th = math.tan(cam_angle / 2); tv = th * 9 / 16
for vn, v in VIEWS.items():
    eye = W(v['eye']); fwd = (W(v['target']) - eye).normalized(); rot = fwd.to_track_quat('-Z', 'Y').to_matrix(); rows = []
    for j in range(180):
        for i in range(320):
            d = (rot @ Vector((((i + .5) / 320 * 2 - 1) * th, -(((j + .5) / 180 * 2 - 1) * tv), -1))).normalized()
            hit, loc, nrm, fi, ob, _ = SC.ray_cast(dg, eye, d)
            if not hit: rows.append([i, j, 'nothing', -1, '', '', 0, 0, 0, 0, 0, 0]); continue
            me = ob.data; poly = me.polygons[fi]; slot = ob.material_slots[poly.material_index].material.name.split('.')[0] if ob.material_slots else ''
            back = 1 if (ob.matrix_world.to_3x3() @ poly.normal).dot(d) > 0 else 0
            uvl = me.uv_layers.get('UVMap'); uv = [0.0, 0.0]
            if uvl: us = [uvl.data[li].uv for li in poly.loop_indices]; uv = [sum(u.x for u in us) / len(us), sum(u.y for u in us) / len(us)]
            ue = UEof(loc); piece = IP.get(fi, '') if ob.name == 'Interior' else ''
            rows.append([i, j, ob.name, fi, piece, slot, back, round(uv[0], 6), round(uv[1], 6), round(ue[0], 1), round(ue[1], 1), round(ue[2], 1)])
    out[vn] = {'eye': v['eye'], 'target': v['target'], 'fov': 76, 'cols': ['i', 'j', 'object', 'face', 'piece', 'slot', 'backFace', 'u', 'v', 'x', 'y', 'z'], 'rows': rows}
json.dump(out, open(os.path.join(WORK, 'liner-rays.json'), 'w', encoding='utf-8', newline='\n'))
print('LINER_RAYS_DONE', {k: len(v['rows']) for k, v in out.items()})
