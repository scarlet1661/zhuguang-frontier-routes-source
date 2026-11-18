# ART-WORLD-14 candidate-cavern-station-p0 (Claude, MAIN613): site check of the candidate rock against the installed site, on the MESH
# (data/mesh.npz) with Blender's BVH. Site metres; the handedness is irrelevant for these tests, so site axes are used as they are.
#   keepClear   approach band, pad box, runtime pad: triangles of the rock that touch each box, box corners / centre inside the rock
#   rows        every belt_mine row with a source: rock triangles touching the row mesh, share of the row's vertices inside the rock and how deep
#   seating     pad base undersides, deck undersides, the old cut-face block: rock height directly under / over each underside vertex
#   northDrift  the engineering cutter volume is free of the candidate rock
#   oldRocks    rows 005 - 007 and 013 - 019: inside the rock, in the cavern air, in the drift cutter, in the flight band
#   cameras     the reference eyes are outside the rock; the near eye sees the berth centre
#   sun         which key points the fixed source sun reaches through the rock (for the lighting backup)
# Usage: run_bl.ps1 -Script g1_check_bl.py -ScriptArgs "<work dir>|<out json>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; WORK, OUTJ = A[:2]; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from g1_scene import *
Z = np.load(os.path.join(WORK, 'data', 'mesh.npz'), allow_pickle=True); RV, RT = Z['v'], Z['tri']; ROCK = BVHTree.FromPolygons([tuple(map(float, v)) for v in RV], [tuple(map(int, t)) for t in RT], epsilon=0.0)
DIRS = [Vector(d).normalized() for d in ((0.3137, 0.4721, 0.8239), (-0.6412, 0.2219, 0.7346), (0.1731, -0.8127, -0.5564), (0.7719, -0.1193, 0.6244), (-0.2671, -0.5318, 0.8036))]
def inside_tree(tr, p):                                         # ray parity, majority of five directions (a ray can graze an edge)
    votes = 0
    for dv in DIRS:
        o = Vector(p); n = 0
        for _ in range(64):
            hit = tr.ray_cast(o, dv)
            if hit[0] is None: break
            n += 1; o = hit[0] + dv * 1e-4
        votes += n % 2
    return votes >= 3
def inside(p): return inside_tree(ROCK, p)
def tree(tris): V = tris.reshape(-1, 3); return BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))], epsilon=0.0)
def boxtris(lo, hi):
    V = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; return np.array([[V[a], V[b], V[c]] for q in Q for a, b, c in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))])
def depth_in(p): loc, nrm, idx, dist = ROCK.find_nearest(Vector(p)); return float(dist)
REP = {'task': 'MAIN613', 'mesh': {'triangles': int(len(RT)), 'vertices': int(len(RV))}, 'unit': 'metres, site frame'}
# ---- keep clear
kc = {}
for k, (lo, hi) in KEEP.items():
    lo2 = np.maximum(lo, RV.min(0) - 5.0); hi2 = np.minimum(hi, RV.max(0) + 5.0); pairs = ROCK.overlap(tree(boxtris(lo2, hi2))); g = np.stack(np.meshgrid(np.linspace(lo2[0], hi2[0], 41), np.linspace(lo2[1], hi2[1], 7), np.linspace(lo2[2], hi2[2], 5), indexing='ij'), -1).reshape(-1, 3)
    flag = [p.round(2).tolist() for p in g if inside(p)]
    kc[k] = {'boxM': [lo.tolist(), hi.tolist()], 'rockTrianglesTouchingTheBox': len({a for a, b in pairs}), 'samplePointsInsideRock': len(flag), 'thosePointsM': flag, 'samplePoints': int(len(g)), 'rockBelowTheBoxFloorAtBerthM': None}
    xs = np.linspace(max(lo[0], -200), min(hi[0], 200), 21); ys = np.linspace(lo[1], hi[1], 7); gaps = []
    for x in xs:
        for y in ys:
            h = ROCK.ray_cast(Vector((x, y, lo[2] + 0.01)), Vector((0, 0, -1)))
            if h[0] is not None: gaps.append(lo[2] - h[0].z)
    kc[k]['rockBelowTheBoxFloorAtBerthM'] = [round(min(gaps), 3), round(max(gaps), 3)] if gaps else None
