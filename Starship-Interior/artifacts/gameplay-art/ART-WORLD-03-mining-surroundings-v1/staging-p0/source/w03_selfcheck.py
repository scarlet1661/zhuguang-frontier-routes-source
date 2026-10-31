# ART-WORLD-03 P0 (Claude): self-check of the work dir (w03_verify) + the plan raster used by the diagnostic map. Read-only on inputs;
# writes data/selfcheck.json, data/plan_raster.npz and diagnostic/plan_preview.png in the work dir. Exit 1 on any failed check.
# Usage: python w03_selfcheck.py <source dir> <游戏 root> <work dir>
import sys, os, json, time
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w03_kit as K, w03_verify as VF
t0 = time.time(); B, U = VF.load(WORK); G = K.Ground(ROOT); res = {}
res['watertightTerrain'] = VF.watertight(U)
res['terrainFacesUp'] = VF.upward(U)
res['ueDegenerate'] = VF.ue_degenerate(U)
res['preservedZonesAtGG'] = VF.preserved_flat(U, G)
S = VF.Surface(U, cell=1.0)
res['paintAboveTerrain'] = VF.paint_above(U, S)
res['keepouts'] = VF.keepout_hits(U, K.keepouts(ROOT))
tri = {g: sum(u['rec']['triangles'] for u in U.values() if u['rec']['group'] == g) for g in ('nearTerrain', 'farTerrain', 'paint', 'refs')}
res['budgets'] = (tri['nearTerrain'] <= 60000 and tri['farTerrain'] <= 40000, tri)
ok = all(v[0] for v in res.values())
for k, (a, d) in res.items():
    print('%-20s %s %s' % (k, 'OK ' if a else 'FAIL', json.dumps(d, default=str)[:300]), flush=True)
json.dump({k: {'ok': bool(a), 'detail': d} for k, (a, d) in res.items()}, open(os.path.join(WORK, 'data', 'selfcheck.json'), 'w', encoding='utf-8'), indent=1, default=str)
# plan raster (2 m) of the near area with paint and refs on top, for the diagnostic map
P2 = VF.Surface(U, cell=2.0, groups=('nearTerrain',)); Pp = VF.Surface(U, cell=2.0, groups=('paint',)); Pr = VF.Surface(U, cell=2.0, groups=('refs',))
np.savez_compressed(os.path.join(WORK, 'data', 'plan_raster.npz'), z=P2.z, slot=P2.slot.astype(str), pz=Pp.z, pslot=Pp.slot.astype(str), rz=Pr.z, cell=2.0, half=K.NEAR)
from PIL import Image
sun, _ = K.sun_dir(ROOT); z = P2.z.copy(); gy, gx = np.gradient(np.nan_to_num(z, nan=K.GG), 2.0); nrm = np.dstack([-gx, -gy, np.ones_like(z)]); nrm /= np.linalg.norm(nrm, axis=2)[..., None]
lam = np.clip(nrm @ sun, 0, None); col = {'MI_W01_MoonRegolith': (132, 118, 98), 'MI_W01_MinePitRock': (96, 84, 76), 'MI_AGP005B_VHaulRoad': (160, 136, 104),
                                           'MI_AGP005B_VGravel': (112, 108, 100), 'MI_AGP005B_VPond': (70, 88, 92)}
img = np.zeros(z.shape + (3,))
for s, c in col.items():
    img[P2.slot == s] = c
m = np.isfinite(Pp.z); img[m] = [[{'MI_AGP005B_VHaulRoad': (186, 160, 120), 'MI_AGP005B_VGravel': (128, 124, 116), 'MI_AGP005B_VPond': (60, 96, 104)}.get(s, (255, 0, 255)) for s in Pp.slot[m]]][0]
lam = np.where(m, 0.75, lam); img = img * (0.25 + 1.6 * lam)[..., None]
img[np.isfinite(Pr.z)] = (230, 200, 40)
os.makedirs(os.path.join(WORK, 'diagnostic'), exist_ok=True)
Image.fromarray(np.clip(img[::-1], 0, 255).astype(np.uint8)).save(os.path.join(WORK, 'diagnostic', 'plan_preview.png'))
print('W03_SELFCHECK', 'OK' if ok else 'FAILED', '%.0f s' % (time.time() - t0), flush=True)
sys.exit(0 if ok else 1)
