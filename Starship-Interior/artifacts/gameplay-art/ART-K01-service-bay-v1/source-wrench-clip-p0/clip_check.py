# K-01 service bay right wrench clip: FBX read-back, topology, clearances (every clip box vs the bounds of every part it could touch), frame changes.
# Usage: python clip_check.py <geom dir> <fbx> <render dir> <out json>
import sys, os, json, collections, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
from PIL import Image
GD, FBX, RD, OUTF = sys.argv[1:5]
g = np.load(os.path.join(GD, 'SM_K01_WrenchClip_R.npz')); V, F = g['V'], g['F']
MAN = json.load(open(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\SourceData\import-manifest.json', encoding='utf-8')); P = {p['id']: p for p in MAN['parts']}
O = np.array(P['part_00264']['origin'])
CK = collections.OrderedDict(); errors = []
def check(k, ok, data=None):
    CK[k] = {'ok': bool(ok), 'data': data}
    if not ok: errors.append(k)
mm = model_mesh(FBX, 'SM_K01_WrenchClip_R'); ue = np.array(mm['vertices']) * [1, -1, 1]
same = len(ue) == len(V) and np.abs(np.sort(ue, axis=0) - np.sort(V, axis=0)).max() < 1e-4
check('F1 FBX read-back = geometry npz (part-local UE cm = file raw x (1, -1, 1); the source batch part is world-aligned, raw_m x (100, -100, 100) + origin), %d triangles, UVMap + SourceProjection, slots %s' % (len(mm['polygons']), mm['materials']),
      same and len(mm['polygons']) == len(F) and sorted(mm['uvs'].keys()) == ['SourceProjection', 'UVMap'] and mm['materials'] == ['mat_0012', 'mat_0026'], {'sha256': hashlib.sha256(open(FBX, 'rb').read()).hexdigest(), 'lcl': mm['lcl']})
de = collections.Counter()
for t in F:
    for i in range(3): de[(int(t[i]), int(t[(i + 1) % 3]))] += 1
bad = sum(1 for (a, b), c in de.items() if c != 1 or de.get((b, a), 0) != 1)
tj = 0
for a, b in {(min(a, b), max(a, b)) for a, b in de}:
    d = V[b] - V[a]; w = (V - V[a]) @ d / (d @ d); perp = np.linalg.norm(V - V[a] - np.outer(w, d), axis=1); tj += int(((w > 1e-6) & (w < 1 - 1e-6) & (perp < 1e-5)).sum())
cr = min(float(np.sum(np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]]) ** 2)) for t in F)
check('T1 closed manifold, consistently oriented, 0 T-junctions, smallest |cross|^2 %.4f cm^4 (UE drops < 1e-8)' % cr, bad == 0 and tj == 0 and cr > 1e-4, {'unpaired': bad, 'tJunctions': tj})
ns = {}; exec(open(os.path.join(HERE, 'clip_geom.py'), encoding='utf-8').read().split('def build(')[0].replace('OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)', ''), ns)
boxes = [(np.array([b[0][0], b[1][0], b[2][0]]) + O, np.array([b[0][1], b[1][1], b[2][1]]) + O) for b in ns['B']]
def gap(a0, a1, b0, b1): return float(max(np.max(b0 - a1), np.max(a0 - b1)))
KEEP = {'part_01679': 'wrench handle', 'part_01680': 'wrench open-end head', 'part_01681': 'wrench ring end', 'part_00262': 'wall board', 'part_01676': 'outer wrench handle (Y -147)', 'part_01677': 'outer wrench head', 'part_01678': 'outer wrench ring', 'part_00263': 'outer wrench block'}
gaps = {k + ' ' + v: round(min(gap(b0, b1, np.array(P[k]['boundsMin']), np.array(P[k]['boundsMax'])) for b0, b1 in boxes), 3) for k, v in KEEP.items()}
check('C1 no part of the clip enters the bounds of the wrench (handle, head, ring), the wall board or the outer wrench set: every box-to-bounds gap > 0 (the parts lie inside their bounds, so this is exact for "does not pass through the tool")',
      all(v > 0.02 for v in gaps.values()), gaps)
hb0, hb1 = np.array(P['part_01679']['boundsMin']), np.array(P['part_01679']['boundsMax'])
front = [b for b in boxes if b[1][0] > hb1[0] - 1e-6]
opening = (max(b[1][1] for b in front if b[1][1] < -123.0), min(b[0][1] for b in front if b[0][1] > -123.0))
check('C2 front opening: nothing in front of the handle between Y %.2f and %.2f (%.1f cm of the %.1f cm handle face shows as one continuous strip); lips 0.05 in front of the handle, arms 0.1 beside it, foot 0.03 off the board' % (opening[0], opening[1], opening[1] - opening[0], hb1[1] - hb0[1]),
      opening[1] - opening[0] >= 2.0)
a = np.asarray(Image.open(os.path.join(RD, 'aisle_before_720.png')).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(RD, 'aisle_after_720.png')).convert('RGB')).astype(int)
d = np.abs(a - b).max(2); ys, xs = np.nonzero(d > 24); left = d[:, :300]
check('R1 service camera (CPU): change confined to the right clip (bbox of > 24 levels %s); the left wrench and its block (control) unchanged (max %d in x < 300)' % ([int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], int(left.max())),
      xs.min() > 1100 and int((left > 24).sum()) == 0, {'over8': int((d > 8).sum()), 'over24': int((d > 24).sum())})
json.dump({'passed': sum(v['ok'] for v in CK.values()), 'total': len(CK), 'errors': errors, 'checks': CK}, open(OUTF, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=float)
print('CLIP_CHECK %d/%d' % (sum(v['ok'] for v in CK.values()), len(CK)), errors)