REP['keepClear'] = kc
# ---- rows
MESH, skipped = row_meshes(); rows = {}
for rid, (T, MI, UV, name) in MESH.items():
    pairs = ROCK.overlap(tree(T)); V = np.unique(T.reshape(-1, 3).round(4), axis=0); ins = np.array([inside(p) for p in V]); d = [depth_in(p) for p in V[ins]]
    rows[rid] = {'asset': name, 'rockTrianglesTouching': len({a for a, b in pairs}), 'rowTrianglesTouching': len({b for a, b in pairs}), 'rowVertices': int(len(V)), 'rowVerticesInsideRock': int(ins.sum()), 'deepestRowVertexInRockM': round(max(d), 3) if d else 0.0,
                 'boxOfTheRowMeshM': [V.min(0).round(2).tolist(), V.max(0).round(2).tolist()], 'deepestVertexM': V[ins][int(np.argmax(d))].round(2).tolist() if d else None}
REP['rows'] = rows; REP['rowsWithoutASource'] = skipped
# ---- seating
def under(T, zsel):
    V = np.unique(T.reshape(-1, 3).round(4), axis=0); U = V[zsel(V)]; emb = []
    for p in U:
        h = ROCK.ray_cast(Vector((p[0], p[1], p[2] + 30.0)), Vector((0, 0, -1)))
        if h[0] is not None: emb.append(h[0].z - p[2])
    emb = np.array(emb); return {'undersideVertices': int(len(U)), 'rockTopAboveUndersideM': {'min': round(float(emb.min()), 3), 'max': round(float(emb.max()), 3), 'mean': round(float(emb.mean()), 3)}, 'verticesWithRockAtOrAboveTheUnderside': int((emb >= 0).sum()), 'verticesHangingMoreThan5cmAboveRock': int((emb < -0.05).sum())}
seat = {}
for rid in ('belt_mine/pad577/baseN', 'belt_mine/pad577/baseS'): T = MESH[rid][0]; zmin = T[..., 2].min(); seat[rid] = dict(under(T, lambda V: V[:, 2] < zmin + 0.45), note='plinth underside (the lowest 0.45 m of the base, shaped to the OLD rock top)')
for rid in ('belt_mine/008', 'belt_mine/009'): T = MESH[rid][0]; zmin = T[..., 2].min(); seat[rid] = dict(under(T, lambda V: V[:, 2] < zmin + 0.01), note='deck underside')
T = MESH['belt_mine/004'][0]; zmin = T[..., 2].min(); seat['belt_mine/004'] = dict(under(T, lambda V: V[:, 2] < zmin + 0.05), note='old cut-face block underside')
for rid in ('belt_mine/010', 'belt_mine/011', 'belt_mine/012', 'belt_mine/000', 'belt_mine/002', 'belt_mine/reuse00', 'belt_mine/reuse02'):
    T = MESH[rid][0]; zmin = T[..., 2].min(); seat[rid] = dict(under(T, lambda V: V[:, 2] < zmin + 0.05), note='lowest vertices; these rows stand on the decks, the rock is below them')
REP['seating'] = seat
# ---- old rocks
old = {}; DG = []                                               # sample points inside the engineering drift cutter (0.8 m clear of its faces)
for y in np.linspace(DRIFT['y'][0] + 1.5, DRIFT['y'][1] - 1.0, 19):
    x0, z0 = drift_frame(y)
    for u in np.linspace(1.0, DRIFT['width'] - 1.0, 7):
        for wf in (0.06, 0.35, 0.65, 0.93): DG.append([float(x0) + u, y, float(z0) + 0.8 + wf * (float(drift_top(u)) - 1.6)])
