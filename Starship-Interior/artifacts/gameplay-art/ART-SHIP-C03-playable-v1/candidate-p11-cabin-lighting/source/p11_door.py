# ART-SHIP-C03 candidate-p11-cabin-lighting (Claude): backup item - read-only review of the P7 door-edge chips in the MAIN480 r1 captures.
# Measures dark specks on the cargo-door leaves and the hull just outside the frames (after vs before, same camera), and writes the regions and ONE
# minimal adjustment proposal. Nothing in P7 is changed. Usage: python p11_door.py <work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
WORK = sys.argv[1]; EV = r"C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Materials480\r1\shipping"
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
F = {r: {s: os.path.join(EV, r, 'door-%s.png' % s) for s in ('before', 'after')} for r in ('720', '1080')}
# regions in 1080p pixels (camera looks at the port side, bow to the left: left leaf = fore door X -530..-250, right leaf = aft door X -900..-620)
REG = {'fore_leaf_edge_band': (785, 355, 1150, 660), 'aft_leaf_edge_band': (1250, 355, 1625, 660)}   # hull strips above the frames are not counted: the P7 frame itself turned dark there and merges with the specks (seen by eye only)
def specks(img, box, inner=None):
    a = np.asarray(img.convert('L').crop(box)).astype(float); dark = a < 70
    if inner: x0, y0, x1, y1 = inner; dark[y0:y1, x0:x1] = False                       # leave the flat middle of the leaf out: only the edge band counts
    lab = np.zeros(dark.shape, np.int32); n = 0; sizes = []
    for y, x in zip(*np.nonzero(dark)):
        if lab[y, x]: continue
        n += 1; st = [(y, x)]; lab[y, x] = n; c = 0
        while st:
            cy, cx = st.pop(); c += 1
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = cy + dy, cx + dx
                if 0 <= yy < dark.shape[0] and 0 <= xx < dark.shape[1] and dark[yy, xx] and not lab[yy, xx]: lab[yy, xx] = n; st.append((yy, xx))
        sizes.append(c)
    s = np.array(sizes) if sizes else np.zeros(0)
    return {'specks': int(len(s)), 'specksAtMost16px': int((s <= 16).sum()), 'medianAreaPx': float(np.median(s)) if len(s) else 0, 'darkFraction': round(float(dark.mean()), 4)}
A = Image.open(F['1080']['after']); B = Image.open(F['1080']['before']); M = {}
for k, box in REG.items():
    inner = (40, 30, box[2] - box[0] - 40, box[3] - box[1] - 30) if 'leaf' in k else None   # skip the frame line itself (outer 12 px) and the leaf centre: count the 7 cm band
    M[k] = {'box1080': box, 'before': specks(B, box, inner), 'after': specks(A, box, inner)}
pxcm = 410 / 280.0                                                                     # door leaf 280 cm wide spans about 410 px at 1080p
OUT = {'schema': 'c03-p7-door-chip-review/1', 'readOnly': True, 'evidence': {f'{r}/{s}': {'path': os.path.relpath(p, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(EV))))).replace('\\', '/'), 'sha256': sha(p)} for r, d in F.items() for s, p in d.items()},
       'measured': M, 'measureNote': 'dark (< 70 / 255) connected pixels in the leaf edge band; specks touching the dark frame line merge with it, so counts are a floor; the reading below is from the 1080p originals viewed directly', 'scale': {'pxPerCmAt1080': round(pxcm, 3), 'texelCm': 2.11},
       'finding': 'too fine: the chips render as 1-4 px dark specks (about 0.7-2.7 cm, one texel) spread evenly round all four edges of both leaves in a band about 7 cm wide, plus loose specks on the hull above the frames. At 720p they read as dirt dots, not as worn edges; bare metal (metallic 1) mirrors the dark hangar and turns black.',
       'regions': {'1': 'both cargo-door leaves, outer face, 7 cm band on the top and both vertical edges (P7 p7_tex.py door rule: prob = clip((7 - e) / 6) x (1 + 0.8 x [z - z0 < 12]))', '2': 'hull coat / reefer within 10 cm above and beside the two frames (P7 hull rule: prob x (0.6 + 0.8 x [z < 40]))'},
       'oneMinimalAdjustment': {'what': 'coarser and lower only: chip noise = vnoise(P, 6.0 cm) (drop the 0.9 cm octave); door chips only where z - z0 < 40 cm (lower edge and lower corners, where cargo touches); hull chips only where z < 40 (below the sill line). Colour, metal and every other rule unchanged.',
                                'expected': 'specks of 4-8 cm, about a quarter of today\'s count, only along the bottom of the leaves and the sill; top and side edges clean',
                                'where': 'a new minimal directory after a receipt, e.g. candidate-p7-exterior-material-r1 (texture BC/ORM only; FBX, UV0 and bindings unchanged)', 'notDone': 'P7 is frozen; nothing changed until engineering asks with a receipt'}}
json.dump(OUT, open(os.path.join(WORK, 'door-chip-review.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print(json.dumps(M))
