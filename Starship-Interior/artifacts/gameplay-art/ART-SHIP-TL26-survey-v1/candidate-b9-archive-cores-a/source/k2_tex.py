# TL26-B9 archive cores, formal version A (Claude): bakes -> T_TL26_ArchiveCore_BC / ORM / N (PNG, 8 bit, top row first) + a UV layout sheet.
#   BC  = baked shader colour (linear) encoded to sRGB
#   ORM = R ambient occlusion of the low mesh (floor 0.35), G baked roughness, B metallic 0
#   N   = baked tangent normal (Blender OpenGL) converted to DirectX (+Y down) for Unreal, renormalised; texels with z < 0.5 (failed rays) set flat
# Texels outside the islands take the value of the nearest island texel (push-pull), so low mips keep their colour.
# Usage: python k2_tex.py <work dir (bake/, low/)> <out textures dir> <out views dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw
W, TEX, VIEWS = sys.argv[1:4]; os.makedirs(TEX, exist_ok=True); os.makedirs(VIEWS, exist_ok=True)
ld = lambda k: np.flipud(np.load(os.path.join(W, 'bake', k + '.npy')))
C, Rg, N, AO = ld('colour'), ld('rough'), ld('normal'), ld('ao'); RES = C.shape[0]; cov = C[..., 3] > 0.5
srgb = lambda x: np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.clip(x, 0, None), 1 / 2.4) - 0.055)
bc = np.clip(srgb(C[..., :3]), 0, 1); rough = np.clip(Rg[..., 0], 0, 1); ao = 0.35 + 0.65 * np.clip(AO[..., 0], 0, 1)
n = N[..., :3] * 2 - 1; n[..., 1] *= -1; n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6); bad = cov & (n[..., 2] < 0.5); n[bad] = (0, 0, 1)
def fill(A, mask):
    lv = [(A.astype(np.float32) * mask[..., None], mask.astype(np.float32))]
    while lv[-1][1].shape[0] > 1:
        s, w = lv[-1]; r = s.shape[0] // 2; lv.append((s.reshape(r, 2, r, 2, -1).sum((1, 3)), w.reshape(r, 2, r, 2).sum((1, 3))))
    s, w = lv[-1]; val = s / np.maximum(w, 1e-9)[..., None]
    for s, w in lv[-2::-1]:
        up = np.repeat(np.repeat(val, 2, 0), 2, 1); val = np.where((w > 0)[..., None], s / np.maximum(w, 1e-9)[..., None], up)
    return np.where(mask[..., None], A, val)
st = fill(np.concatenate([bc, ao[..., None], rough[..., None], np.zeros((RES, RES, 1)), n], 2), cov)
bc, orm, nn = st[..., 0:3], st[..., 3:6], st[..., 6:9]; nn /= np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-6)
q = lambda a: np.clip(np.round(a * 255), 0, 255).astype(np.uint8)
for f, a in (('T_TL26_ArchiveCore_BC.png', bc), ('T_TL26_ArchiveCore_ORM.png', orm), ('T_TL26_ArchiveCore_N.png', nn * 0.5 + 0.5)): Image.fromarray(q(a), 'RGB').save(os.path.join(TEX, f), optimize=True)
img = Image.new('RGB', (1024, 1024), (245, 245, 242)); dr = ImageDraw.Draw(img); COL = {0: (150, 140, 120), 1: (214, 170, 90), 2: (110, 130, 160)}
for c in ('main', 'control'):
    Z = np.load(os.path.join(W, 'low', 'low_A_%s.npz' % c)); cnt = Z['faces']; s_ = np.r_[0, np.cumsum(cnt)]; uv = Z['uv']
    for k in range(len(cnt)): dr.polygon([(float(u * 1024), float((1 - v) * 1024)) for u, v in uv[s_[k]:s_[k + 1]]], fill=COL[int(Z['mat'][k])], outline=(60, 60, 60))
img.save(os.path.join(VIEWS, 'K2_uv_layout.png'), optimize=True)
ST = {'resolution': RES, 'coveredFraction': round(float(cov.mean()), 4), 'normalFlattenedTexels': int(bad.sum()), 'normalZMin': round(float(nn[..., 2][cov].min()), 3),
      'bcMeanSrgbCovered': [round(float(x), 4) for x in bc[cov].mean(0)], 'roughRange': [round(float(rough[cov].min()), 3), round(float(rough[cov].max()), 3)], 'aoMean': round(float(orm[..., 0][cov].mean()), 3)}
json.dump(ST, open(os.path.join(W, 'data', 'texture-stats.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps(ST))
