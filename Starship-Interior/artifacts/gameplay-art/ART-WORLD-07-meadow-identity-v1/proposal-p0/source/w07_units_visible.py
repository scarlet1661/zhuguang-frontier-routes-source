# ART-WORLD-07 proposal-p0 (Claude, MAIN530): which W02 meadow units the HISTORICAL normal frames actually show (z-buffer, 1280 x 720, FOV 52) -
# the 4 meadow keyframes, the minimum-boom frame and the final docked arrival frame. Read-only context for engineering's choice of the identity
# segment (the contract fixes GreenhouseA; this only reports what is visible). Usage: python w07_units_visible.py <out dir>
import sys, os, json, glob
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
OUT = sys.argv[1]; sys.argv = [sys.argv[0], os.path.join(OUT, '_vis_tmp')]
import w07_visibility as V
UNITS = {os.path.basename(p)[len('SM_W02_Meadow_'):-len('_LOD0.obj')]: V.obj(p) for p in sorted(glob.glob(os.path.join(V.P1, 'obj', 'SM_W02_Meadow_*_LOD0.obj')))}
def frame(eye, look):
    eye = np.asarray(eye, float); proj = V.cam(eye, look); zb = np.full((V.H, V.W), np.inf); idb = np.zeros((V.H, V.W), np.int16)
    for k, (n, T) in enumerate(UNITS.items()): V.zbuffer(proj, T, k + 1, zb, idb)
    return {n: int((idb == k + 1).sum()) for k, n in enumerate(UNITS) if (idb == k + 1).any()}
FR = [(f['id'], f['cameraSiteM'], f['lookAtSiteM']) for f in V.KF['frames'] if f['station'] == 'meadow']
mb = V.KF['minimumBoomFrames']['meadow']; FR.append(('meadow_min_boom', mb['cameraSiteM'], list(np.add(mb['shipSiteM'], [0, 0, 1]))))
st = [s for s in V.NAT['stations'] if s['id'] == 'meadow'][0]; fr = st['arrivalFrames'][-1]; c = fr['cameraSiteUEcm']; sp = fr['positionUEcm']
FR.append(('meadow_docked_final', [c[1] / 100, c[0] / 100, c[2] / 100], [sp[1] / 100, sp[0] / 100, sp[2] / 100 + 1]))
RES = {'note': 'historical native frames (2026-10-31); W02 P1 units only; installed station core and the ship not modelled', 'frames': {}}
for n, e, l in FR:
    v = frame(e, l); RES['frames'][n] = dict(sorted(v.items(), key=lambda kv: -kv[1])); print(n, list(RES['frames'][n].items())[:8])
os.makedirs(OUT, exist_ok=True); json.dump(RES, open(os.path.join(OUT, 'units-visible.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
