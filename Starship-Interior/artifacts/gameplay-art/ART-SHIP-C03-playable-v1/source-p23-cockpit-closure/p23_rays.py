# ART-SHIP-C03 candidate-p23-cockpit-closure (Claude, MAIN517): first-hit rays at the two P22 cameras (FOV 76, 16:9) on the installed cockpit
# geometry (P22 Interior, P18r1 hull, staging-p0 glass, P8 deck, P16 cooling) and optionally the P23 closure. NO render. For every ray: what it hits
# (object, face, piece, slot, back face), the hit point, and where it crosses the closure plane X = XW (if it reaches it before its hit).
# Usage: run_bl.ps1 -Script p23_rays.py -ScriptArgs "<out json>|<ship>|<XW>|<cols>|<closure fbx or ->"
import bpy, sys, os, json, math
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; OUTF, SHIP, XW, NC, CL = ARGS[0], ARGS[1], float(ARGS[2]), int(ARGS[3]), ARGS[4]; NR = NC * 9 // 16
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
def imp(path, tag):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1; o = new[0]; o.name = tag; return o
P17 = os.path.join(SHIP, 'candidate-p17-cockpit-detail')
imp(os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'fbx', 'SM_C03_Interior.fbx'), 'Interior'); H = imp(os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'), 'Hull')
imp(os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx'), 'Glass'); imp(os.path.join(SHIP, 'candidate-p8-interior-material', 'fbx', 'SM_C03_Deck.fbx'), 'Deck')
for k in ('SM_C03_Cooling_A', 'SM_C03_Cooling_B'): imp(os.path.join(SHIP, 'candidate-p16-coldchain-detail', 'fbx', k + '.fbx'), k)
if CL != '-': imp(CL, 'Closure')
FR = json.load(open(os.path.join(P17, 'reports', 'fbx-report.json'), encoding='utf-8'))['pieces']; IP = {}
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): IP[f] = p
MW = H.matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2])); MI = MW.inverted(); UEof = lambda v: (lambda q: (q.x, -q.y, q.z))(MI @ v)
VIEWS = json.load(open(os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'data', 'views.json'), encoding='utf-8-sig')); dg = bpy.context.evaluated_depsgraph_get(); out = {}
th = math.tan(math.radians(76) / 2); tv = th * 9 / 16
for vn, v in VIEWS.items():
    eye = W(v['eye']); E = v['eye']; rot = (W(v['target']) - eye).normalized().to_track_quat('-Z', 'Y').to_matrix(); rows = []
    for j in range(NR):
        for i in range(NC):
            d = (rot @ Vector((((i + .5) / NC * 2 - 1) * th, -(((j + .5) / NR * 2 - 1) * tv), -1))).normalized()
            hit, loc, nrm, fi, ob, _ = SC.ray_cast(dg, eye, d)
            if not hit: rows.append([i, j, 'nothing', -1, '', '', 0, None, None, None, None, None]); continue
            poly = ob.data.polygons[fi]; slot = ob.material_slots[poly.material_index].material.name.split('.')[0] if ob.material_slots else ''
            back = 1 if (ob.matrix_world.to_3x3() @ poly.normal).dot(d) > 0 else 0; ue = UEof(loc); cy = cz = None
            if ue[0] > XW + 1e-6:
                t = (XW - E[0]) / (ue[0] - E[0]); cy = round(E[1] + t * (ue[1] - E[1]), 2); cz = round(E[2] + t * (ue[2] - E[2]), 2)
            rows.append([i, j, ob.name, fi, IP.get(fi, '') if ob.name == 'Interior' else '', slot, back, round(ue[0], 2), round(ue[1], 2), round(ue[2], 2), cy, cz])
    out[vn] = {'eye': v['eye'], 'target': v['target'], 'fov': 76, 'grid': [NC, NR], 'xw': XW, 'cols': ['i', 'j', 'object', 'face', 'piece', 'slot', 'backFace', 'x', 'y', 'z', 'crossY', 'crossZ'], 'rows': rows}
json.dump(out, open(OUTF, 'w', encoding='utf-8', newline='\n')); print('P23_RAYS_DONE', {k: len(v['rows']) for k, v in out.items()})
