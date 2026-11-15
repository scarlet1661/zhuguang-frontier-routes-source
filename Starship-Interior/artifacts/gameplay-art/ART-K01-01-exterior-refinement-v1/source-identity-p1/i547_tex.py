# ART-K01-01 candidate-identity-p0 (Claude, MAIN547): K-01 identity mark + one restrained warm-ochre band painted into the INSTALLED MAIN416 page
# T_K01StarboardHullFore_BC (1024, sRGB) of part_02484 slot mat_k01starboardhull. FBX, UVs, ORM and every other slot / texture stay as they are.
# Method (no re-unwrap): a planar decal in the hull frame (UE cm relative to the part origin: x forward, y starboard, z up; the starboard viewer's
# screen-right is +x, so the text reads fore-ward and unmirrored). Every texel of every eligible triangle (role hullPaint, UV chart 0 = the big side
# panel, outward normal within 35 deg of +y) is supersampled 4 x 4 in UV, each sample is mapped back to its 3D point through the triangle's
# barycentrics, and the decal is looked up at (x, z). Colours are sRGB design values; coverage blending happens in LINEAR light and is encoded back
# to sRGB with the standard transfer (the MAIN545 lesson: never write linear values as sRGB bytes). Padding texels (no triangle) inherit the change
# of their nearest covered texel within atlas.dilatePx, exactly like the page's own dilation, so mip levels do not bleed the old paint into the mark.
# Placement is driven by the installed exterior parts: Hull_Belt_S (dark belt, z 10..26), RCS_Base_S / RCS_Pod_S (x 885..960, z 59..107), door (x < 535).
# Usage: python i547_tex.py <params json> <out dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k1_fbx as F
PR = json.load(open(sys.argv[1], encoding='utf-8')); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); BASE = os.path.join(GA, 'ART-K01-01-exterior-refinement-v1', 'candidate-starboard-hull-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
BCP = os.path.join(BASE, 'textures', 'T_K01StarboardHullFore_BC.png'); BC0 = np.asarray(Image.open(BCP).convert('RGB')).copy(); N = BC0.shape[0]
m = F.batch_models(os.path.join(BASE, 'fbx', 'part_02484.fbx'))['part_02484']; FM = json.load(open(os.path.join(BASE, 'data', 'face-map.json'), encoding='utf-8'))
V = m['V'] * np.array([100.0, -100.0, 100.0]); UV = m['UV']['UVMap']; ROLE = {r[1]: (r[3], r[4]) for r in FM['faces']}
lin = lambda s: np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= .0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - .055)
# ---- decal masks in the hull plane (x, z), cm ----
RES = PR['decalPxPerCm']; X0, X1, Z0, Z1 = PR['decalWindowCm']; W, H = int((X1 - X0) * RES), int((Z1 - Z0) * RES)
def plane_img(): return Image.new('L', (W, H), 0)
toPx = lambda x, z: ((x - X0) * RES, (Z1 - z) * RES)                                                  # image x right = +x (fore), image y down = -z
MK = PR['mark']; font = ImageFont.truetype(os.path.join(GAME, *MK['font'].split('/')), 400); font.set_variation_by_axes([MK['wght']])
tmp = Image.new('L', (4000, 1200), 0); ImageDraw.Draw(tmp).text((100, 100), MK['text'], font=font, fill=255); a = np.asarray(tmp) > 127
rs, cs = np.nonzero(a.any(1))[0], np.nonzero(a.any(0))[0]; glyph = Image.fromarray((a[rs[0]:rs[-1] + 1, cs[0]:cs[-1] + 1] * 255).astype(np.uint8))   # ink box of the text
capPx = MK['capCm'] * RES; scale = capPx / glyph.height; gw = glyph.width * scale; markImg = plane_img()
gx, gy = toPx(MK['centreXCm'] - gw / RES / 2, MK['baselineZCm'] + MK['capCm']); markImg.paste(glyph.resize((max(1, int(round(gw))), int(round(capPx))), Image.LANCZOS), (int(round(gx)), int(round(gy))))
markBox = {'xCm': [round(MK['centreXCm'] - gw / RES / 2, 1), round(MK['centreXCm'] + gw / RES / 2, 1)], 'zCm': [MK['baselineZCm'], MK['baselineZCm'] + MK['capCm']]}
BD = PR['band']; bandImg = plane_img(); dB = ImageDraw.Draw(bandImg)
dB.rectangle([toPx(BD['xCm'][0], BD['zCm'][1]), toPx(BD['xCm'][1], BD['zCm'][0])], fill=255)
MA = np.asarray(markImg, float) / 255; BA = np.asarray(bandImg, float) / 255
def sample(img, x, z):
    px, py = (x - X0) * RES - .5, (Z1 - z) * RES - .5; i0, j0 = np.floor(px).astype(int), np.floor(py).astype(int); fx, fy = px - i0, py - j0
    g = lambda jj, ii: np.where((ii >= 0) & (ii < W) & (jj >= 0) & (jj < H), img[np.clip(jj, 0, H - 1), np.clip(ii, 0, W - 1)], 0.0)
    return (g(j0, i0) * (1 - fx) + g(j0, i0 + 1) * fx) * (1 - fy) + (g(j0 + 1, i0) * (1 - fx) + g(j0 + 1, i0 + 1) * fx) * fy
