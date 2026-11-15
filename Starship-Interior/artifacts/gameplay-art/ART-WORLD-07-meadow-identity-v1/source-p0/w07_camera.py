# ART-WORLD-07 proposal-p0 (Claude, MAIN530): the one engineering camera to capture, since GreenhouseA is outside every historical native frame
# (w07_visibility.py). Search the default exterior orbit around the docked ship (the MAIN262 final arrival frame: ship site (0, 0.22, 0), look-at
# ship + 1 m, boom 31 m = the recorded boomCm, UE horizontal FOV 52, 1280 x 720) over yaw x elevation; score = visible GreenhouseA pixels after the
# z-buffer against every other W02 meadow unit (installed core and the C03 hull not modelled). Output: the best orbit direction in UE terms for the
# WayfarerCharacter orbit (Direction = (cos yaw cos el, sin yaw cos el, sin el), UE yaw from +X) plus its visible pixels. Read-only.
# Usage: python w07_camera.py <out dir>
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
OUT = sys.argv[1]; sys.argv = [sys.argv[0], os.path.join(OUT, '_vis_tmp')]
import w07_visibility as V                                                                    # reuses the contract / SHA checks, loaders and z-buffer
SHIP = np.array([0.0, 0.22, 0.0]); LOOK = SHIP + [0, 0, 1.0]; BOOM = 31.0
def site_dir(yaw_ue, el):
    d_ue = np.array([math.cos(yaw_ue) * math.cos(el), math.sin(yaw_ue) * math.cos(el), math.sin(el)]); return np.array([d_ue[1], d_ue[0], d_ue[2]])     # UE (x, y, z) -> site (y, x, z)
rows = []
for yd in range(0, 360, 15):
    for ed in (-30, -20, -10, 0, 10, 20, 30):
        eye = LOOK + BOOM * site_dir(math.radians(yd), math.radians(ed)); q = V.quick(eye, LOOK); rows.append((q[0], yd, ed, q[1], eye))
rows.sort(key=lambda r: -r[0]); top = []
for frac, yd, ed, ang, eye in rows[:3]:
    if frac <= 0: break
    top.append({'orbitYawUEDeg': yd, 'elevationDeg': ed, 'eyeSiteM': np.round(eye, 2).tolist(), 'eyeUEcm': np.round([eye[1] * 100, eye[0] * 100, eye[2] * 100], 1).tolist(), 'targetVerticesInFrame': round(frac, 3), 'centreOffAxisDeg': ang, 'visiblePixels720p': V.full(eye, LOOK)})
best = max(top, key=lambda t: sum(t['visiblePixels720p'].values())) if top else None
RES = {'search': 'berth orbit, boom 31 m, yaw 0-345 step 15 (UE, from +X), elevation -30..30 step 10, look-at ship + 1 m, FOV 52', 'directionsWithTargetInFrame': int(sum(r[0] > 0 for r in rows)), 'of': len(rows), 'top3': top, 'recommended': best,
       'limits': ['C03 hull and the installed station core are not occluders here', 'orbit collision / clamp at these directions not checked (engineering)', 'site frame = the MAIN262 native record; current station placement must be confirmed in the capture']}
os.makedirs(OUT, exist_ok=True); json.dump(RES, open(os.path.join(OUT, 'camera.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('IN FRAME', RES['directionsWithTargetInFrame'], '/', RES['of']); print(json.dumps(top, ensure_ascii=False)[:1500])
