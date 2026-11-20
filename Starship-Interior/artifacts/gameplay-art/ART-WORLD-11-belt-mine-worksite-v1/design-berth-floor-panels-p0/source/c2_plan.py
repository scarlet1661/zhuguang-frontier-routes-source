# MAIN711 floor panels (Claude): engineering plan of the proposed central berth layout (annotated, not a player image) + dimension table +
# safety-line check (installed yellow pixels unchanged in the design frame).
# Usage: python c2_plan.py <layout.json> <installed png> <design png> <out png> <out json>
import sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
LJ, B, D, OPNG, OJS = sys.argv[1:6]; LAY = json.load(open(LJ, encoding='utf-8'))
S = 9; ox, oy = 80, 90; W, H = int(140 * S) + 2 * ox + 40, int(120 * S) + oy + 190
im = Image.new('RGB', (W, H), (250, 250, 248)); dr = ImageDraw.Draw(im)
fb = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); fs = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16)
P = lambda x, y: (ox + (x + 70) * S, oy + (60 - y) * S)                       # plan: +x right, +y up (north)
def rect(x0, y0, x1, y1, fill, outline=None, w=1): dr.rectangle([P(x0, y1), P(x1, y0)], fill=fill, outline=outline, width=w)
def line(a, b, col, w=2): dr.line([P(*a), P(*b)], fill=col, width=w)
YB = LAY['service']['innerEdgeY']; sp = LAY['splice']
rect(-70, -YB, 70, YB, (205, 212, 222)); rect(-70, YB, 70, 60, (225, 225, 215)); rect(-70, -60, 70, -YB, (225, 225, 215))
for sgn in (-1, 1):                                                           # installed supports (under the pad) and frames
    rect(-64.5, min(sgn * 47.5, sgn * 58.5), 64.5, max(sgn * 47.5, sgn * 58.5), None, (150, 120, 60), 2)
    for xf in (0, 15.8, 31.6, 47.4, 63.2, -15.8, -31.6, -47.4, -63.2): rect(xf - 0.6, min(sgn * 47.5, sgn * 58.5), xf + 0.6, max(sgn * 47.5, sgn * 58.5), (200, 170, 110))
    rect(-68, sgn * 57 - 0.35, 68, sgn * 57 + 0.35, (230, 180, 20))
J = (40, 40, 50)
for x in LAY['bearing']['xJoints']: line((x, -YB), (x, YB), J, 3)
for y in LAY['bearing']['yJoints']: line((-70, y), (70, y), J, 3)
for sgn in (-1, 1):
    line((-70, sgn * YB), (70, sgn * YB), J, 3); line((-70, sgn * 60), (70, sgn * 60), J, 3)
    for x in LAY['service']['xJoints']: line((x, sgn * YB), (x, sgn * 60), J, 3)
rect(sp['x'] - sp['halfWidth'], -60, sp['x'] + sp['halfWidth'], 60, (120, 140, 170), J, 2)
dr.rectangle([P(-70, 60), P(70, -60)], outline=(20, 20, 20), width=3)
t = lambda x, y, s, f=fs, col=(25, 25, 25), a='mm': dr.text(P(x, y), s, fill=col, font=f, anchor=a)
t(-47.4, 23.75, '承载区 连续大板 31.6 × 47.5 m', fb); t(47.4, -23.75, '承载区 连续大板 31.6 × 47.5 m', fb); t(15.8, 23.75, '31.0 × 47.5', fs); t(-15.8, -23.75, '31.0 × 47.5', fs)
t(-66.6, 0, '端板\n6.8 m', fs); t(66.6, 0, '端板\n6.8 m', fs)
t(-40, 53.75, '检修带 12.5 m（支座内沿 y 47.5 收边），板缝对横框', fs); t(-40, -53.75, '检修带 12.5 m（支座内沿 y −47.5 收边），板缝对横框', fs)
t(3.5, 35, '拼接带 1.2 m\n对中央横框 x 0', fs, (40, 60, 120), 'lm'); t(30, 54.6, '黄线 y ±57（现装，不动）', fs, (150, 110, 0))
dr.text((ox, 20), '砾环中央泊位地坪分板（建议）  平面，站点米，+x 右，+y 北；泊位 140 × 120 m，顶 −1.65', fill=(20, 20, 20), font=fb)
dr.text((ox, 52), '深线 = 板缝（沿用现装缝宽 ≈ 0.23 m / 缝色）；棕框 = 现装 pad577 支座与 9 道横框（宽 1.2 m）；K-01 落脚区与黄线保持现状', fill=(70, 70, 70), font=fs)
for x in (-70, -63.2, -31.6, 0, 31.6, 63.2, 70): t(x, -61.5, ('%g' % x), fs, (90, 90, 90))
for y in (-60, -47.5, 0, 47.5, 60): dr.text((ox - 8, P(0, y)[1]), '%g' % y, fill=(90, 90, 90), font=fs, anchor='rm')
im.save(OPNG)
# safety line check: installed yellow pixels (r - b > 12, g - b > 6, r > 40) must be unchanged
a = np.asarray(Image.open(B).convert('RGB')).astype(int); d = np.asarray(Image.open(D).convert('RGB')).astype(int)
import math
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); yy, xx = np.mgrid[0:720, 0:1280]
dd = F_[None, None] + R_[None, None] * ((xx + .5 - 640) / f)[..., None] - U_[None, None] * ((yy + .5 - 360) / f)[..., None]
tt = (-1.63 - E[2]) / dd[..., 2]; px_ = E[0] + dd[..., 0] * tt; py_ = E[1] + dd[..., 1] * tt
onmark = (tt > 0) & (np.abs(px_) <= 68) & (np.abs(np.abs(py_) - 57.0) <= 0.35)
yel = onmark & (a[..., 0] - a[..., 2] > 12) & (a[..., 1] - a[..., 2] > 6) & (a[..., 0] > 40)     # visible yellow on the marking strip
ch = np.any(a != d, axis=2)
plates = {'bearing': {'zoneM': [140.0, 95.0], 'plates': [{'count': 4, 'sizeM': [31.6, 47.5]}, {'count': 4, 'sizeM': [31.0, 47.5]}, {'count': 4, 'sizeM': [6.8, 47.5], 'note': 'end plates beyond the outer frames'}],
                      'joints': {'x': [-63.2, -31.6, 31.6, 63.2], 'y': [0.0]}},
          'service': {'zoneM': [140.0, 12.5], 'eachSide': True, 'innerEdgeY': 47.5, 'plates': [{'count': 2, 'sizeM': [15.2, 12.5]}, {'count': 6, 'sizeM': [15.8, 12.5]}, {'count': 2, 'sizeM': [6.8, 12.5]}], 'joints': 'on the 9 support frame centre lines'},
          'splice': {'x': [-0.6, 0.6], 'sizeM': [1.2, 120.0], 'over': 'central support frame of pad577/baseN and baseS (x -0.6..0.6)'},
          'seam': {'widthM': 0.234, 'from': 'W10 deck seam (10 texels at 42.67 texels / m)', 'renderedDarknessVsInstalled': 'about 0.9 of the installed seam at the same screen distance'}}
out = {'dimensions': plates, 'yellowLineCheck': {'yellowPx': int(yel.sum()), 'changed': int((yel & ch).sum())}}
json.dump(out, open(OJS, 'w', encoding='utf-8'), indent=1, ensure_ascii=False); print('PLAN_OK', json.dumps(out['yellowLineCheck']))