# ---- per-texel coverage from the eligible triangles ----
covMark = np.zeros((N, N)); covBand = np.zeros((N, N)); owned = np.zeros((N, N), bool); eligible = []
SS = 4; offs = (np.arange(SS) + .5) / SS
for p in sorted(ROLE):
    s, n = m['starts'][p], m['sizes'][p]; cs_ = list(range(s, s + n)); P3 = V[m['corners'][cs_]]; U2 = UV[cs_] * [N, N]; U2[:, 1] = N - U2[:, 1]   # texel space, row down
    nrm = -np.cross(P3[1] - P3[0], P3[2] - P3[0]); nrm /= np.linalg.norm(nrm)                         # mirrored frame: outward = -cross
    for k in range(1, n - 1):
        T3 = P3[[0, k, k + 1]]; T2 = U2[[0, k, k + 1]]
        x0, x1 = int(max(0, math.floor(T2[:, 0].min()))), int(min(N - 1, math.ceil(T2[:, 0].max()))); y0, y1 = int(max(0, math.floor(T2[:, 1].min()))), int(min(N - 1, math.ceil(T2[:, 1].max())))
        den = (T2[1, 1] - T2[2, 1]) * (T2[0, 0] - T2[2, 0]) + (T2[2, 0] - T2[1, 0]) * (T2[0, 1] - T2[2, 1])
        if abs(den) < 1e-12 or x0 > x1 or y0 > y1: continue
        cx, cy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); X = (cx[..., None, None] + offs[None, None, :, None]); Y = (cy[..., None, None] + offs[None, None, None, :])
        l1 = ((T2[1, 1] - T2[2, 1]) * (X - T2[2, 0]) + (T2[2, 0] - T2[1, 0]) * (Y - T2[2, 1])) / den; l2 = ((T2[2, 1] - T2[0, 1]) * (X - T2[2, 0]) + (T2[0, 0] - T2[2, 0]) * (Y - T2[2, 1])) / den; l3 = 1 - l1 - l2
        ins = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9); frac = ins.mean((2, 3)); owned[y0:y1 + 1, x0:x1 + 1] |= frac > 0
        ok = ROLE[p][0] == 'hullPaint' and ROLE[p][1] == PR['chart'] and nrm[1] >= math.cos(math.radians(PR['maxAngleFromYDeg']))
        if not ok or not ins.any(): continue
        eligible.append(int(p))
        px3 = l1[..., None] * T3[0] + l2[..., None] * T3[1] + l3[..., None] * T3[2]
        cm = np.where(ins, sample(MA, px3[..., 0], px3[..., 2]), 0).sum((2, 3)) / SS ** 2; cb = np.where(ins, sample(BA, px3[..., 0], px3[..., 2]), 0).sum((2, 3)) / SS ** 2
        covMark[y0:y1 + 1, x0:x1 + 1] = np.maximum(covMark[y0:y1 + 1, x0:x1 + 1], cm); covBand[y0:y1 + 1, x0:x1 + 1] = np.maximum(covBand[y0:y1 + 1, x0:x1 + 1], cb)
# ---- padding: copy the coverage of the nearest owned texel (rings up to dilatePx) ----
dil = PR['dilatePx']; cM, cB, have = covMark.copy(), covBand.copy(), owned.copy()
for _ in range(dil):
    nm, nb, nh = cM.copy(), cB.copy(), have.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sh = np.roll(np.roll(have, dy, 0), dx, 1); take = ~nh & sh
        nm[take] = np.roll(np.roll(cM, dy, 0), dx, 1)[take]; nb[take] = np.roll(np.roll(cB, dy, 0), dx, 1)[take]; nh |= take
    cM, cB, have = nm, nb, nh
cM[owned] = covMark[owned]; cB[owned] = covBand[owned]
# ---- compose in linear light ----
L0 = lin(BC0 / 255.0); markL = lin(np.array(MK['srgb']) / 255.0); bandL = lin(np.array(BD['srgb']) / 255.0)
L1 = L0 * (1 - cB[..., None]) + bandL * cB[..., None]; L1 = L1 * (1 - cM[..., None]) + markL * cM[..., None]
BC1 = np.clip(np.rint(srgb(L1) * 255), 0, 255).astype(np.uint8); changed = np.any(BC1 != BC0, -1); maskAny = (cM > 0) | (cB > 0)
assert not (changed & ~maskAny).any(), 'byte change outside the decal mask'
Image.fromarray(BC1).save(os.path.join(OUT, 'T_K01StarboardHullFore_BC.png'), optimize=False)
Image.fromarray((np.dstack([cM, cB, np.zeros_like(cM)]) * 255).astype(np.uint8)).save(os.path.join(OUT, 'decal-mask.png'))
rep = {'schema': 'i547-tex/1', 'base': {'bc': os.path.relpath(BCP, GAME).replace(os.sep, '/'), 'sha256': sha(BCP)}, 'out': {'bc': 'textures/T_K01StarboardHullFore_BC.png', 'sha256': sha(os.path.join(OUT, 'T_K01StarboardHullFore_BC.png'))},
       'ormChanged': False, 'params': PR, 'mark': {'boxHullCm': markBox, 'glyphInkWidthCm': round(gw / RES, 1)}, 'eligibleFaces': len(set(eligible)),
       'texels': {'changed': int(changed.sum()), 'markCoverage>0': int((cM > 0).sum()), 'bandCoverage>0': int((cB > 0).sum()), 'paddingTexelsChanged': int((changed & ~owned).sum()),
                  'changedOutsideMask': int((changed & ~maskAny).sum()), 'unchangedBytesOutsideMask': int((~maskAny).sum()) * 3, 'pageTexels': N * N},
       'colour': {'markSrgb8': MK['srgb'], 'bandSrgb8': BD['srgb'], 'blend': 'linear light, then sRGB encode', 'paintMedianSrgb8': np.median(BC0[owned & maskAny], 0).astype(int).tolist() if (owned & maskAny).any() else None}}
json.dump(rep, open(os.path.join(OUT, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('TEX', json.dumps({k: rep[k] for k in ('mark', 'eligibleFaces', 'texels')}))
