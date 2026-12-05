# TL26 machinery handover study (Claude): what each planned camera actually sees, BEFORE Blender (CPU z-buffer, same camera maths as the renderer; door leaf slid open).
# Pixel counts at 1280 x 720 of the things each frame is supposed to carry (support, lift parts, bearing points, stop / lug, starboard isolator handle, doorway) + a small flat preview.
# Usage: python -B mh_views.py <work dir> <shots.json> [shot names comma list] [--img]
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cf_ras import raster
WORK = sys.argv[1]; SH = json.load(open(sys.argv[2], encoding='utf-8'))['shots']; ONLY = sys.argv[3].split(',') if len(sys.argv) > 3 and not sys.argv[3].startswith('--') else None; IMG = '--img' in sys.argv
PL = json.load(open(os.path.join(WORK, 'data', 'placements.json'), encoding='utf-8')); DOOR = 'SM_TL26_DoorMachinery'; MOD = 'SM_TL26_ServiceModule'
GROUPS = {'module': lambda pt, pc: pt == MOD, 'hooks': lambda pt, pc: pt.startswith('SM_TL26_ServiceHook'), 'support': lambda pt, pc: pt.startswith('SM_TL26_PV_'), 'strips': lambda pt, pc: pc.startswith('mh_l_strip'), 'cams': lambda pt, pc: pc == 'mh_l_cam',
          'lever': lambda pt, pc: pc in ('mh_l_lever', 'mh_l_grip'), 'hinge': lambda pt, pc: pc in ('mh_a_hinge_bracket', 'mh_a_hinge_pin', 'mh_a_knuckle'), 'legs': lambda pt, pc: pc in ('mh_a_leg', 'mh_a_leg_foot'), 'wheels': lambda pt, pc: pc == 'mh_b_wheel_rnd',
          'dock': lambda pt, pc: pc in ('mh_b_cone_rnd', 'mh_b_socket', 'mh_b_keeper_bar', 'mh_b_latch', 'mh_b_pedal'), 'parkDock': lambda pt, pc: pc.startswith('mh_b_park_'), 'stopBlock': lambda pt, pc: pc == 'mq_b_stop_block', 'lug': lambda pt, pc: pc == 'mq_m_stop_lug',
          'rail': lambda pt, pc: pc == 'mq_b_rail', 'isoHandle': lambda pt, pc: pt == 'SM_TL26_IsoHandle', 'doorLeaf': lambda pt, pc: pt == DOOR}
COL = {'module': (120, 150, 190), 'hooks': (90, 110, 150), 'support': (200, 200, 205), 'strips': (240, 140, 40), 'cams': (240, 60, 40), 'lever': (240, 210, 40), 'hinge': (60, 200, 90), 'legs': (60, 170, 200), 'wheels': (60, 170, 200), 'dock': (60, 200, 90), 'parkDock': (60, 200, 90),
       'stopBlock': (200, 60, 200), 'lug': (255, 255, 255), 'rail': (150, 110, 80), 'isoHandle': (255, 230, 0), 'doorLeaf': (90, 60, 60)}
OUT = {}
for s in SH:
    if ONLY and s['name'] not in ONLY: continue
    tag = s['tags'][0]; xf = {DOOR: [[1, 0, 0, 0], [0, 1, 0, -93.0], [0, 0, 1, 0], [0, 0, 0, 1]]}
    if isinstance(s.get('xf'), str): xf.update(PL['states'][s['xf']])
    r = raster(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag), s['eye'], s['target'], s['hfov'], 1280, 720, xf=xf); FB = r['FB']; vis = FB >= 0; fpt = r['part']; fpc = r['piece']
    faces, cnt = np.unique(FB[vis], return_counts=True); res = {k: 0 for k in GROUPS}; boxes = {}; gid = np.full(len(fpt), -1)
    for gi, (g, fn) in enumerate(GROUPS.items()):
        m = np.array([fn(fpt[f], fpc[f]) for f in faces], bool); res[g] = int(cnt[m].sum()); gid[faces[m]] = gi
        if m.any():
            ys, xs = np.nonzero(np.isin(FB, faces[m])); boxes[g] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    OUT[s['name']] = {'px': {k: v for k, v in res.items() if v}, 'box': boxes}; print(s['name'], json.dumps(OUT[s['name']]['px']), json.dumps(boxes), flush=True)
    if IMG:
        from PIL import Image
        n, off, P = r['n'], r['off'], r['P']; a = P[off[:-1]]; b = P[off[:-1] + 1]; c = P[off[:-1] + 2]; N = np.cross(b - a, c - a); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); L = np.array([0.35, 0.45, 0.82]); sh = 0.35 + 0.65 * np.abs(N @ L)
        im = np.zeros(FB.shape + (3,), np.uint8); im[...] = (18, 20, 26); base = np.full((len(n), 3), 150.0); keys = list(GROUPS)
        for f in faces:
            if gid[f] >= 0: base[f] = COL[keys[gid[f]]]
        im[vis] = np.clip(base[FB[vis]] * sh[FB[vis]][:, None], 0, 255).astype(np.uint8); os.makedirs(os.path.join(WORK, 'views', 'ras'), exist_ok=True)
        Image.fromarray(im).resize((640, 360), Image.LANCZOS).save(os.path.join(WORK, 'views', 'ras', 'ras_%s.png' % s['name']))
json.dump(OUT, open(os.path.join(WORK, 'data', 'views.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
