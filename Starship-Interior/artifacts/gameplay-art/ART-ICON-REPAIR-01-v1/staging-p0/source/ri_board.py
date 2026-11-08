# ART-ICON-REPAIR-01 (Claude, MAIN398): (1) compare every delivered PNG alpha with an independent headless-Edge raster of the same SVG
# (ri_edge.js), (2) the one original-size light / dark comparison board: each icon at 64 / 48 / 32 px pasted 1:1, white on a dark
# panel and tinted dark on a light panel (runtime tint = RGB multiply, straight alpha, sRGB-space over), with the ART-UI-04
# enc_intent_defend reference at 64 / 48 for stroke weight, (3) a 4x nearest-neighbour inspection sheet (work only, not packaged).
# Usage: python ri_board.py <work dir> <reference png dir (ART-UI-04 staging-p1/textures/icons)>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
WORK, REF = sys.argv[1:3]
NAMES = [('repair_reset', '复位'), ('repair_replace', '换件'), ('repair_yard', '港修')]; SIZES = (64, 48, 32)
FONT = r'C:\Windows\Fonts\msyh.ttc'; f_t, f_l, f_s = ImageFont.truetype(FONT, 18), ImageFont.truetype(FONT, 15), ImageFont.truetype(FONT, 12)
# ---------------------------------------------------------------- (1) PNG vs Edge
cmp = {}
for name, _ in NAMES:
    for n in SIZES:
        a = np.asarray(Image.open(os.path.join(WORK, 'png', str(n), name + '.png')).convert('RGBA'))[..., 3].astype(int)
        b = np.asarray(Image.open(os.path.join(WORK, 'edge', '%s_%d.png' % (name, n))).convert('RGBA'))[..., 3].astype(int)
        assert a.shape == b.shape, (name, n, a.shape, b.shape); d = np.abs(a - b)
        cmp['%s@%d' % (name, n)] = {'maxAbsAlpha': int(d.max()), 'meanAbsAlpha': round(float(d.mean()), 3), 'pixelsOver32': int((d > 32).sum()),
                                    'inkIoU': round(float(np.minimum(a, b).sum() / max(1, np.maximum(a, b).sum())), 4)}
