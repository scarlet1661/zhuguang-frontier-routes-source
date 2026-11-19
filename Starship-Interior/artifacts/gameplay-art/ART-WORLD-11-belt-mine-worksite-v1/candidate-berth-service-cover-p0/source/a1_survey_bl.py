# MAIN670 survey (Claude): engineering MineMouth.blend read only, Rim621 comparison.json 'berth-wide' camera (= Foreground665 berth-wide). Per-pixel first
# hit over a window around the yellow line / gantry foot: object, material slot, site point (UE frame, m), normal. Writes idmap.npz + survey.json
# (pixels per object / slot, z statistics per object). Usage: run_bl.ps1 -Blend MineMouth.blend -Script a1_survey_bl.py -ScriptArgs "<comparison.json>|<out dir>|x0,y0,x1,y1"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; CAMJ, OUT, BOX = A[:3]; os.makedirs(OUT, exist_ok=True); X0, Y0, X1, Y1 = map(int, BOX.split(','))
B = lambda v: (float(v[0]), -float(v[1]), float(v[2])); SC = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
cam = json.load(open(CAMJ, encoding='utf-8-sig'))['cameras']['berth-wide']; E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
H, W = Y1 - Y0, X1 - X0; NM = np.full((H, W), '', dtype=object); MT = np.full((H, W), '', dtype=object); PT = np.zeros((H, W, 3)); NN = np.zeros((H, W, 3)); FI = np.full((H, W), -1, np.int32)
for y in range(Y0, Y1):
    for x in range(X0, X1):
        dr = FW + RT * ((x + 0.5 - 640) / FPX) - UP * ((y + 0.5 - 360) / FPX); dr /= np.linalg.norm(dr)
        h = SC.ray_cast(dg, Vector(B(E)), Vector(B(dr)), distance=5000.0)
        if h[0]:
            ob = h[4]; NM[y - Y0, x - X0] = ob.name; PT[y - Y0, x - X0] = B(h[1]); NN[y - Y0, x - X0] = B(h[2]); FI[y - Y0, x - X0] = h[3]
            me = ob.evaluated_get(dg).data
            try:
                mi = me.polygons[h[3]].material_index; MT[y - Y0, x - X0] = ob.material_slots[mi].material.name if mi < len(ob.material_slots) and ob.material_slots[mi].material else ''
            except Exception: pass
np.savez_compressed(os.path.join(OUT, 'idmap.npz'), NAME=NM.astype(str), MAT=MT.astype(str), PT=PT, NN=NN, FI=FI, box=np.array([X0, Y0, X1, Y1]))
st = {}
for n in np.unique(NM.astype(str)):
    m = NM == n
    if not n: st['(sky/none)'] = int(m.sum()); continue
    z = PT[m][:, 2]; mats = {str(k): int(v) for k, v in zip(*np.unique(MT[m].astype(str), return_counts=True))}
    ob = bpy.data.objects[n]; st[n] = {'px': int(m.sum()), 'zMin': round(float(z.min()), 3), 'zMed': round(float(np.median(z)), 3), 'zMax': round(float(z.max()), 3), 'mats': mats,
                                      'mesh': ob.data.name if ob.type == 'MESH' else ob.type, 'parent': ob.parent.name if ob.parent else '', 'collections': [c.name for c in ob.users_collection]}
json.dump({'camera': cam, 'window': [X0, Y0, X1, Y1], 'objects': st}, open(os.path.join(OUT, 'survey.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('SURVEY_OK', json.dumps({k: (v['px'] if isinstance(v, dict) else v) for k, v in st.items()}, ensure_ascii=False))
