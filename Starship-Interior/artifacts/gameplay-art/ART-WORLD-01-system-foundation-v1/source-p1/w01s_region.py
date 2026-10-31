# ART-WORLD-01-P1 (Claude, MAIN257): the Qinghe REGIONAL ALBEDO over the plateau grid, so the planet shell continues the frozen terrain's
# own colour instead of switching to the P0 planet map at the square edge (the pale-tile seam seen from altitude):
#   textures/T_W01_qinghe_region_albedo.png  RGBA 8-bit, 2048 x 2048, same tangent-plane grid as the plateau height (+-160 km, row 0 = +y,
#       column 0 = -x). RGB = albedo (sRGB-encoded, no lighting, no exposure); A = blend weight w (linear 0..1).
#       Inside the square: the box-filtered Diffuse Color bake of the frozen ground (w01s_region_bake.py, 10 m pixels) per 156.25 m texel;
#       outside: the edge colour of the nearest boundary point (400 m perimeter bins, mean over the outer 1.2 km, low-passed along the
#       perimeter with sigma = 0.6 d_out, +-20 % by the ridged relief field of the height continuation) with
#       w = 1 - smoothstep(d_out / 60 km) - the same falloff as the height continuation.
#   Shell material: albedo = lerp(planetAlbedo(body UV) * detail, regionRGB, w).
#   data/qinghe-region.json: sources, statistics, the P0 planet albedo at the port for comparison.
# Usage: python w01s_region.py <source dir> <游戏 root> <work dir>
import sys, os, json
import numpy as np
from PIL import Image
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C, w01_far as F, w01_noise as NZ
QH = json.load(open(os.path.join(WORK, 'data', 'qinghe-handoff.json'), encoding='utf-8')); RULE = QH['rule']
BK = json.load(open(os.path.join(WORK, 'reports', 'region-bake.json'), encoding='utf-8'))
HALF, FALL = RULE['squareHalf_m'], RULE['falloffToSeaLevel_m']; EXT = QH['textures']['height']['extent_m']; N = QH['textures']['height']['size'][0]; TX = 2 * EXT / N
DC = np.load(os.path.join(WORK, 'near', 'region_diffcol.npy')).astype(np.float64); PIX, EB = BK['pixel_m'], BK['extent_m']; NP = DC.shape[0]
# ---------------------------------------------------------------- box filter the bake into the texel grid (coverage-weighted)
ii, jj = np.meshgrid(np.arange(NP), np.arange(NP), indexing='ij'); xs = (jj + 0.5) * PIX - EB; ys = EB - (ii + 0.5) * PIX
col = np.floor((xs + EXT) / TX).astype(int).ravel(); row = np.floor((EXT - ys) / TX).astype(int).ravel(); a = DC[..., 3].ravel()
acc = np.zeros((N, N, 3)); wsum = np.zeros((N, N))
for c in range(3):
    np.add.at(acc[..., c], (row, col), DC[..., c].ravel() * a)
np.add.at(wsum, (row, col), a)
tc = (np.arange(N) + 0.5) * TX - EXT; X, Y = np.meshgrid(tc, -tc); ch = np.maximum(np.abs(X), np.abs(Y))
inside = ch <= HALF; full = wsum > 0.5 * (TX / PIX) ** 2
assert full[inside].all(), 'region bake does not cover every texel inside the square'
alb_in = acc / np.maximum(wsum, 1e-9)[..., None]
# ---------------------------------------------------------------- edge colour per 400 m perimeter bin (outer 1.2 km ring), extruded outward


def perim(x, y):
    x = np.clip(x, -HALF, HALF); y = np.clip(y, -HALF, HALF); on_x = np.abs(x) >= np.abs(y)
    return np.where(on_x & (x > 0), y + HALF, np.where(~on_x & (y > 0), 2 * HALF + (HALF - x), np.where(on_x & (x < 0), 4 * HALF + (HALF - y), 6 * HALF + (x + HALF))))


L = 8 * HALF; NB = 360; kb = np.clip((perim(X, Y) / L * NB).astype(int), 0, NB - 1)
ring = inside & (ch >= HALF - 1200.0); e_sum = np.zeros((NB, 3)); e_n = np.zeros(NB)
for c in range(3):
    np.add.at(e_sum[:, c], kb[ring], alb_in[..., c][ring])
np.add.at(e_n, kb[ring], 1)
good = e_n > 0; cen = np.arange(NB) + 0.5; edge = np.zeros((NB, 3))
for c in range(3):
    v = np.where(good, e_sum[:, c] / np.maximum(e_n, 1), 0)
    edge[:, c] = np.interp(cen, np.concatenate([cen[good] - NB, cen[good], cen[good] + NB]), np.tile(v[good], 3))
