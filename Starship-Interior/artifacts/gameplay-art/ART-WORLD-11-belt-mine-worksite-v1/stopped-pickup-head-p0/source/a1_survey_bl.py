# MAIN675 survey (Claude): MineMouth.blend read only, Rim621 'berth-wide' camera. (1) rays through the engineering anchor pixels vs the anchor site points;
# (2) per-pixel first hit over the pickup window: object, site point, face normal. Usage: run_bl.ps1 -Blend MineMouth.blend -Script a1_survey_bl.py -ScriptArgs "<comparison.json>|<anchors.json>|<out dir>|x0,y0,x1,y1"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; CAMJ, ANC, OUT, BOX = A[:4]; os.makedirs(OUT, exist_ok=True); X0, Y0, X1, Y1 = map(int, BOX.split(','))
B = lambda v: (float(v[0]), -float(v[1]), float(v[2])); SC = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
cam = json.load(open(CAMJ, encoding='utf-8-sig'))['cameras']['berth-wide']; E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
def ray(px, py):
    dr = FW + RT * ((px - 640) / FPX) - UP * ((py - 360) / FPX); return dr / np.linalg.norm(dr)
def hit(dr):
    h = SC.ray_cast(dg, Vector(B(E)), Vector(B(dr)), distance=5000.0); return (h[4].name, np.array(B(h[1])), np.array(B(h[2]))) if h[0] else ('', None, None)
an = json.load(open(ANC, encoding='utf-8'))['anchors']; chk = {}
for k, a in an.items():
    p = np.array(a['siteM']); d = p - E; z = d @ FW; px = [640 + d @ RT / z * FPX, 360 - d @ UP / z * FPX]; nm, q, n = hit(d / np.linalg.norm(d))
    chk[k] = {'anchor': a['siteM'], 'pixelMine': np.round(px, 1).tolist(), 'pixelEng': a['pixel720'], 'firstHit': nm, 'hitPoint': None if q is None else np.round(q, 3).tolist(), 'rayDistToAnchorM': None if q is None else round(float(np.linalg.norm(q - E) - np.linalg.norm(d)), 3), 'normal': None if n is None else np.round(n, 3).tolist()}
H, W = Y1 - Y0, X1 - X0; NM = np.full((H, W), '', dtype=object); PT = np.zeros((H, W, 3)); NN = np.zeros((H, W, 3))
for y in range(Y0, Y1):
    for x in range(X0, X1):
        nm, q, n = hit(ray(x + 0.5, y + 0.5))
        if nm: NM[y - Y0, x - X0] = nm; PT[y - Y0, x - X0] = q; NN[y - Y0, x - X0] = n
np.savez_compressed(os.path.join(OUT, 'idmap.npz'), NAME=NM.astype(str), PT=PT, NN=NN, box=np.array([X0, Y0, X1, Y1]))
names, cnt = np.unique(NM.astype(str), return_counts=True)
json.dump({'camera': cam, 'anchors': chk, 'window': [X0, Y0, X1, Y1], 'pixelsByObject': {str(a): int(b) for a, b in zip(names, cnt)}}, open(os.path.join(OUT, 'survey.json'), 'w', encoding='utf-8'), indent=1)
print('SURVEY_OK', json.dumps(chk), {str(a): int(b) for a, b in zip(names, cnt)})
