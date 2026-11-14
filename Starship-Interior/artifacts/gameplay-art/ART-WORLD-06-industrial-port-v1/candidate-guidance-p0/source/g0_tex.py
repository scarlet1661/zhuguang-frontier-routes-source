# ART-WORLD-06 candidate-guidance-p0 (Claude, MAIN500): the one new texture T_W06I_Signs_BC (512 x 256, BC1 sRGB) + its editable SVG.
# Row 0 = 泊位 (interior/021), row 1 = 交易 (interior/022). Charcoal panel, warm-white characters, project font Noto Sans SC (OFL, repo copy) at
# weight 600. Only the two words: no arrow, key, rule, supply / manufacturing mark, light or emission. Usage: python g0_tex.py <work dir> <attempt tag>
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import g0_common as C
W, TAG = sys.argv[1], sys.argv[2]; os.makedirs(os.path.join(W, 'textures'), exist_ok=True); assert C.sha(C.FONT) == C.FONT_SHA
P = {'attempt-1': {'size': 86, 'weight': 600, 'gapEm': 0.22, 'bg': (46, 49, 52), 'ink': (232, 228, 216)}}[TAG]
SS = 4                                                                                  # supersample, then box-reduce (clean edges for BC1)
font = ImageFont.truetype(C.FONT, P['size'] * SS); font.set_variation_by_axes([P['weight']])
img = Image.new('RGB', (C.TEX_W * SS, C.TEX_H * SS), P['bg']); dr = ImageDraw.Draw(img); rows = {}
for sid, s in C.SIGNS.items():
    chars = list(s['text']); boxes = [dr.textbbox((0, 0), ch, font=font) for ch in chars]; gap = P['gapEm'] * P['size'] * SS
    widths = [b[2] - b[0] for b in boxes]; total = sum(widths) + gap * (len(chars) - 1); top = min(b[1] for b in boxes); bot = max(b[3] for b in boxes)
    cx = (C.PANEL_PX[0] + C.PANEL_PX[1]) / 2 * SS; cy = (s['row'] + 0.5) * C.ROW_H * SS; x = cx - total / 2; y = cy - (top + bot) / 2
    for ch, b, w in zip(chars, boxes, widths): dr.text((x - b[0], y), ch, font=font, fill=P['ink']); x += w + gap
    rows[sid] = {'text': s['text'], 'row': s['row'], 'inkHeightPx': round((bot - top) / SS, 1), 'inkWidthPx': round(total / SS, 1)}
a = np.asarray(img).astype(float).reshape(C.TEX_H, SS, C.TEX_W, SS, 3).mean((1, 3)); out = Image.fromarray(np.round(a).astype(np.uint8), 'RGB')
out.save(os.path.join(W, 'textures', 'T_W06I_Signs_BC.png'), optimize=False)
A = np.asarray(out).astype(int); pxcm = C.ROW_H / 36.0
for sid, r in rows.items():
    y0 = r['row'] * C.ROW_H; band = A[y0:y0 + C.ROW_H]; r['inkHeightCm'] = round(r['inkHeightPx'] / pxcm, 1); r['inkWidthCm'] = round(r['inkWidthPx'] / pxcm, 1)
    r['inkInsidePanel'] = bool((np.abs(band[:, :C.PANEL_PX[0] + 6] - P['bg']).max() <= 1) and (np.abs(band[:, C.PANEL_PX[1] - 6:] - P['bg']).max() <= 1) and (np.abs(band[:8] - P['bg']).max() <= 1) and (np.abs(band[-8:] - P['bg']).max() <= 1))
bgblock = A[C.BG_PX[1] - 4:C.BG_PX[1] + 5, C.BG_PX[0] - 4:C.BG_PX[0] + 5]
L = lambda c: float(np.dot([0.2126, 0.7152, 0.0722], (lambda v: np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4))(np.array(c) / 255)))
rep = {'T_W06I_Signs_BC': {'file': 'textures/T_W06I_Signs_BC.png', 'size': [C.TEX_W, C.TEX_H], 'sRGB': True, 'compression': 'Default (BC1)', 'sha256': C.sha(os.path.join(W, 'textures', 'T_W06I_Signs_BC.png'))},
       'params': P, 'rows': rows, 'panelPx': C.PANEL_PX, 'pxPerCm': round(pxcm, 3), 'backgroundBlockUniform': int(np.ptp(bgblock, axis=(0, 1)).max()) == 0,
       'contrastRatio': round((L(P['ink']) + 0.05) / (L(P['bg']) + 0.05), 2), 'font': {'file': C.rel(C.FONT), 'sha256': C.FONT_SHA, 'family': 'Noto Sans SC', 'license': 'SIL OFL 1.1 (Assets/fonts/NotoSansSC-OFL.txt)', 'weight': P['weight']},
       'notIncluded': 'no normal map, no ORM file (engine WhiteSquareTexture), no emission, no arrow, no key, no supply / manufacturing mark'}
C.jd(rep, os.path.join(W, 'textures', 'textures.json'))
# editable source: same layout as an SVG (font by family name; the PNG above is the raster the build uses)
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (C.TEX_W, C.TEX_H, C.TEX_W, C.TEX_H), '<rect width="100%%" height="100%%" fill="rgb%s"/>' % (P['bg'],)]
for sid, s in C.SIGNS.items():
    svg.append('<!-- %s: panel face %d..%d px of row %d -->' % (sid, C.PANEL_PX[0], C.PANEL_PX[1], s['row']))
    svg.append('<text x="%.1f" y="%.1f" font-family="Noto Sans SC" font-weight="%d" font-size="%d" letter-spacing="%.1f" fill="rgb%s" text-anchor="middle" dominant-baseline="central">%s</text>'
               % ((C.PANEL_PX[0] + C.PANEL_PX[1]) / 2, (s['row'] + 0.5) * C.ROW_H, P['weight'], P['size'], P['gapEm'] * P['size'], P['ink'], s['text']))
open(os.path.join(W, 'textures', 'W06I_signs.svg'), 'w', encoding='utf-8', newline='\n').write('\n'.join(svg + ['</svg>', '']))
print('G0_TEX', rep['T_W06I_Signs_BC']['sha256'][:12], rows, 'contrast', rep['contrastRatio'], 'bg uniform', rep['backgroundBlockUniform'])
