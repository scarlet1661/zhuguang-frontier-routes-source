# MAIN675 same-exposure after frame (Claude). Each pixel of the pickup window averages 16 sub-samples: a sub-sample on the new greybox takes the
# engineering in-engine chip colour for its material at this spot (Pickup675/material/readback.json, installed light, identical exposure; base group
# z ~ -1.2 m and head group z ~ 6 m, interpolated in z), scaled by shade(n) / shade(chip normal -Y) from the key light fitted on this window's rock
# (capped 0.6..2.0); any other sub-sample keeps the real pixel. Linear averaging. Usage: python c1_composite.py <ev dir> <readback json> <real png> <out dir>
import sys, os, json
import numpy as np
from PIL import Image
EV, RB, REAL, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - 0.055)
C = np.load(os.path.join(EV, 'casts.npz'), allow_pickle=True); P = np.load(os.path.join(EV, 'parts.npz'), allow_pickle=True); MAT, ROLE = P['MAT'], P['ROLE']; X0, Y0, X1, Y1 = C['box']
RBJ = json.load(open(RB, encoding='utf-8'))['measurements']; chip = {}
for m in RBJ: chip.setdefault(m['name'], {})[m['group']] = lin(np.array(m['RGB']) / 255.0)
key = {'ochre': 'shellplain', 'dark': 'dark', 'wear': 'wear', 'metal': 'metal'}; zb, zh = -1.2, 6.0
S = np.array([0.102, 0.973, 0.208]); a_, b_ = 0.0156, 0.0714; shade = lambda n: a_ + b_ * np.maximum(0, n @ S); ref = shade(np.array([0, -1.0, 0]))
R = lin(np.asarray(Image.open(REAL).convert('RGB'), float) / 255); OUTI = R.copy(); E = None
NMa, FIa, NNa, PTa = C['NMa'], C['FIa'], C['NNa'], C['PTa']; H, W, K = NMa.shape
cam = None
roleMap = np.full((H, W), '', dtype=object); cnt = {}
for y in range(H):
    for x in range(W):
        acc = np.zeros(3); rc = {}
        for k in range(K):
            if NMa[y, x, k] == 'P675':
                f = FIa[y, x, k]; m = MAT[f]; t = np.clip((PTa[y, x, k, 2] - zb) / (zh - zb), 0, 1); col = chip[key[m]]['baseCentre'] * (1 - t) + chip[key[m]]['cuttingHeadContact'] * t
                n = NNa[y, x, k]; n = n / max(np.linalg.norm(n), 1e-9); v = PTa[y, x, k] - np.array([109.82372, -109.82372, 39.4383])
                if n @ v > 0: n = -n
                acc += col * np.clip(shade(n) / ref, 0.6, 2.0); rc[str(ROLE[f])] = rc.get(str(ROLE[f]), 0) + 1
            else: acc += R[y + Y0, x + X0]
        OUTI[y + Y0, x + X0] = acc / K
        if rc:
            r = max(rc, key=rc.get); roleMap[y, x] = r if sum(rc.values()) >= K / 2 else ''; cnt[r] = cnt.get(r, 0) + 1
Image.fromarray(np.round(np.clip(srgb(OUTI), 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'berth-wide_after_720.png'))
Image.fromarray(np.round(np.clip(srgb(R), 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'berth-wide_before_720.png'))
np.save(os.path.join(OUT, 'rolemap.npy'), roleMap.astype(str))
print(json.dumps({'pixelsWithAnyCoverByRole(dominant)': cnt, 'majorityPixelsByRole': {r: int((roleMap == r).sum()) for r in np.unique(roleMap.astype(str)) if r}}))
b = Image.open(os.path.join(OUT, 'berth-wide_before_720.png')).convert('RGB'); a = Image.open(os.path.join(OUT, 'berth-wide_after_720.png')).convert('RGB')
box = (740, 135, 870, 225); w, h = box[2] - box[0], box[3] - box[1]; Z = 5; sh = Image.new('RGB', (2 * w * Z + 20, h * Z + h + 20), (90, 90, 90))
for j, im in enumerate((b, a)): c = im.crop(box); sh.paste(c.resize((w * Z, h * Z), Image.NEAREST), (j * (w * Z + 20), 0)); sh.paste(c, (j * (w + 20), h * Z + 10))
sh.save(os.path.join(OUT, 'chk.png'))
