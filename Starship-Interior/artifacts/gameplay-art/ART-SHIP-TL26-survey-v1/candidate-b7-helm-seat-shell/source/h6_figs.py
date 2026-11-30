# TL26 helm seat study (Claude): figures of the two preview versions. At r2-helm-walk-in (720p, geometry): pixels of the seat, of its parts, and what shows through the old silhouette;
# over the swivel 0..80 degrees: nearest distance of the seat to the fixed ship (console, pedestal, hull) and crossings. Usage: python h6_figs.py <inspection-plan.json> <old pieces.npz> <A pieces.npz> <B pieces.npz> <out json>
import sys, os, json, math, collections
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2_kit as K
import w1_view as V
PL, NO, NA, NB, OUT = sys.argv[1:6]; sh = {s['name']: s for s in json.load(open(PL, encoding='utf-8'))['shots']}['r2-helm-walk-in']; xf = {p: np.vstack([np.array(m, float).reshape(3, 4), [0, 0, 0, 1]]) for p, m in sh['transforms'].items()}
cam = V.Cam(sh['eye'], sh['target'], sh['hfov'], 1280, 720); PT = 'SM_TL26_HelmSeat'; R = {}; SIL = None
def rot(deg): return K.rot_about(np.array([1010.0, -230.0, 0.0]), [0, 0, 1], deg)
for tag, npz in (('old', NO), ('A', NA), ('B', NB)):
    S = K.Pieces(npz); T, O = S.tris(~np.isin(S.part, ['SM_TL26_Glass']), xf); ib = V.raster(cam, T, O)[0]; seat = np.isin(ib, np.flatnonzero(S.part == PT))
    by = collections.Counter(str(S.piece[i]) for i in ib[seat]); r = {'seatPixels': int(seat.sum()), 'byPiece': dict(by.most_common(14))}
    if tag == 'old': SIL = seat.copy()
    else:
        thr = SIL & ~seat; r['oldSilhouetteNowShowingWhatIsBehind'] = int(thr.sum()); r['whatShowsThere'] = dict(collections.Counter(str(S.part[i]).replace('SM_TL26_', '') + '/' + str(S.piece[i]) for i in ib[thr] if i >= 0).most_common(5))
    TS = S.tris(S.part == PT)[0]; FX = S.tris((S.part != PT) & ~np.isin(S.part, ['SM_TL26_Glass', 'SM_TL26_DoorHelm', 'SM_TL26_DoorDuty', 'SM_TL26_BoardingRamp', 'SM_TL26_BoardingRampLower', 'SM_TL26_ServiceDoor']))[0]
    lo, hi = TS.reshape(-1, 3).min(0) - 60, TS.reshape(-1, 3).max(0) + 60; FX = FX[(FX.max(1) >= lo).all(1) & (FX.min(1) <= hi).all(1)]; sw = []
    for deg in np.linspace(0, 80, 9):
        Tq = K.xform(TS, rot(deg)); sw.append({'deg': round(float(deg), 1), 'crossings': int(K.crossings(Tq, FX)), 'nearestCm': round(float(K.tri_dist(Tq, FX)), 2)})
    r['swivel'] = sw; R[tag] = r; print(tag, r['seatPixels'], r.get('oldSilhouetteNowShowingWhatIsBehind'), [(s['deg'], s['crossings'], s['nearestCm']) for s in sw], flush=True)
json.dump(R, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
