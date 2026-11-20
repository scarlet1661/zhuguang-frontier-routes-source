# Yard crane reach (Claude): clearances of the chosen move that the sweep leaves implicit - side clearance of the load column during the two vertical
# moves with the supporting part excluded, and the vertical gap of the hoisted load over the x -68 crossbeam / column tops where the hook crosses them.
# Usage: blender -b -P c1_clear_bl.py -- <MAIN701 src> <tr dir>
import sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; SRC, TR = A[:2]; sys.dont_write_bytecode = True; sys.path.insert(0, SRC); import c0_common as C
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MV = json.load(open(os.path.join(TR, 'move.json'))); SW = json.load(open(os.path.join(TR, 'sweep.json'))); PRM = SW['params']
Y = C.Yard(); S = np.load(os.path.join(C.EV, 'Mouth620', 'bench', 'site.npz'))
mk = lambda T: BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
L = PRM['load']; out = {}
def column(xy, z0, z1):
    pts = []
    for z in np.arange(z0, z1, 0.5):
        for dx in np.linspace(-L[0] / 2, L[0] / 2, 5):
            for dy in np.linspace(-L[1] / 2, L[1] / 2, 5):
                if abs(dx) == L[0] / 2 or abs(dy) == L[1] / 2: pts.append([xy[0] + dx, xy[1] + dy, z])
    return np.array(pts)
top = MV['hoisted']['loadBottomZ']
# place: W1 top-tier box (yard faces 108-119) supports; everything else in the yard + rows
keep = np.setdiff1d(np.setdiff1d(np.arange(len(Y.P)), np.arange(108, 120)), np.arange(444, 504))
B = mk(np.concatenate([Y.P[keep]] + [S[k].astype(float) for k in S.keys() if k not in ('reuse02', 'foundation574/rock00')])); best = (1e9, None)
for p in column(MV['place']['hookXY'], MV['place']['surfaceZ'] + 0.0, top + L[2]):
    h = B.find_nearest(Vector(p), 60.0)
    if h[0] is not None and h[3] < best[0]: best = (h[3], np.array(h[0]).round(2).tolist())
out['placeSideClearM'] = {'m': round(best[0], 3), 'nearestPoint': best[1], 'excluded': 'W1 top-tier box (faces 108-119)'}
# pick: deck 008 supports; yard (no crane) + other rows except 008
keep2 = np.setdiff1d(np.arange(len(Y.P)), np.arange(444, 504))
B2 = mk(np.concatenate([Y.P[keep2]] + [S[k].astype(float) for k in S.keys() if k not in ('reuse02', 'foundation574/rock00', '008')])); best = (1e9, None)
for p in column(MV['pick']['hookXY'], MV['pick']['surfaceZ'], top + L[2]):
    h = B2.find_nearest(Vector(p), 80.0)
    if h[0] is not None and h[3] < best[0]: best = (h[3], np.array(h[0]).round(2).tolist())
out['pickSideClearM'] = {'m': round(best[0], 3), 'nearestPoint': best[1], 'excluded': 'deck 008 (the surface it stands on)'}
# crossing of the x -68 crossbeam (faces 60-71, top 37.45) by the hook circle
c0 = np.array([-32.0, -71.0]); R = 58.0; y = -71.0 - math.sqrt(R * R - 36.0 ** 2); azc = math.degrees(math.atan2(y + 71.0, -36.0))
out['crossbeamWestCrossing'] = {'hookXY': [-68.0, round(y, 3)], 'az': round(azc, 2), 'beamTopZ': 37.45, 'loadBottomZ': top, 'verticalClearM': round(top - 37.45, 2)}
y2 = -71.0 - R; out['crossbeamEastCrossing'] = {'hookXY': [-32.0, round(y2, 3)], 'az': -90.0, 'note': 'not used: the boom heel grazes this beam for az -97.5 .. -78 (sweep)'}
# boom over the x -68 crossbeam: boom underside height where the boom axis passes x = -68 at the place azimuth range
out['note'] = 'boom-to-scene clearance over the whole slew is in move.json slewMinClearM'
json.dump(out, open(os.path.join(TR, 'clear.json'), 'w'), indent=1); print('CLEAR_OK', json.dumps(out))