DG = np.array(DG); assert in_drift(DG).all(); dg_rock = np.array([inside(p) for p in DG])
REP['northDrift'] = {'samplePointsInTheCutter': int(len(DG)), 'insideTheCandidateRock': int(dg_rock.sum()), 'thosePointsM': DG[dg_rock].round(2).tolist(), 'note': 'the cutter volume must be free of the candidate rock; the old RockMain (007) still fills its part until engineering cuts it'}
for rid in OLD_ROCK_ROWS:
    T = MESH[rid][0]; V = np.unique(T.reshape(-1, 3).round(4), axis=0); ins = np.array([inside(p) for p in V]); air = V[~ins]; cav = void(air) if len(air) else np.zeros(0, bool); band = ((V > KEEP['approach'][0]) & (V < KEEP['approach'][1])).all(1)
    old[rid] = {'asset': MESH[rid][3], 'boxM': [V.min(0).round(1).tolist(), V.max(0).round(1).tolist()], 'vertices': int(len(V)), 'insideTheNewRock': int(ins.sum()), 'inTheCavernOrMouthAir': int(cav.sum()), 'outsideEverything': int(len(air) - cav.sum()), 'inTheFlightBand': int(band.sum()),
                'furthestIntoTheAirM': round(max([depth_in(p) for p in air[cav]] or [0.0]), 2)}
    tr = tree(T); old[rid]['driftSamplePointsInsideThisRock'] = int(sum(inside_tree(tr, p) for p in DG)); old[rid]['driftSamplePoints'] = int(len(DG))
REP['oldRocks'] = old
# ---- cameras
nb = jl(os.path.join(EV, 'Foundation574', 'native-camera-basis.json'))['views'][1]; s6 = jl(os.path.join(EV, 'Scarp610', 'scope.json'))['cameras'][0]; o6 = jl(os.path.join(EV, 'OreBin611', 'scope.json'))['camera']
eyes = {'far': np.array(nb['eyeSiteCm']) / 100.0, 'near': np.array(s6['eyeCm']) / 100.0, 'berth': np.array(o6['siteEyeCm']) / 100.0}; cams = {}
def blocked(a, b): d = Vector(b) - Vector(a); L = d.length; h = ROCK.ray_cast(Vector(a), d.normalized(), L); return h[0] is not None
for k, e in eyes.items(): cams[k] = {'eyeM': e.round(3).tolist(), 'insideRock': bool(inside(e)), 'rockBlocksTheLineToTheBerthCentre': bool(blocked(e, (0.0, 0.0, 0.0))), 'rockBlocksTheLineToTheWorkingFace': bool(blocked(e, (-108.3, 193.5, 12.0))), 'rockBlocksTheLineToBin011': bool(blocked(e, (70.0, -90.0, 15.0)))}
REP['cameras'] = cams
# ---- sun (fixed source sun of the previews)
SUN = np.array(jl(os.path.join(W14, 'candidate-material-rebuild-p0', 'reports', 'render-report.json'))['sunSite']); sv = Vector(SUN).normalized()
PTS = {'berth centre': (0, 0, -1.5), 'berth +X edge': (65, 0, -1.5), 'berth -X edge': (-65, 0, -1.5), 'berth north edge': (0, 55, -1.5), 'berth south edge': (0, -55, -1.5), 'loader gantry': (0, 72, 20), 'conveyor': (0, 95, 15), 'crusher': (0, 118, 18), 'derrick': (-35, 130, 40), 'cut-face block top': (0, 145, 20),
       'drift mouth at the deck edge': (-70, 141, 10), 'drift working face': (-108.3, 193.5, 12), 'north deck west': (-80, 100, -1.8), 'north deck east': (100, 100, -1.8), 'bin 010': (40, -90, 15), 'bin 011': (70, -90, 15), 'bin 012': (100, -90, 15), 'storage yard': (-60, -100, 20), 'south deck west': (-100, -100, -1.8),
       'beacon mast N-W': (-43, 75, 43), 'beacon mast N-E': (43, 75, 43), 'rear corridor x-200': (-200, 0, 10), 'rear exit x-300': (-300, 0, 10), 'mouth x+250': (250, 0, 10)}
