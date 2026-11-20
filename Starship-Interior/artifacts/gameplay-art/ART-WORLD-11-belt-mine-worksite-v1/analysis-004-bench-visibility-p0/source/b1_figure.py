# belt_mine 004 occlusion figure (Claude): engineering annotation on Berth711/textures/720/berth-wide.png (original exposure, not a player image).
# Blue tint = the visible three-level steps behind the red end cap, owned by belt_mine/north-wall624; dots = 004 camera-facing samples coloured
# by what hides them (002 crusher / 000 gantry / 001 conveyor / 004 itself / visible). Usage: python b1_figure.py <frame> <ids npz> <occl.json> <out png>
import sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
FRM, IDN, OJ, OUT = sys.argv[1:5]
fr = Image.open(FRM).convert('RGB'); a = np.asarray(fr).astype(float); I = np.load(IDN, allow_pickle=True); part = I['part']; names = list(I['names']); X0, Y0 = 560, 30
S = np.load(OJ.replace('.json', '-samples.npz'), allow_pickle=True); scr = S['screen']; who = S['blocker']; R = json.load(open(OJ))
m = np.zeros(a.shape[:2], bool); m[Y0:Y0 + part.shape[0], X0:X0 + part.shape[1]] = part == names.index('north-wall624')
for r in ((18, 14, 293, 50), (486, 18, 794, 55), (1038, 14, 1263, 50)): m[r[1]:r[3] + 1, r[0]:r[2] + 1] = False     # HUD panels stay as captured
a[m] = a[m] * 0.6 + np.array([60, 140, 255]) * 0.4
im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); W, H = im.size; canvas = Image.new('RGB', (W, H + 150), (24, 30, 36)); canvas.paste(im, (0, 0)); dr = ImageDraw.Draw(canvas)
C = {'002': (255, 200, 40), '000': (255, 120, 40), '001': (200, 90, 255), '004': (150, 150, 150), 'visible': (40, 255, 90)}
for (x, y), w in zip(scr, who):
    c = C.get(str(w), (255, 255, 255)); dr.point((float(x), float(y)), fill=c)
fb = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18); fs = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15)
t = R['t004']; hb = t['hiddenBy']; tot = t['cameraFacingSamplesInFrame']
dr.rectangle([700, 46, 905, 210], outline=(60, 140, 255), width=2); dr.text((700, 212), '红端盖后三级台阶 = belt_mine/north-wall624（北壁廊架）', fill=(140, 200, 255), font=fs)
dr.text((12, H + 10), 'belt_mine/004 面向相机的取样 %d 点：露出 %d 点（%.2f%%）。遮挡：002 破碎机 %d · 000 门架 %d · 001 输送机 %d · 004 自身 %d · 其余 %d' % (
    tot, t['visible'], 100.0 * t['visible'] / tot, hb.get('002', 0), hb.get('000', 0), hb.get('001', 0), hb.get('004', 0), tot - t['visible'] - sum(hb.get(k, 0) for k in ('002', '000', '001', '004'))), fill=(235, 235, 235), font=fb)
dr.text((12, H + 40), '004 在本机位的投影范围约 x 0–397、y 103–284（画面左侧破碎机与门架之后），不在红端盖后方。', fill=(235, 235, 235), font=fs)
x = 12
for k, lab in (('002', '被 002 破碎机遮挡'), ('000', '被 000 门架遮挡'), ('001', '被 001 输送机遮挡'), ('004', '被 004 自身遮挡'), ('visible', '露出')):
    dr.rectangle([x, H + 76, x + 16, H + 92], fill=C[k]); dr.text((x + 22, H + 74), lab, fill=(235, 235, 235), font=fs); x += 190
dr.text((12, H + 112), '工程标注图（原图原曝光，蓝色为北壁廊架可见台阶像素）；Berth711/textures/720/berth-wide.png，MAIN665 berth-wide 机位', fill=(170, 170, 170), font=fs)
canvas.save(OUT); print('FIG_OK', canvas.size)
