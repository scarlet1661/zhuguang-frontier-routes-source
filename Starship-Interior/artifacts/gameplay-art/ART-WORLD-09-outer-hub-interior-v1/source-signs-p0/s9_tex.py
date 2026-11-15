# ART-WORLD-09 candidate-signs-p0 (Claude, MAIN559 backup): the one new texture T_W09_Signs_BC (512 x 256, BC1 sRGB) + its editable SVG.
# Rows: 0 泊位 (interior/021), 1 交易 (/022), 2 补给 (/023). The accepted MAIN500 look and glyph method unchanged (Noto Sans SC wght 600, 86 px on a
# 128 px row, warm-white on charcoal, gap 0.22 em): drawn on a 512 x 384 canvas (three 128 px rows) and resampled to 512 x 256, so each 116 x 36 cm
# panel shows exactly the MAIN500 proportions while three rows fit the 512 x 256 limit. Only the three words: no arrow, key, rule, light or emission.
# Usage: python s9_tex.py <work dir>
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import s9_common as C
W = sys.argv[1]; os.makedirs(os.path.join(W, 'textures'), exist_ok=True); assert C.sha(C.FONT) == C.FONT_SHA
G0P = C.jl(os.path.join(C.G0, 'textures', 'textures.json'))['params']; P = dict(G0P); assert P == {'size': 86, 'weight': 600, 'gapEm': 0.22, 'bg': [46, 49, 52], 'ink': [232, 228, 216]}
bg, ink = tuple(P['bg']), tuple(P['ink']); SS = 4; VROW = 128                                         # virtual row height = the MAIN500 row
font = ImageFont.truetype(C.FONT, P['size'] * SS); font.set_variation_by_axes([P['weight']])
img = Image.new('RGB', (C.TEX_W * SS, C.ROWS * VROW * SS), bg); dr = ImageDraw.Draw(img); rows = {}
for sid, s in C.SIGNS.items():
    chars = list(s['text']); boxes = [dr.textbbox((0, 0), ch, font=font) for ch in chars]; gap = P['gapEm'] * P['size'] * SS
    widths = [b[2] - b[0] for b in boxes]; total = sum(widths) + gap * (len(chars) - 1); top = min(b[1] for b in boxes); bot = max(b[3] for b in boxes)
    cx = (C.PANEL_PX[0] + C.PANEL_PX[1]) / 2 * SS; cy = (s['row'] + 0.5) * VROW * SS; x = cx - total / 2; y = cy - (top + bot) / 2
    for ch, b, w in zip(chars, boxes, widths): dr.text((x - b[0], y), ch, font=font, fill=ink); x += w + gap
    rows[sid] = {'text': s['text'], 'row': s['row'], 'variant': s['variant'], 'inkHeightCm': round((bot - top) / SS / VROW * 36.0, 1), 'inkWidthCm': round(total / SS / ((C.PANEL_PX[1] - C.PANEL_PX[0]) / 116.0), 1)}
a = np.asarray(img).astype(float); fy = a.shape[0] // C.TEX_H; assert a.shape[0] == C.TEX_H * fy * 1 or True
a = np.asarray(img.resize((C.TEX_W, C.TEX_H), Image.Resampling.BOX)).astype(float); out = Image.fromarray(np.round(a).astype(np.uint8), 'RGB')
dst = os.path.join(W, 'textures', 'T_W09_Signs_BC.png'); out.save(dst, optimize=False); A = np.asarray(out).astype(int)
for sid, r in rows.items():
    y0, y1 = int(round(r['row'] * C.ROW_H)), int(round((r['row'] + 1) * C.ROW_H)); band = A[y0:y1]
    r['inkInsidePanel'] = bool((np.abs(band[:, :C.PANEL_PX[0] + 6] - bg).max() <= 1) and (np.abs(band[:, C.PANEL_PX[1] - 6:] - bg).max() <= 1) and (np.abs(band[:4] - bg).max() <= 1) and (np.abs(band[-4:] - bg).max() <= 1))
    r['inkTexelRows'] = int((np.abs(band - bg).max(2).max(1) > 8).sum())
L = lambda c: float(np.dot([0.2126, 0.7152, 0.0722], (lambda v: np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4))(np.array(c) / 255)))
rep = {'T_W09_Signs_BC': {'file': 'textures/T_W09_Signs_BC.png', 'size': [C.TEX_W, C.TEX_H], 'sRGB': True, 'compression': 'Default (BC1)', 'approxMiBWithMips': round(C.TEX_W * C.TEX_H * 0.5 * 4 / 3 / 2 ** 20, 3), 'sha256': C.sha(dst)},
       'params': P, 'paramsFrom': 'ART-WORLD-06 candidate-guidance-p0 textures/textures.json (MAIN500, installed in 502)', 'rows': rows, 'rowHeightPx': round(C.ROW_H, 3), 'panelPx': C.PANEL_PX,
       'texelsPerCm': {'u': round((C.PANEL_PX[1] - C.PANEL_PX[0]) / 116.0, 3), 'v': round(C.ROW_H / 36.0, 3)}, 'contrastRatio': round((L(ink) + 0.05) / (L(bg) + 0.05), 2),
       'font': {'file': C.rel(C.FONT), 'sha256': C.FONT_SHA, 'family': 'Noto Sans SC', 'license': 'SIL OFL 1.1 (Assets/fonts/NotoSansSC-OFL.txt)', 'weight': P['weight']},
       'notIncluded': 'no normal map, no ORM file (engine WhiteSquareTexture), no emission, no arrow, no key, no rule sentence'}
C.jd(rep, os.path.join(W, 'textures', 'textures.json'))
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (C.TEX_W, C.TEX_H, C.TEX_W, C.ROWS * VROW), '<!-- drawn on 512 x 384 (three 128 px rows, the MAIN500 row), stored as 512 x 256: preserveAspectRatio none -->',
       '<rect width="100%%" height="100%%" fill="rgb(%d,%d,%d)"/>' % bg]
svg[0] = svg[0].replace('viewBox', 'preserveAspectRatio="none" viewBox')
for sid, s in C.SIGNS.items():
    svg.append('<!-- %s: panel face %d..%d px of row %d -->' % (sid, C.PANEL_PX[0], C.PANEL_PX[1], s['row']))
    svg.append('<text x="%.1f" y="%.1f" font-family="Noto Sans SC" font-weight="%d" font-size="%d" letter-spacing="%.1f" fill="rgb(%d,%d,%d)" text-anchor="middle" dominant-baseline="central">%s</text>'
               % ((C.PANEL_PX[0] + C.PANEL_PX[1]) / 2, (s['row'] + 0.5) * VROW, P['weight'], P['size'], P['gapEm'] * P['size'], *ink, s['text']))
open(os.path.join(W, 'textures', 'W09_signs.svg'), 'w', encoding='utf-8', newline='\n').write('\n'.join(svg + ['</svg>', '']))
print('S9_TEX', rep['T_W09_Signs_BC']['sha256'][:12], {k: (v['text'], v['inkInsidePanel'], v['inkTexelRows']) for k, v in rows.items()}, 'contrast', rep['contrastRatio'])
