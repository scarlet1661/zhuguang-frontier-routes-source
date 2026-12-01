# TL26 helm seat B8 formal material A (Claude): bakes -> T_TL26_HelmSeat_BC / ORM / N (PNG, 8 bit, top row first) + a UV layout sheet.
#   BC  = the preview A colour of each group (staging-p0 swatches, sRGB), modulated by the baked surface pattern: weave +-5 % on the fabric, noise +-2..3 % elsewhere
#   ORM = R ambient occlusion of the seat alone (floor 0.35), G the preview A roughness (+-0.02 with the weave on the fabric), B metallic (alloy 0.9, else 0)
#   N   = the baked tangent-space normal of the preview A bump, converted from Blender (OpenGL, +Y up) to DirectX (+Y down) for Unreal, renormalised; flat outside the islands
# Texels outside the islands (beyond the 8 px bake margin) take the value of the nearest island texel (iterative dilation), so low mips stay in colour.
# Usage: python t3_tex.py <work dir (bake/)> <t2_shots.json> <B8 pieces.npz> <out textures dir> <out views dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw
W, SH, NPZ, TEX, VIEWS = sys.argv[1:6]; os.makedirs(TEX, exist_ok=True); os.makedirs(VIEWS, exist_ok=True)
MS = json.load(open(SH, encoding='utf-8'))['matsets']['A']; GORD = ['pad', 'shell', 'arm', 'grip_band', 'metal', 'dark']
ld = lambda k: np.flipud(np.load(os.path.join(W, 'bake', k + '.npy')))                  # Blender pixel rows start at the bottom
I, H, N, AO = ld('id'), ld('height'), ld('normal'), ld('ao'); RES = I.shape[0]
cov = I[..., 3] > 0.5; gid = np.clip(np.floor(I[..., 0] * 8.0), 0, 7).astype(int); gid[~cov] = -1
assert gid.max() < len(GORD), gid.max()
MOD = {'pad': 0.10, 'shell': 0.04, 'arm': 0.06, 'grip_band': 0.06, 'metal': 0.0, 'dark': 0.0}
h = H[..., 0]; bc = np.zeros((RES, RES, 3)); rough = np.zeros((RES, RES)); metal = np.zeros((RES, RES))
for gi, g in enumerate(GORD):
    m = gid == gi; sp = MS['materials'][g]; base = np.array(sp['srgb'])
    bc[m] = base[None, :] * (1.0 + MOD[g] * (h[m, None] - 0.5)); rough[m] = sp['rough'] + (0.04 * (h[m] - 0.5) if g == 'pad' else 0.0); metal[m] = sp.get('metal', 0.0)
ao = np.clip(AO[..., 0], 0.0, 1.0); ao = 0.35 + 0.65 * ao
n = N[..., :3] * 2.0 - 1.0; n[..., 1] *= -1.0; n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
FLAT = cov & (n[..., 2] < 0.8); n[FLAT] = (0.0, 0.0, 1.0)                   # where the smooth vertex normal folds over (tight shell bead, B8 geometry) the bake is undefined: flat, so the mesh normal shades as in B8
def dilate(A, mask):                                                    # push-pull fill: masked averages down a 2x pyramid, holes filled from the next coarser level
    lv = [(A.astype(np.float32) * mask[..., None], mask.astype(np.float32))]
    while lv[-1][1].shape[0] > 1:
        s, w = lv[-1]; r = s.shape[0] // 2; lv.append((s.reshape(r, 2, r, 2, -1).sum((1, 3)), w.reshape(r, 2, r, 2).sum((1, 3))))
    s, w = lv[-1]; val = s / np.maximum(w, 1e-9)[..., None]
    for s, w in lv[-2::-1]:
        up = np.repeat(np.repeat(val, 2, 0), 2, 1); val = np.where((w > 0)[..., None], s / np.maximum(w, 1e-9)[..., None], up)
    out = np.where(mask[..., None], A, val); return out, np.ones(mask.shape, bool)
stack = np.concatenate([bc, ao[..., None], rough[..., None], metal[..., None], n], axis=2); stack, filled = dilate(stack, cov)
stack[~filled] = np.r_[MS['materials']['shell']['srgb'], 1.0, 0.62, 0.0, 0.0, 0.0, 1.0]
bc, orm, nn = stack[..., 0:3], stack[..., 3:6], stack[..., 6:9]; nn /= np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-6)
q = lambda a: np.clip(np.round(a * 255.0), 0, 255).astype(np.uint8)
OUTS = {'T_TL26_HelmSeat_BC.png': q(bc), 'T_TL26_HelmSeat_ORM.png': q(orm), 'T_TL26_HelmSeat_N.png': q(nn * 0.5 + 0.5)}
for f, a in OUTS.items(): Image.fromarray(a, 'RGB').save(os.path.join(TEX, f), optimize=True)
# UV layout sheet: islands filled by group colour, outlines dark
D = np.load(NPZ); part = D['part'].astype(str); nn_ = D['n'][part == 'SM_TL26_HelmSeat']; uv = np.load(os.path.join(W, 'bake', 'uv0.npy')); st = np.r_[0, np.cumsum(nn_)]; gidp = np.load(os.path.join(W, 'bake', 'gid.npy'))
S = 2048; img = Image.new('RGB', (S, S), (245, 245, 242)); dr = ImageDraw.Draw(img); COL = {'pad': (70, 96, 150), 'shell': (200, 196, 182), 'arm': (60, 60, 64), 'grip_band': (214, 170, 40), 'metal': (150, 156, 160), 'dark': (25, 25, 28)}
for p in range(len(nn_)):
    P = [(float(u * S), float((1.0 - v) * S)) for u, v in uv[st[p]:st[p + 1]]]; dr.polygon(P, fill=COL[GORD[gidp[p]]], outline=(40, 40, 40))
img = img.resize((1024, 1024), Image.LANCZOS); img.save(os.path.join(VIEWS, 'T3_uv_layout.png'), optimize=True)
st_ = {'resolution': RES, 'coveredFraction': round(float(cov.mean()), 4), 'filledAfterDilation': bool(filled.all()), 'groupTexels': {g: int((gid == gi).sum()) for gi, g in enumerate(GORD)},
       'bcMeanSrgb': {g: [round(float(x), 4) for x in bc[gid == gi].mean(0)] for gi, g in enumerate(GORD)}, 'aoMean': {g: round(float(orm[..., 0][gid == gi].mean()), 3) for gi, g in enumerate(GORD)},
       'normalFlattenedTexels': int(FLAT.sum()), 'normalZMin': round(float(nn[..., 2][cov].min()), 3), 'normalZMean': round(float(nn[..., 2][cov].mean()), 4)}
json.dump(st_, open(os.path.join(W, 'data', 'texture-stats.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps(st_, indent=1))
