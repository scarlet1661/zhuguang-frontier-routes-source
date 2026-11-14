# ART-WORLD-06 candidate-hall-material-p0 (Claude, MAIN498): the one new 1024 BC + ORM set, T_W06I_Hall_BC / T_W06I_Hall_ORM.
# Why new: the frozen T_W06_Industrial atlas is a unique unwrap of the exterior hulls (no tileable region), so on a 22 x 27 m floor and 20 m walls
# it can only give one flat colour per class - which the installed WORLD-05 greys already give. A tileable sheet adds the panel / plate scale.
# Content: one neutral, tileable 2 x 2 plate module. Seams at u, v = 0 and 0.5 (10 px dark core, 3 px soft edge, 16 px AO falloff), two plate
# tones 3 % apart on the diagonal. Grey only: colour comes from the private instance Tint, so floor and walls share the set. No text, wear, grime,
# stripes, buttons or emission; metallic empty; no normal map (instances use the engine FlatNormal). Usage: python h0_tex.py <work dir>
import sys, os
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import h0_common as C
W = sys.argv[1]; os.makedirs(os.path.join(W, 'textures'), exist_ok=True); R = C.TEXRES; H = R // 2
c = np.arange(R) + 0.5; d1 = np.abs(((c + H / 2) % H) - H / 2)                       # distance (px) to the nearest seam line at 0 / 512, wrapped
DX, DY = np.meshgrid(d1, d1); D = np.minimum(DX, DY)
CORE, SOFT, AOF = 5.0, 3.0, 16.0
seam = np.clip((CORE + SOFT - D) / SOFT, 0, 1)                                           # 1 inside the core, linear ramp over the soft edge
ao = 1 - 0.06 * np.clip((AOF - (D - CORE)) / AOF, 0, 1) * (D >= CORE)                    # shallow falloff beside the groove
px, py = np.meshgrid((c // H).astype(int), (c // H).astype(int)); tone = np.where((px + py) % 2 == 0, 1.0, 0.97)
BASE = 210.0; SEAMV = 0.45
v = BASE * tone * ao * (1 - seam) + BASE * SEAMV * seam                              # groove core has one value whatever the plate tone
BC = np.repeat(np.clip(np.round(v), 0, 255)[..., None], 3, 2).astype(np.uint8)
AOc = 255 * (ao * (1 - seam * 0.42)); RO = 255 * (0.80 + seam * 0.12); ORM = np.stack([AOc, RO, np.zeros_like(RO)], -1); ORM = np.clip(np.round(ORM), 0, 255).astype(np.uint8)
for k, img in (('BC', BC), ('ORM', ORM)): Image.fromarray(img, 'RGB').save(os.path.join(W, 'textures', 'T_W06I_Hall_%s.png' % k), optimize=False)
def tile_ok(a):
    a = a.astype(int); return int(max(np.abs(a[:, 0] - a[:, -1]).max(), np.abs(a[0] - a[-1]).max()))            # symmetric seam: edge columns match
rep = {'T_W06I_Hall_BC': {'file': 'textures/T_W06I_Hall_BC.png', 'size': R, 'sRGB': True, 'compression': 'Default (BC1)', 'sha256': C.sha(os.path.join(W, 'textures', 'T_W06I_Hall_BC.png')),
                          'plateSrgb255': [BASE, round(BASE * 0.97, 1)], 'seamCoreSrgb255': round(BASE * SEAMV, 1), 'edgeMismatch255': tile_ok(BC)},
       'T_W06I_Hall_ORM': {'file': 'textures/T_W06I_Hall_ORM.png', 'size': R, 'sRGB': False, 'compression': 'Masks (BC1, no sRGB)', 'sha256': C.sha(os.path.join(W, 'textures', 'T_W06I_Hall_ORM.png')),
                           'roughnessPlate': 0.80, 'roughnessSeam': 0.92, 'metallic': 0, 'aoSeam': round(float(AOc.min()) / 255, 3), 'edgeMismatch255': tile_ok(ORM)},
       'module': 'tile = 2 x 2 plates; seams at u, v = 0 and 0.5; core %d px + %d px soft edge' % (2 * CORE, SOFT), 'normalMap': 'none (engine /Engine/EngineMaterials/FlatNormal)', 'emission': 'none'}
C.jd(rep, os.path.join(W, 'textures', 'textures.json')); print('H0_TEX', {k: (v['sha256'][:12], v['edgeMismatch255']) for k, v in rep.items() if isinstance(v, dict)})
