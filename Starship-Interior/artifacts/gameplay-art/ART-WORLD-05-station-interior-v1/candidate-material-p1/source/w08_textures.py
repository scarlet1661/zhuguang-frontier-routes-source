# ART-WORLD-05 candidate-material-p1 (Claude, MAIN430): the floor texture set (1024, tileable) and the guidance sign atlas (512) with its editable SVG.
# numpy + PIL, deterministic. Normal map DirectX (green down); ORM = occlusion, roughness, metallic.
#   floor   128 cm tiles (64 px, one texel = 2 cm at 2048 cm per UV unit), thin joints, a soft worn lane 2.4 m wide down the middle of the sheet (smoother,
#           slightly lighter, scuffs along the walking direction). No bolts, no hazard stripes, no baked shadow or light.
#   signs   three rows: 回船 (down arrow + ship), 服务 (counter), 补给 (crate). Only the exit blade carries an arrow: it hangs over the doorway one walks through;
#           the other two mark the place they hang over. The PNG is drawn from the same numbers the SVG is written from.
# Usage: python w08_textures.py <游戏 root> <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
G, OUT = sys.argv[1:3]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w08_plan as PL
for d in ('textures', 'signs'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
def noise(n, seed, beta, lo=1, hi=None):
    rng = np.random.default_rng(seed); f = np.fft.fftfreq(n) * n; r = np.hypot(f[:, None], f[None, :]); amp = np.where((r >= lo) & (r <= (hi or n)), 1.0 / np.maximum(r, 1) ** beta, 0.0); x = np.fft.ifft2(amp * np.exp(2j * np.pi * rng.random((n, n)))).real; return (x - x.mean()) / x.std()
def blur(a, r, axes=(0, 1)):
    for ax in axes:
        acc = np.zeros_like(a)
        for k in range(-r, r + 1): acc += np.roll(a, k, ax)
        a = acc / (2 * r + 1)
    return a
def u8(a): return np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
N = 1024; y, x = np.mgrid[0:N, 0:N]; joint = ((x % 64) < 1) | ((y % 64) < 1); js = blur(joint.astype(float), 1)
rng = np.random.default_rng(430); tile = rng.uniform(-0.012, 0.012, (16, 16))[y // 64, x // 64]; drift = blur(noise(N, 3, 2.2, 1, 10), 3) * 0.012
lane = np.clip(1 - np.abs(x - N / 2) / 60.0, 0, 1); lane = blur(lane * lane * (3 - 2 * lane), 6)                       # 2.4 m wide, soft edges; x is U (across the walking axis)
scuff = np.clip(blur(noise(N, 5, 1.0, 6, 200), 14, axes=(0,)), -1, 1) * 0.5 + 0.5                                       # streaks stretched along V (the walking direction)
grip = noise(N, 9, 0.3, 120, 400) * 0.010                                                                               # fine non-slip grain, low contrast
bc = 0.285 + tile + drift + grip - 0.06 * js + lane * (0.045 + 0.035 * scuff)
Image.fromarray(np.stack([u8(bc * 0.98), u8(bc), u8(bc * 1.04)], -1)).save(os.path.join(OUT, 'textures', 'T_W05_Floor_BC.png'), optimize=True)
h = -js + 0.05 * grip / 0.010 * (1 - 0.7 * lane); dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.9; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.9; n = np.stack([-dx, dy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(np.round((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, 'textures', 'T_W05_Floor_N.png'), optimize=True)
orm = np.stack([1 - 0.4 * js, 0.78 - lane * (0.20 + 0.10 * scuff) + 0.03 * blur(noise(N, 13, 2.0, 1, 12), 3), np.zeros((N, N))], -1); Image.fromarray(u8(orm)).save(os.path.join(OUT, 'textures', 'T_W05_Floor_ORM.png'), optimize=True)
# ---------------------------------------------------------------- signs: one spec, drawn to PNG and written to SVG
S = 512; RH = S / 3.0; BG, FG, AC = (26, 33, 40), (232, 228, 214), (236, 168, 60); FP = os.path.join(G, PL.FONT.replace('/', os.sep)); assert os.path.exists(FP), FP; font = ImageFont.truetype(FP, 92)
def icon(kind):                                          # polygons in a 100 x 100 box
    if kind == 'exit': return [('poly', AC, [(38, 8), (62, 8), (62, 52), (84, 52), (50, 92), (16, 52), (38, 52)])]
    if kind == 'services': return [('poly', FG, [(6, 44), (94, 44), (94, 58), (6, 58)]), ('poly', FG, [(14, 58), (86, 58), (86, 92), (14, 92)]), ('poly', BG, [(22, 66), (78, 66), (78, 84), (22, 84)]), ('poly', AC, [(40, 10), (60, 10), (60, 36), (40, 36)])]
    return [('poly', FG, [(12, 26), (88, 26), (88, 90), (12, 90)]), ('poly', BG, [(20, 34), (80, 34), (80, 82), (20, 82)]), ('poly', FG, [(46, 26), (54, 26), (54, 90), (46, 90)]), ('poly', AC, [(12, 10), (88, 10), (88, 20), (12, 20)])]
img = Image.new('RGB', (S, S), BG); dr = ImageDraw.Draw(img); svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">', '<!-- ART-WORLD-05 guidance blades (MAIN430). Three rows, top to bottom: exit, services, supply. Font: Noto Sans SC (repository copy, SIL OFL). Editable source of T_W05_SignAtlas.png. -->',
                                                           '<rect width="512" height="512" fill="rgb%s"/>' % (BG,)]
rgb = lambda c: 'rgb(%d,%d,%d)' % c; rows = {}
for k, key in enumerate(PL.SIGN_ATLAS['rows']):
    y0 = k * RH; sc = 1.30; ox, oy = 26, y0 + (RH - 100 * sc) / 2
    for _, col, pts in icon(key):
        P = [(ox + px * sc, oy + py * sc) for px, py in pts]; dr.polygon(P, fill=col); svg.append('<polygon fill="%s" points="%s"/>' % (rgb(col), ' '.join('%.1f,%.1f' % p for p in P)))
    tx, ty = 196, y0 + RH / 2; dr.text((tx, ty), PL.LABELS[key], font=font, fill=FG, anchor='lm'); svg.append('<text x="%d" y="%.1f" font-family="Noto Sans SC" font-size="92" fill="%s" dominant-baseline="central">%s</text>' % (tx, ty, rgb(FG), PL.LABELS[key]))
    if k: dr.line([(0, y0), (S, y0)], fill=BG)
    rows[key] = {'label': PL.LABELS[key], 'pxBox': [0, round(y0), S, round(y0 + RH)], 'arrow': 'down: through the doorway under the blade, the way back to the berth' if key == 'exit' else None}
svg.append('</svg>'); img.save(os.path.join(OUT, 'textures', 'T_W05_SignAtlas.png'), optimize=True); open(os.path.join(OUT, 'signs', 'W05_signs.svg'), 'w', encoding='utf-8', newline='\n').write('\n'.join(svg) + '\n')
rep = {}
for f in sorted(os.listdir(os.path.join(OUT, 'textures'))):
    if not f.endswith('.png'): continue
    p = os.path.join(OUT, 'textures', f); a = np.asarray(Image.open(p).convert('RGB')).astype(float); g = a.mean(-1); mips = []; m = g
    while m.shape[0] >= 16: mips.append(round(float(m.std()), 2)); m = m.reshape(m.shape[0] // 2, 2, m.shape[1] // 2, 2).mean((1, 3))
    rep[f] = {'size': list(a.shape[:2]), 'sha256': hashlib.sha256(open(p, 'rb').read()).hexdigest(), 'bytes': os.path.getsize(p), 'meanRgb': [round(float(v), 1) for v in a.mean((0, 1))], 'greyStdPerMip': mips,
              'wrapStepRatio': None if 'Sign' in f else round(float(max(np.abs(g[0] - g[-1]).mean() / max(np.abs(np.diff(g, axis=0)).mean(1).max(), 1e-9), np.abs(g[:, 0] - g[:, -1]).mean() / max(np.abs(np.diff(g, axis=1)).mean(0).max(), 1e-9))), 2)}
json.dump({'rule': 'wrapStepRatio = mean step across the wrap edge / the strongest mean step between neighbouring rows or columns inside the image (at most about 1); greyStdPerMip = standard deviation of the grey value after each 2 x 2 box reduction', 'textures': rep, 'signRows': rows, 'font': PL.FONT},
          open(os.path.join(OUT, 'textures', 'textures.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for k, v in rep.items(): print(k, v['size'], v['bytes'], 'wrap', v['wrapStepRatio'], v['greyStdPerMip'][:6])
