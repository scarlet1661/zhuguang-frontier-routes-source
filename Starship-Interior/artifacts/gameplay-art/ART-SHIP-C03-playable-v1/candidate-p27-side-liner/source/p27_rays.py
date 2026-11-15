# ART-SHIP-C03 candidate-p27-side-liner (Claude, MAIN527; copied from p26_rays.py): first-hit rays (no render) on the installed cockpit (P22 Interior,
# P18r1 hull, staging-p0 glass, P8 deck, P16 cooling, P24 closure) with the delivered P26 forward liner ('FwdLiner'), plus optionally a P27 liner
# FBX ('Liner'). Views: the P22 approach and seated cameras,
# seated turned 30 deg left / right, and the P25 / Cabin525 stairs camera. Each ray: i, j, unit direction (UE), first hit object / face / piece / slot /
# back face / point (UE cm). Copied from p24_rays.py. Usage: run_bl.ps1 -Script p26_rays.py -ScriptArgs "<out json>|<ship>|<cols>|<liner fbx or ->"
import bpy, sys, os, json, math
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; OUTF, SHIP, NC, LN = ARGS[0], ARGS[1], int(ARGS[2]), ARGS[3]; NR = NC * 9 // 16
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
def imp(path, tag):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1; o = new[0]; o.name = tag; return o
P17 = os.path.join(SHIP, 'candidate-p17-cockpit-detail')
imp(os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'fbx', 'SM_C03_Interior.fbx'), 'Interior'); H = imp(os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'), 'Hull')
imp(os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx'), 'Glass'); imp(os.path.join(SHIP, 'candidate-p8-interior-material', 'fbx', 'SM_C03_Deck.fbx'), 'Deck')
for k in ('SM_C03_Cooling_A', 'SM_C03_Cooling_B'): imp(os.path.join(SHIP, 'candidate-p16-coldchain-detail', 'fbx', k + '.fbx'), k)
imp(os.path.join(SHIP, 'candidate-p24-cockpit-joints', 'fbx', 'SM_C03_CockpitClosure.fbx'), 'Closure')
imp(os.path.join(SHIP, 'candidate-p26-forward-liner', 'fbx', 'SM_C03_ForwardLiner.fbx'), 'FwdLiner')
if LN != '-': imp(LN, 'Liner')
FR = json.load(open(os.path.join(P17, 'reports', 'fbx-report.json'), encoding='utf-8'))['pieces']; IP = {}
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): IP[f] = p
MW = H.matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2])); MI = MW.inverted(); UE = lambda v: (lambda q: (q.x, -q.y, q.z))(MI @ v); UEd = lambda v: (lambda q: (q.x, -q.y, q.z))(MI.to_3x3() @ v)
V0 = json.load(open(os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'data', 'views.json'), encoding='utf-8-sig'))
def turned(v, deg):
    e, t = Vector(v['eye']), Vector(v['target']); d = t - e; a = math.radians(deg); r = Vector((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), d.z)); return {'eye': v['eye'], 'target': list(e + r)}
yaw, pit = math.radians(14.534455), math.radians(17.51024); ST = [550.0, -70.0, 132.0]                    # P25 / Cabin525 stairs camera (ship cm = capture - 98.5 Z)
STAIRS = {'eye': ST, 'target': [ST[0] + 1000 * math.cos(pit) * math.cos(yaw), ST[1] + 1000 * math.cos(pit) * math.sin(yaw), ST[2] + 1000 * math.sin(pit)]}
VIEWS = {'approach': V0['approach'], 'seated': V0['seated'], 'seatedLeft30': turned(V0['seated'], -30), 'seatedRight30': turned(V0['seated'], 30), 'stairs': STAIRS}
dg = bpy.context.evaluated_depsgraph_get(); out = {}; th = math.tan(math.radians(76) / 2); tv = th * 9 / 16
for vn, v in VIEWS.items():
    eye = W(v['eye']); rot = (W(v['target']) - eye).normalized().to_track_quat('-Z', 'Y').to_matrix(); rows = []
    for j in range(NR):
        for i in range(NC):
            d = (rot @ Vector((((i + .5) / NC * 2 - 1) * th, -(((j + .5) / NR * 2 - 1) * tv), -1))).normalized(); du = UEd(d); hit, loc, nrm, fi, ob, _ = SC.ray_cast(dg, eye, d)
            if not hit: rows.append([i, j, round(du[0], 6), round(du[1], 6), round(du[2], 6), 'nothing', -1, '', '', 0, None, None, None]); continue
            poly = ob.data.polygons[fi]; slot = ob.material_slots[poly.material_index].material.name.split('.')[0] if ob.material_slots else ''
            back = 1 if (ob.matrix_world.to_3x3() @ poly.normal).dot(d) > 0 else 0; p = UE(loc)
            rows.append([i, j, round(du[0], 6), round(du[1], 6), round(du[2], 6), ob.name, fi, IP.get(fi, '') if ob.name == 'Interior' else '', slot, back, round(p[0], 2), round(p[1], 2), round(p[2], 2)])
    out[vn] = {'eye': v['eye'], 'target': [round(x, 3) for x in v['target']], 'fov': 76, 'grid': [NC, NR], 'cols': ['i', 'j', 'dx', 'dy', 'dz', 'object', 'face', 'piece', 'slot', 'backFace', 'x', 'y', 'z'], 'rows': rows}
json.dump(out, open(OUTF, 'w', encoding='utf-8', newline='\n')); print('P26_RAYS_DONE', {k: len(v['rows']) for k, v in out.items()})
