# TL26-BATCH-05 option study (Claude): one sheet per optimisation point. Columns = current + options, rows = views. Author image, captions in Chinese.
# Usage: python o1_sheet.py <spec.json> <point id>     spec = {"root": dir with b0../views/raw, "tile": px, "points": {id: {"title", "note", "cols": [[tag, head, sub], ...], "rows": [[label, shot, crop|null], ...], "out"}}}
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
SP = json.load(open(sys.argv[1], encoding='utf-8')); P = SP['points'][sys.argv[2]]; TW = int(P.get('tile', SP['tile'])); G = 10; LW = 0
def font(sz):
    for f in (r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf'):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default()
F1, F2, F3 = font(30), font(22), font(18); rows = []
import numpy as np
CX, CY = zip(*SP['darkCurve'])                                          # preview luminance -> client luminance (sRGB 0..255), from region pairs of the base preview and the client frames
def darken(im):
    a = np.asarray(im, float); l = a @ [0.2126, 0.7152, 0.0722]; g = np.interp(l, CX, CY) / np.maximum(l, 1.0); return Image.fromarray(np.clip(a * g[..., None], 0, 255).astype(np.uint8))
for label, shot, crop, mode in P['rows']:
    tiles = []
    for tag, head, sub in P['cols']:
        im = Image.open(os.path.join(SP['root'], tag, 'views', 'raw', 'B5_%s_mat_%s.png' % (shot, tag))).convert('RGB')
        if mode == 'dark': im = darken(im)
        if crop: im = im.crop(tuple(crop))
        tiles.append(im.resize((TW, round(im.height * TW / im.width)), Image.LANCZOS))
    rows.append((label, tiles))
HT, HH, RL, FT = 58, 64, 34, 70; W = len(P['cols']) * TW + (len(P['cols']) + 1) * G; H = HT + HH + sum(RL + r[1][0].height + G for r in rows) + FT
S = Image.new('RGB', (W, H), (24, 26, 28)); d = ImageDraw.Draw(S); d.text((G + 4, 12), P['title'], font=F1, fill=(240, 240, 236))
for k, (tag, head, sub) in enumerate(P['cols']):
    x = G + k * (TW + G); d.rectangle([x, HT, x + TW, HT + HH - 6], fill=(46, 50, 54) if k else (36, 38, 40)); d.text((x + 10, HT + 4), head, font=F2, fill=(255, 214, 110) if k else (220, 220, 216)); d.text((x + 10, HT + 34), sub, font=F3, fill=(200, 200, 196))
y = HT + HH
for label, tiles in rows:
    d.text((G + 4, y + 4), label, font=F3, fill=(170, 200, 230)); y += RL
    for k, t in enumerate(tiles): S.paste(t, (G + k * (TW + G), y))
    y += tiles[0].height + G
for i, line in enumerate(P['note']): d.text((G + 4, y + 4 + i * 24), line, font=F3, fill=(190, 190, 186))
out = os.path.join(SP['root'], P['out']); S.save(out); print('sheet', out, S.size)