# ---------------------------------------------------------------- (2) original-size board
DARK, LIGHT, TINT_D, TINT_L = (21, 24, 27), (228, 230, 232), (255, 255, 255), (27, 32, 38)
refs = [(n, Image.open(os.path.join(REF, str(n), 'enc_intent_defend.png')).convert('RGBA')) for n in (64, 48)]
cols = [(lab + '  ' + name, [(n, Image.open(os.path.join(WORK, 'png', str(n), name + '.png')).convert('RGBA')) for n in SIZES]) for name, lab in NAMES]
cols.append(('参照 ART-UI-04 enc_intent_defend', refs))
G, PADX, CELLW = 14, 18, 64 + 48 + 32 + 4 * 14
W = PADX + len(cols) * (CELLW + PADX) + 60; ROWH = 64 + 2 * G + 22; H = 64 + 2 * ROWH + 28
bd = Image.new('RGB', (W, H), (36, 39, 43)); dr = ImageDraw.Draw(bd)
dr.text((PADX, 8), 'ART-ICON-REPAIR-01 维修动作图标 · 原尺寸明暗底对照（64 / 48 / 32 px，1:1）', font=f_t, fill=(236, 238, 240))
dr.text((PADX, 34), '单色白、运行时着色；暗底 = 原白色，亮底 = 深色着色。右列为既有 UI-04 图标，只作笔画粗细参照。', font=f_s, fill=(170, 176, 182))
for r, (bg, tint, tag) in enumerate(((DARK, TINT_D, '暗底'), (LIGHT, TINT_L, '亮底'))):
    y0 = 64 + r * ROWH; dr.rectangle([PADX - 6, y0, W - 66, y0 + ROWH - 8], fill=bg); dr.text((W - 56, y0 + ROWH // 2 - 12), tag, font=f_l, fill=(200, 204, 208))
    for c, (title, ims) in enumerate(cols):
        x = PADX + c * (CELLW + PADX)
        if r == 0: dr.text((x, y0 - 2 - 0), '', font=f_s)
        xx = x + G
        for n, im in ims:
            al = np.asarray(im)[..., 3]; rgb = np.asarray(im)[..., :3].astype(float) / 255.0 * np.array(tint, float)
            tile = Image.fromarray(np.dstack([np.clip(rgb + 0.5, 0, 255).astype(np.uint8), al]), 'RGBA')
            base = Image.new('RGBA', im.size, bg + (255,)); bd.paste(Image.alpha_composite(base, tile).convert('RGB'), (xx, y0 + G + (64 - n)))
            dr.text((xx, y0 + G + 66), str(n), font=f_s, fill=(120, 126, 132) if r == 0 else (90, 96, 102)); xx += n + G
for c, (title, _) in enumerate(cols): dr.text((PADX + c * (CELLW + PADX), 64 + 2 * ROWH - 4), title, font=f_s, fill=(200, 204, 208))
os.makedirs(os.path.join(WORK, 'board'), exist_ok=True); bp = os.path.join(WORK, 'board', 'repair_icons_board.png'); bd.save(bp, optimize=True)
# ---------------------------------------------------------------- (3) 4x inspection sheet (work only)
z = 4; Z = Image.new('RGB', ((64 + 48 + 32 + 40) * z * 3 // 2, 2 * 70 * z), DARK)
for r, (bg, tint) in enumerate(((DARK, TINT_D), (LIGHT, TINT_L))):
    x = 8
    for name, _ in NAMES:
        for n in SIZES:
            im = Image.open(os.path.join(WORK, 'png', str(n), name + '.png')).convert('RGBA'); al = np.asarray(im)[..., 3]
            t = Image.fromarray(np.dstack([np.full(al.shape + (3,), tint, np.uint8), al]), 'RGBA'); base = Image.new('RGBA', im.size, bg + (255,))
            Z.paste(Image.alpha_composite(base, t).convert('RGB').resize((n * z // 2, n * z // 2), Image.NEAREST) if n == 64 else
                    Image.alpha_composite(base, t).convert('RGB').resize((n * z // 2, n * z // 2), Image.NEAREST), (x, r * 70 * z // 2 + 8)); x += n * z // 2 + 8
Z.save(os.path.join(WORK, 'board', 'zoom_inspect_work_only.png'))
# independent spot check of the delivered PNG against analytic geometry: repair_reset@64 arc = annulus 13.9..18.1 about (32, 34)
spot, rp = [], np.asarray(Image.open(os.path.join(WORK, 'png', '64', 'repair_reset.png')))[..., 3].astype(int)
eg = np.asarray(Image.open(os.path.join(WORK, 'edge', 'repair_reset_64.png')).convert('RGBA'))[..., 3].astype(int)
for x, y in ((24, 50), (22, 49), (19, 47), (27, 51), (17, 44), (14, 38)):
    s = (np.arange(1000) + 0.5) / 1000; X, Y = np.meshgrid(x + s, y + s); dd = np.hypot(X - 32, Y - 34)
    spot.append({'px': [x, y], 'exact': round(float(((dd >= 13.9) & (dd <= 18.1)).mean()) * 255, 1), 'png': int(rp[y, x]), 'edge': int(eg[y, x])})
spot_ok = all(abs(v['exact'] - v['png']) <= 3 for v in spot)
ok = spot_ok and all(v['inkIoU'] >= 0.9 and v['meanAbsAlpha'] <= 3 for v in cmp.values())
json.dump({'pngVsEdge': cmp, 'pngVsEdgePass': ok, 'pngVsEdgeRule': 'ink IoU >= 0.9 and mean |alpha diff| <= 3 per icon and size; Edge is a second '
           'renderer, not the truth: on the reset arc Chromium draws the outer stroke edge about 0.2 grid units inside the exact circle',
           'analyticSpotCheck': {'icon': 'repair_reset@64 arc pixels, exact annulus coverage by 1000 x 1000 samples', 'pixels': spot, 'pngWithin3': spot_ok}, 'board': {'file': 'board/repair_icons_board.png', 'size': list(bd.size), 'darkBg': DARK, 'lightBg': LIGHT, 'lightTint': TINT_L,
           'scale': '1:1 original pixels'}}, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('RI_BOARD', 'PASS' if ok else 'CHECK', bd.size, json.dumps(cmp))