sun = {}
for k, p in PTS.items(): h = ROCK.ray_cast(Vector(p) + sv * 0.05, sv, 3000.0); sun[k] = {'pointM': list(p), 'sunReachesIt': h[0] is None, 'blockedAtM': None if h[0] is None else [round(c, 1) for c in h[0]]}
gx, gy = np.meshgrid(np.arange(-68, 69, 4.0), np.arange(-58, 59, 4.0)); lit = [ROCK.ray_cast(Vector((x, y, -1.6)) + sv * 0.05, sv, 3000.0)[0] is None for x, y in zip(gx.ravel(), gy.ravel())]
REP['sun'] = {'sunSite': SUN.tolist(), 'elevationDeg': round(math.degrees(math.asin(SUN[2] / np.linalg.norm(SUN))), 1), 'azimuthDeg': round(math.degrees(math.atan2(SUN[1], SUN[0])), 1), 'points': sun, 'shareOfTheBerthTopInSun': round(float(np.mean(lit)), 3), 'note': 'rock only; shadows of equipment are not counted. One fixed direction, not the game lighting'}
# ---- the two engineering study lamps (RockStation613/work-lights/inputs.json) against the candidate surface
WLP = os.path.join(EV, 'RockStation613', 'work-lights', 'inputs.json'); lamps = {}
if os.path.exists(WLP):
    for lp in jl(WLP)['lamps']:
        m = np.array(lp['mountM'], float); e = np.array(lp['emitterM'], float); a = np.array(lp['aimM'], float); near = ROCK.find_nearest(Vector(m)); up = ROCK.ray_cast(Vector((m[0], m[1], 36.0)), Vector((0, 0, 1)), 400.0)          # the cavern roof over this spot, found from inside the flight band height
        roof = None if up[0] is None else float(up[0].z); e2 = None if roof is None else np.array([m[0], m[1], roof - 0.35])
        lamps[lp['label']] = {'mount': lp['mount'], 'studyMountM': m.round(3).tolist(), 'studyMountInsideTheCandidateRock': bool(inside(m)), 'candidateRoofOverThisSpotZM': None if roof is None else round(roof, 2), 'studyMountAboveTheCandidateRoofM': None if roof is None else round(float(m[2]) - roof, 2),
                              'nearestCandidateSurfaceToTheStudyMountM': round(float(near[3]), 2), 'emitter35cmUnderTheCandidateRoofM': None if e2 is None else e2.round(2).tolist(), 'candidateRockBlocksThatEmitterToTheStudyAim': None if e2 is None else bool(blocked(e2, a))}
    REP['engineeringStudyLamps'] = {'source': 'RockStation613/work-lights/inputs.json (' + sha(WLP)[:12] + ')', 'lamps': lamps, 'note': 'the study lamps were placed on the engineering greybox; these numbers place them against the candidate rock'}
json.dump(REP, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('G1_CHECK_DONE'); print('LAMPS', json.dumps(lamps, ensure_ascii=False))
print('KEEP', json.dumps(kc, ensure_ascii=False)); print('SEAT', json.dumps(seat, ensure_ascii=False)); print('OLD', json.dumps(old, ensure_ascii=False)); print('CAMS', json.dumps(cams, ensure_ascii=False)); print('SUNSHARE', REP['sun']['shareOfTheBerthTopInSun'], {k: v['sunReachesIt'] for k, v in sun.items()})
print('ROWS', json.dumps({k: (v['rockTrianglesTouching'], v['rowVerticesInsideRock'], v['rowVertices'], v['deepestRowVertexInRockM']) for k, v in rows.items()}))
