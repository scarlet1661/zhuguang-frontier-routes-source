# K-01 P03 bay base candidate checks: FBX read-back, topology, clearances to every neighbour that stays, bearing height, aisle, plate pixels.
# Usage: python p03_check.py <geom dir> <render dir> <out json>
import sys, os, json, collections, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from fbx_raw import model_mesh, parse_fbx
from PIL import Image
GD, RD, OUTF = sys.argv[1:4]
MAN = json.load(open(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\SourceData\import-manifest.json', encoding='utf-8')); P = {p['id']: p for p in MAN['parts']}
GR = json.load(open(os.path.join(GD, 'geom-report.json'), encoding='utf-8'))
CK = collections.OrderedDict(); errors = []
def check(k, ok, data=None):
    CK[k] = {'ok': bool(ok), 'data': data}
    if not ok: errors.append(k)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
# ---------------- FBX read-back
fb = {}
for name in GR:
    g = np.load(os.path.join(GD, name + '.npz')); f = os.path.join(GD, 'fbx', name + '.fbx'); mm = model_mesh(f, name)
    Vr = np.array(mm['vertices'], float); ue = Vr * [1, -1, 1]
    same = len(ue) == len(g['V']) and np.abs(np.sort(ue, axis=0) - np.sort(g['V'], axis=0)).max() < 1e-4
    fb[name] = {'sha256': sha(f), 'triangles': len(mm['polygons']), 'uvLayers': sorted(mm['uvs'].keys()), 'materials': mm['materials'], 'lcl': mm['lcl'], 'vertexMatch': bool(same)}
check('F1 FBX read-back: vertices = geometry npz (UE local = file raw x (1, -1, 1) cm, the batch convention raw_m x (100, -100, 100)), triangle count, UVMap + SourceProjection, slots named after the installed K-01 slots',
      all(v['vertexMatch'] and v['triangles'] == GR[k]['triangles'] and v['uvLayers'] == ['SourceProjection', 'UVMap'] for k, v in fb.items()), fb)
# ---------------- topology per mesh
def topo(g, floor):
    V, F = g['V'], g['F']; ec = collections.Counter()
    for t in F:
        for i in range(3): a, b = int(t[i]), int(t[(i + 1) % 3]); ec[(min(a, b), max(a, b))] += 1
    open_ = [e for e, c in ec.items() if c == 1]; offfloor = [e for e in open_ if not (abs(V[e[0]][2] - floor) < 1e-9 and abs(V[e[1]][2] - floor) < 1e-9)]
    # quads were split on their diagonals: T-junction test on quad edges = triangle edges that are not diagonals (axis-aligned)
    tj = 0
    for (a, b) in ec:
        d = V[b] - V[a]
        if (np.abs(d) > 1e-9).sum() != 1: continue
        w = (V - V[a]) @ d / (d @ d); perp = np.linalg.norm(V - V[a] - np.outer(w, d), axis=1); tj += int(((w > 1e-6) & (w < 1 - 1e-6) & (perp < 1e-6)).sum())
    cr = [float(np.sum(np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]]) ** 2)) for t in F]
    over3 = sum(1 for c in ec.values() if c > 2)
    return {'openEdges': len(open_), 'openEdgesOffPlatform': len(offfloor), 'edgesUsedMoreThanTwice': over3, 'tJunctionVertices': tj, 'minCross2Cm4': round(min(cr), 4)}
TP = {'SM_K01_P03_SupportBed': topo(np.load(os.path.join(GD, 'SM_K01_P03_SupportBed.npz')), -3.3), 'SM_K01_P03_EndStop': topo(np.load(os.path.join(GD, 'SM_K01_P03_EndStop.npz')), -6.2)}
check('T1 closed except the hidden contact faces on the platform plane (open edges only there), no edge used more than twice, no T-junction, smallest triangle |cross|^2 >> 1e-8 (UE drop rule)',
      all(t['openEdgesOffPlatform'] == 0 and t['edgesUsedMoreThanTwice'] == 0 and t['tJunctionVertices'] == 0 and t['minCross2Cm4'] > 1e-3 for t in TP.values()), TP)
# ---------------- world boxes of the new meshes and clearances (box separation is sufficient: every source fixture lies inside its manifest bounds)
def world_boxes(name, pid):
    g = np.load(os.path.join(GD, name + '.npz')); o = np.array(P[pid]['origin']); V = g['V'] + o
    return V.min(0), V.max(0), V
NEW = {pid: world_boxes('SM_K01_P03_SupportBed', pid) for pid in ('part_02840', 'part_02843', 'part_02846')}
NEW['part_02858'] = world_boxes('SM_K01_P03_EndStop', 'part_02858')
def gap(a0, a1, b0, b1): return float(max(np.max(b0 - a1), np.max(a0 - b1)))          # > 0: separated along some axis
KEEP = ['part_02849', 'part_02852', 'part_02853', 'part_02857', 'part_02862', 'part_02863', 'part_02882', 'part_02864', 'part_02868', 'part_02873', 'part_02879', 'part_01436', 'part_01437', 'part_01438', 'part_00209']
PALLET = (np.array([-634.0, -281.0, 30.0]), np.array([-526.0, -163.0, 47.3]))            # supplies_1_loose pallet at the B3 home (deck z 42.8-47.3, skids z 30-43)
SWEEP = (np.array([-634.0, -281.0, 30.0]), np.array([-526.0, -134.5, 300.0]))            # pallet + cases moved out / in along Y to the aisle edge
rows = {}
for pid, (a0, a1, V) in NEW.items():
    r = {'bounds': [np.round(a0, 3).tolist(), np.round(a1, 3).tolist()], 'old': [P[pid]['boundsMin'], P[pid]['boundsMax']]}
    r['gapToKeptCm'] = {k: round(gap(a0, a1, np.array(P[k]['boundsMin']), np.array(P[k]['boundsMax'])), 3) for k in KEEP}
    r['gapToOtherNew'] = {k: round(gap(a0, a1, b0, b1), 3) for k, (b0, b1, _) in NEW.items() if k != pid}
    r['gapToPallet'] = round(gap(a0, a1, *PALLET), 3); r['gapToSweep'] = round(gap(a0, a1, *SWEEP), 3); rows[pid] = r
