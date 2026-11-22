# ART-SHIP-C03 P29: native-size difference of the CPU before / after frames (per channel, MD5 of every frame), the x4 crop sheet of the open poses
# and the closed-pose backup sheet next to the existing ordinary-client closed-door capture (cargo37-idle.png). All CPU images are labelled.
# Usage: python p29_diff.py <work dir> <cargo37 shots dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
WORK, SHOTS = sys.argv[1], sys.argv[2]; VW = os.path.join(WORK, 'views'); REP = {}
V = json.load(open(os.path.join(WORK, 'views.json'), encoding='utf-8'))
try: FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18)
except Exception: FONT = ImageFont.load_default()
BOX = (840, 255, 1000, 400); DOOR = (860, 270, 990, 395)               # crop (x4 sheet) and the door window used for the counts (720p pixels)
NAME = {'capture': '截图同角 67°（开门过程中）', 't1': '全开 t1 93.97°', 'closed': '闭门 t0（备用核对）'}
lum = lambda im: 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]
rows = {}
for pose in V['door']['poses']:
    fa, fb = (os.path.join(VW, 'C03P29_%s_%s.png' % (pose, s)) for s in ('before', 'after'))
    a = np.asarray(Image.open(fa).convert('RGB')).astype(int); b = np.asarray(Image.open(fb).convert('RGB')).astype(int)
    d = np.abs(a - b).max(2); w = np.zeros_like(d, bool); w[DOOR[1]:DOOR[3], DOOR[0]:DOOR[2]] = True; dl = lum(b) - lum(a)
    REP[pose] = {'angleDeg': V['door']['poses'][pose], 'md5': {'before': hashlib.md5(open(fa, 'rb').read()).hexdigest(), 'after': hashlib.md5(open(fb, 'rb').read()).hexdigest()},
                 'wholeFrame': {'changedPixels': int((d > 0).sum()), 'over8': int((d > 8).sum()), 'over24': int((d > 24).sum())},
                 'doorWindow': {'box': DOOR, 'over8': int((d[w] > 8).sum()), 'over24': int((d[w] > 24).sum()), 'darkerOver24': int((dl[w] < -24).sum()), 'lighterOver24': int((dl[w] > 24).sum()), 'maxChannelDiff': int(d[w].max())},
                 'outsideDoorWindowMaxChannelDiff': int(d[~w].max()), 'note': 'outside the door window only Cycles noise / denoiser differences (same seed, one mesh changed)'}
    S = 4; rows[pose] = [Image.fromarray(x.astype(np.uint8)).crop(BOX).resize(((BOX[2] - BOX[0]) * S, (BOX[3] - BOX[1]) * S), Image.NEAREST) for x in (a, b)]
def sheet(poses, title, fn, ref=None):
    Wd, H = rows[poses[0]][0].size; pad = 34; cols = 2 + (ref is not None)
    im = Image.new('RGB', (cols * (Wd + 10) + 10, len(poses) * (H + pad) + 44), (24, 24, 26)); dr = ImageDraw.Draw(im); dr.text((10, 8), title, fill=(235, 235, 235), font=FONT)
    for i, p in enumerate(poses):
        y = 44 + i * (H + pad); dr.text((10, y), '门姿态 ' + NAME[p], fill=(200, 200, 200), font=FONT); x = 10
        for k, tile in enumerate(([ref] if ref is not None else []) + rows[p]): im.paste(tile, (x, y + 26)); x += Wd + 10
    im.save(os.path.join(VW, fn))
sheet(['capture', 't1'], 'CPU 预览（模型预览，非实机）· 原机位 720p 局部 ×4 最近邻放大 · 左 改前（现装 P7）/ 右 改后（P29）', 'C03P29_open_crop_x4.png')
idle = Image.open(os.path.join(SHOTS, 'cargo37-idle.png')).convert('RGB').crop(BOX); idle = idle.resize(((BOX[2] - BOX[0]) * 4, (BOX[3] - BOX[1]) * 4), Image.NEAREST)
sheet(['closed'], '备用核对 · 左 现成收门实拍 cargo37-idle.png（普通客户端原图）· 中 CPU 预览改前 · 右 CPU 预览改后（同机位局部 ×4）', 'C03P29_closed_check_x4.png', ref=idle)
json.dump(REP, open(os.path.join(WORK, 'diff-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(json.dumps({k: (v['doorWindow'], v['outsideDoorWindowMaxChannelDiff']) for k, v in REP.items()}, ensure_ascii=False))
