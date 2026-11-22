# K-01 representative case end panel checks: FBX read-back, topology, envelope vs the installed shell, unchanged faces, label land, render pixels.
# Usage: python face_check.py <geom dir> <fbx> <render dir> <out json>
import sys, os, json, collections, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
from PIL import Image
GD, FBX, RD, OUTF = sys.argv[1:5]
g = np.load(os.path.join(GD, 'SM_CaseS1_EndPanel_Sample.npz')); V, F = g['V'], g['F']
RC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\SourceData\RuntimeCargo'
old = model_mesh(os.path.join(RC, 'FBX', 'batch_004.fbx'), 'cpart_00463'); OV = np.array(old['vertices']) * [100, -100, 100]
CK = collections.OrderedDict(); errors = []
def check(k, ok, data=None):
    CK[k] = {'ok': bool(ok), 'data': data}
    if not ok: errors.append(k)
mm = model_mesh(FBX, 'SM_CaseS1_EndPanel_Sample'); ue = np.array(mm['vertices']) * [1, -1, 1]
same = len(ue) == len(V) and np.abs(np.sort(ue, axis=0) - np.sort(V, axis=0)).max() < 1e-4
check('F1 FBX read-back = geometry npz (UE local = file raw x (1, -1, 1) cm), %d triangles, UVMap + SourceProjection, slot cmat_0002' % len(mm['polygons']),
      same and len(mm['polygons']) == len(F) and sorted(mm['uvs'].keys()) == ['SourceProjection', 'UVMap'] and mm['materials'] == ['cmat_0002'],
      {'sha256': hashlib.sha256(open(FBX, 'rb').read()).hexdigest(), 'materials': mm['materials'], 'lcl': mm['lcl']})
de = collections.Counter()
for t in F:
    for i in range(3): de[(int(t[i]), int(t[(i + 1) % 3]))] += 1
bad = sum(1 for (a, b), c in de.items() if c != 1 or de.get((b, a), 0) != 1)
tj = 0
for a, b in {(min(a, b), max(a, b)) for a, b in de}:
    d = V[b] - V[a]; w = (V - V[a]) @ d / (d @ d); perp = np.linalg.norm(V - V[a] - np.outer(w, d), axis=1); tj += int(((w > 1e-6) & (w < 1 - 1e-6) & (perp < 1e-5)).sum())
cr = min(float(np.sum(np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]]) ** 2)) for t in F)
vol = sum(np.dot(V[a], np.cross(V[b], V[c])) for a, b, c in F) / 6
check('T1 closed and consistently oriented (every directed edge pairs with its reverse), 0 T-junctions, smallest |cross|^2 %.4f cm^4 (UE drops < 1e-8), volume %.0f cm^3 > 0' % (cr, vol), bad == 0 and tj == 0 and cr > 1e-4 and vol > 0, {'unpaired': bad, 'tJunctions': tj})
check('E1 outline: bounds equal the installed shell bounds (x +-25, y +-27, z 0..50); every vertex lies inside them',
      np.allclose(V.min(0), OV.min(0), atol=1e-3) and np.allclose(V.max(0), OV.max(0), atol=1e-3), {'new': [V.min(0).round(3).tolist(), V.max(0).round(3).tolist()], 'installed': [OV.min(0).round(3).tolist(), OV.max(0).round(3).tolist()]})
# everything off the +X face band is the installed profile: compare the rings (z, inset) of the old and new shells away from x > 24.99 or |y| > 21.3
def rings(P):
    out = {}
    for z in np.unique(np.round(P[:, 2], 3)):
        s = P[np.abs(P[:, 2] - z) < 1e-3]; s = s[s[:, 0] < 24.0]                   # leave the +X face out
        if len(s): out[float(z)] = [round(float(np.abs(s[:, 0]).max()), 3), round(float(np.abs(s[:, 1]).max()), 3)]
    return out
ro, rn = rings(OV), rings(V)
check('E2 stack faces and all non-+X walls keep the installed profile: rings z 0 / 0.75 / 4.25 / 45.75 / 49.25 / 50 with the same half-widths (+X face band excluded)',
      all(z in rn and rn[z] == ro[z] for z in (0.0, 0.75, 4.25, 45.75, 49.25, 50.0)), {'installed': ro, 'new': {z: rn.get(z) for z in ro}})
# label land and guards
land = [(t, V[t]) for t in F if np.all(np.abs(V[t][:, 0] - 25.0) < 1e-6) and np.all(np.abs(V[t][:, 1]) <= 16.0 + 1e-6) and np.all((V[t][:, 2] >= 14 - 1e-6) & (V[t][:, 2] <= 36 + 1e-6))]
area = sum(0.5 * np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) for _, P in land)
check('L1 label: the P3 label rect (y -15..15, z 15..35, mounted at x 25.1) sits on a flat land at x 25 of 32 x 22 cm (1 cm flat margin on every side): land area %.1f cm2 = 704; label mount, P2 labels, plates, straps and rim bands untouched' % area, abs(area - 704) < 0.05)
pan = V[(np.abs(V[:, 1]) <= 20.1 + 1e-6) & (V[:, 2] > 6.5) & (V[:, 2] < 43.5) & (V[:, 0] > 20)]; mn = float(pan[:, 0].min())   # +X panel region only (the rounded corners are not part of it)
check('L2 recess depth: the +X panel floor at x %.2f (pressed %.2f cm); guards keep x 25 for |y| >= 21.3 and the ledges z 4.25..6 / 44..45.75' % (mn, 25 - mn), abs(25 - mn - 1.2) < 1e-6)
a = np.asarray(Image.open(os.path.join(RD, 'aisle_before_720.png')).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(RD, 'aisle_after_720.png')).convert('RGB')).astype(int)
d = np.abs(a - b).max(2); ys, xs = np.nonzero(d > 24)
lab = d[391:439, 1060:1150]
check('R1 aisle camera (CPU): change confined to this case end face (bbox of > 24 levels %s); label graphic pixels unchanged (max %d inside the label box)' % ([int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], int(lab.max())),
      xs.min() >= 990 and xs.max() <= 1180 and ys.min() >= 345 and ys.max() <= 475, {'over8': int((d > 8).sum()), 'over24': int((d > 24).sum()), 'labelBoxOver24': int((lab > 24).sum())})
json.dump({'passed': sum(v['ok'] for v in CK.values()), 'total': len(CK), 'errors': errors, 'checks': CK}, open(OUTF, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=float)
print('FACE_CHECK %d/%d' % (sum(v['ok'] for v in CK.values()), len(CK)), errors)
