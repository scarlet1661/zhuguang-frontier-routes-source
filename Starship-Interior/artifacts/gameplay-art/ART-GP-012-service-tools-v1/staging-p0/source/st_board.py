# ART-GP-012 (Claude, MAIN398): compose the four preview groups from the CPU Cycles panels (renders/*.png, panels.json). Panels are
# pasted 1:1 (no scaling); labels sit in strips above each panel, never over the render. Group 4 keeps the native 1280 x 720 frames.
# Usage: python st_board.py <work dir>     writes <work>/previews/0N_*.png + previews.json
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
WORK = sys.argv[1]; R = os.path.join(WORK, 'renders'); OUT = os.path.join(WORK, 'previews'); os.makedirs(OUT, exist_ok=True)
P = json.load(open(os.path.join(R, 'panels.json'), encoding='utf-8')); B = json.load(open(os.path.join(WORK, 'data', 'build.json'), encoding='utf-8'))
FONT = r'C:\Windows\Fonts\msyh.ttc'
f_title, f_sub, f_lab = ImageFont.truetype(FONT, 24), ImageFont.truetype(FONT, 16), ImageFont.truetype(FONT, 18)
L0, L1, L2 = (B['lods']['LOD%d' % i]['totalTriangles'] for i in range(3)); env = B['lods']['LOD0']['closedEnvelopeCm']
GROUPS = [
    ('01_closed.png', '1 闭合', ['g1a', 'g1b', 'g1c', 'g1d'], '闭合包络 %.1f × %.1f × %.2f cm（限 36 × 24 × 10）· 全套三角 LOD0 %d / LOD1 %d / LOD2 %d（限 12000 / 6000 / 2500）' % (env[0], env[1], env[2], L0, L1, L2)),
    ('02_open_stored.png', '2 打开并收纳', ['g2a', 'g2b', 'g2c', 'g2d'], '盖轴 = 铰链中心，绕 UE 局部 X；0° 闭合，安全 0–105°，0.5° 步进扫到 130° 无接触；两件工具在泡棉口袋内，四周留 0.30 cm、底面 0.05 cm'),
    ('03_removed.png', '3 工具取出', ['g3a', 'g3b', 'g3c', 'g3d'], '盖开 100° 后两件工具沿 +Z 直上 12 cm，全程与盒身 / 盒盖 0 相交；显示窗是独立 UV 区的空白暗玻璃，不烘焙读数或文字'),
    ('04_working_distance.png', '4 正常工作距离', ['g4a', 'g4b', 'g4c', 'g4d'], '90° 水平视角、1280 × 720 原尺寸帧（1080p 时约 1.5 倍）；工具看 0.8 / 1.5 m，工具盒在 3 m 与 GP-011 抢修包并排'),
]
M, STRIP, TOP = 16, 34, 70
meta = {'source': 'renders/*.png (Cycles CPU) pasted 1:1', 'renderer': P['renderer'], 'boards': {}}
for fname, title, ids, sub in GROUPS:
    ims = [Image.open(os.path.join(R, P['panels'][i]['file'])).convert('RGB') for i in ids]; w, h = ims[0].size
    assert all(im.size == (w, h) for im in ims) and not any(P['panels'][i]['quick'] for i in ids), (fname, 'panel size / quick render')
    W, H = M * 3 + 2 * w, TOP + 2 * (STRIP + h + M)
    bd = Image.new('RGB', (W, H), (24, 26, 29)); dr = ImageDraw.Draw(bd)
    dr.text((M, 8), 'ART-GP-012 随船维修工具套件 · ' + title, font=f_title, fill=(235, 238, 240)); dr.text((M, 42), sub, font=f_sub, fill=(170, 176, 182))
    cells = {}
    for k, (i, im) in enumerate(zip(ids, ims)):
        x, y = M + (k % 2) * (w + M), TOP + (k // 2) * (STRIP + h + M)
        dr.text((x, y + 6), chr(65 + k) + '  ' + P['panels'][i]['label'], font=f_lab, fill=(220, 224, 228)); bd.paste(im, (x, y + STRIP))
        cells[chr(65 + k)] = dict(P['panels'][i], panel=i, boardXY=[x, y + STRIP])
    bd.save(os.path.join(OUT, fname), optimize=True); meta['boards'][fname] = {'title': title, 'note': sub, 'size': [W, H], 'cells': cells}
    print('ST_BOARD', fname, W, H)
json.dump(meta, open(os.path.join(OUT, 'previews.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