edge = np.mean([np.roll(edge, j, 0) for j in range(-2, 3)], axis=0)       # +-800 m circular box: the extrusion carries no texel noise
dout = np.hypot(np.maximum(np.abs(X) - HALF, 0), np.maximum(np.abs(Y) - HALF, 0)); t = np.clip(dout / FALL, 0, 1); w = np.where(inside, 1.0, 1 - t * t * (3 - 2 * t))
# like the height continuation: the extruded edge colour is low-passed along the perimeter with sigma = 0.6 d_out, and modulated +-20 %
# by the same ridged relief field (fading in over 4 km), so the surroundings neither streak nor read as a flat apron
SIG = np.array([0.0, 400.0, 800.0, 1600.0, 3200.0, 6400.0, 12800.0, 25600.0])
lev = []
for sg in SIG:
    if sg <= 0:
        lev.append(edge.copy()); continue
    sb = sg / (L / NB); rad = int(min(NB // 2, np.ceil(3 * sb))); ker = np.exp(-0.5 * (np.arange(-rad, rad + 1) / sb) ** 2); ker /= ker.sum()
    lev.append(np.sum([ker[j + rad] * np.roll(edge, j, 0) for j in range(-rad, rad + 1)], axis=0))
lev = np.array(lev); s_ = np.clip(0.6 * dout, 0, SIG[-1])
f = np.interp(np.log2(np.maximum(s_, 1e-3) / 200.0), np.log2(np.maximum(SIG, 200.0) / 200.0), np.arange(len(SIG))); lo = np.floor(f).astype(int); hi = np.minimum(lo + 1, len(SIG) - 1)
edge_px = lev[lo, kb] * (1 - (f - lo))[..., None] + lev[hi, kb] * (f - lo)[..., None]
rid = 1 - np.abs(2 * NZ.fbm(NZ.ValueNoise(25707), np.stack([X / 1000.0, Y / 1000.0, np.full_like(X, 0.37)], -1), 0.2, 4) - 1)
rr = np.clip(dout / 4000.0, 0, 1); fade = rr * rr * (3 - 2 * rr); modl = np.clip(1 + 0.6 * (rid - float(rid.mean())), 0.8, 1.2) * fade + (1 - fade)
rgb = np.where(inside[..., None], alb_in, edge_px * modl[..., None])
srgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(np.clip(rgb, 0, 1), 1 / 2.4) - 0.055)
out = np.dstack([np.round(np.clip(srgb, 0, 1) * 255), np.round(w * 255)]).astype(np.uint8)
Image.fromarray(out, 'RGBA').save(os.path.join(WORK, 'textures', 'T_W01_qinghe_region_albedo.png'), optimize=True)
# ---------------------------------------------------------------- comparison: the P0 planet albedo at the port
P0 = os.path.join(ROOT, C.GA + 'ART-WORLD-01-system-foundation-v1/staging-p0'); LAY = C.load_json(P0, 'data', 'system-layout.json')
B = next(b for b in LAY['proposed']['bodies'] if b['id'] == 'agri_world'); LOC = {l['id']: l for l in LAY['baseline']['snapshot']['locations']}
n = C.unit(np.array(LOC['agri_surface']['frame']['origin']) - np.array(B['centerMetres'])); bn = np.asarray(B['bodyFrame']) @ n
alb_map = F.load_map(os.path.join(P0, 'textures', 'T_W01_agri_world_albedo.png'))
p0_alb = F.sample_equirect(alb_map, np.array([np.arctan2(-bn[2], bn[0])]), np.array([np.arcsin(np.clip(bn[1], -1, 1))]))[0]
json.dump({'schema': 'world01-qinghe-region/1', 'texture': {'file': 'textures/T_W01_qinghe_region_albedo.png', 'size': [N, N], 'extent_m': EXT,
           'channels': 'RGB albedo sRGB-encoded (no lighting / exposure); A = blend weight w, linear', 'rows': 'row 0 = +y (forward), column 0 = -x',
           'material': 'albedo = lerp(planetAlbedo(bodyUV) * detail, regionRGB, w)'},
           'bake': {'report': 'reports/region-bake.json', 'source': 'Cycles Diffuse Color pass of the frozen ground as linked by w01s_near.py (006C terrain / facilities / river, 005 pad)',
                    'note': 'from the frozen 006C blend preview materials; re-sample from the installed 006D-B terrain material when it is native (Codex)'},
           'insideMeanLinear': alb_in[inside].mean(0).round(4).tolist(), 'edgeMeanLinear': edge.mean(0).round(4).tolist(),
           'edgeMinMaxLuma': [round(float((edge @ [0.2126, 0.7152, 0.0722]).min()), 4), round(float((edge @ [0.2126, 0.7152, 0.0722]).max()), 4)],
           'p0PlanetAlbedoAtPortLinear': np.round(p0_alb, 4).tolist(), 'falloff_m': FALL, 'edgeBins': NB, 'edgeRing_m': 1200.0},
          open(os.path.join(WORK, 'data', 'qinghe-region.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('W01S_REGION inside', alb_in[inside].mean(0).round(4), 'edge', edge.mean(0).round(4), 'P0 at port', np.round(p0_alb, 4), flush=True)