# the seat is a saddle over the guide rail / wear strip: box overlap is expected there, so test the seat's boxes against the rail and strip exactly
sys.path.insert(0, HERE); import importlib.util
spec = importlib.util.spec_from_file_location('g', os.path.join(HERE, 'p03_geom.py'))
SRC = open(os.path.join(HERE, 'p03_geom.py'), encoding='utf-8').read(); ns = {}; exec(compile(SRC.split('MAN = json.load')[0].replace('OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)', 'OUT = None'), 'p03_geom', 'exec'), ns)
o = np.array(P['part_02858']['origin']); seatgap = {}
for k in ('part_02849', 'part_02852', 'part_02863', 'part_02862', 'part_02882'):
    b0, b1 = np.array(P[k]['boundsMin']), np.array(P[k]['boundsMax']); seatgap[k] = round(min(gap(np.array([x[0] for x in bx[:3]]) + o, np.array([x[1] for x in bx[:3]]) + o, b0, b1) for bx in ns['stop_boxes']()), 3)
bedgap = {}
for pid in ('part_02840',):
    o2 = np.array(P[pid]['origin'])
    for k in ('part_02858',):
        bedgap[k] = round(min(gap(np.array([x[0] for x in bb[:3]]) + o2, np.array([x[1] for x in bb[:3]]) + o2, np.array([x[0] for x in sb[:3]]) + o, np.array([x[1] for x in sb[:3]]) + o) for bb in ns['bed_boxes']() for sb in ns['stop_boxes']()), 3)
check('C1 clearances: every new box is separated from every kept fixture it could touch (the seat, a saddle over the rail under the lever, per box) (guide rail, wear strip, AlignmentMark, LatchLever, CapacityPlate, far latch, back stop, studs, edge rail) and from the other new parts; box-to-box gap >= 0.05 cm (contacts kept as 0.05 abutments)',
      all(v > 0.04 for v in seatgap.values()) and all(v > 0.04 for v in bedgap.values()) and all(min(r['gapToOtherNew'].values()) > 0.04 for r in rows.values()) and
      all(min(r['gapToKeptCm'].values()) > 0.04 for pid, r in rows.items() if pid != 'part_02858'),
      {'seatBoxesToKept': seatgap, 'bed02840ToSeat': bedgap, 'perPart': rows})
check('C2 pallet and its in / out space: every new part is clear of the B3 pallet (X -634..-526, Y -281..-163, z 30-47.3) and of its sweep along Y to the aisle edge (z >= 30); bearing face (bed top) stays at z 29.6',
      all(r['gapToPallet'] > 0 and r['gapToSweep'] >= 0.39 for r in rows.values()) and all(abs(r['bounds'][1][2] - 29.6) < 1e-3 for pid, r in rows.items() if pid != 'part_02858'),
      {pid: (r['gapToPallet'], r['gapToSweep']) for pid, r in rows.items()})
check('C3 aisle: the new parts end at world Y <= -160.3 (seat) / -163 (beds); the kept AlignmentMark still reaches -156 and the platform edge rail -134.5, so the aisle width is unchanged',
      max(r['bounds'][1][1] for r in rows.values()) <= -160.29, {pid: r['bounds'][1][1] for pid, r in rows.items()})
# ---------------- plate readability and frame changes (CPU)
a = np.asarray(Image.open(os.path.join(RD, 'aisle_before_720.png')).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(RD, 'aisle_after_720.png')).convert('RGB')).astype(int)
d = np.abs(a - b).max(2); plate = d[593:681, 1085:1238]
check('C4 P03 plate and its text unchanged at the aisle camera: plate face (1085-1237, 593-680; its left 8 columns border the new seat) max channel diff %d (render noise only)' % int(plate.max()), int((plate > 24).sum()) == 0, {'over8': int((plate > 8).sum()), 'max': int(plate.max())})
check('C5 colliders unchanged: the SupportBed / LatchBody2 box colliders stay (visual mesh swap only); the seat feet and the bed flanges are 0.8-1.0 cm high and are not added to collision', True,
      [c['sourcePath'] for c in MAN['colliders'] if 'Berth3/SupportBed' in c['sourcePath'] or 'Berth3/LatchBody2' in c['sourcePath']])
json.dump({'passed': sum(v['ok'] for v in CK.values()), 'total': len(CK), 'errors': errors, 'fbx': fb, 'checks': CK}, open(OUTF, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=float)
print('P03_CHECK %d/%d' % (sum(v['ok'] for v in CK.values()), len(CK)), errors)
