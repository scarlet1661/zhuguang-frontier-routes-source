# MAIN700 (Claude): scaled section through the lip and the review sheet (annotated, review only).
# Usage: python s1_sheet.py <tr dir> <photo.png> <sheet.png>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
TR, PH, OUT = sys.argv[1:4]; F = json.load(open(os.path.join(TR, 'fault.json'))); V = json.load(open(os.path.join(TR, 'views.json')))
FN = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22)
D = np.array(F['D']); v = np.array(F['viewRay']); SUN = np.array([0.8882, -0.1774, 0.4238]); SUN /= np.linalg.norm(SUN)
eu = np.array([0, 0, 1.0]) - D * D[2]; eu /= np.linalg.norm(eu); eh = np.cross(D, eu); fn = np.array(F['section']['chartDir']); U = eh * fn[0] + eu * fn[1]
S = np.array([[r[0], np.nan if r[1] is None else r[1], np.nan if r[2] is None else r[2]] for r in F['section']['depthAlongD']])
# ---- section: horizontal = depth along D (into the rock to the right), vertical = U (upper layer up); 1 m = 22 px
k = 22.0; W0, H0 = 820, 760; im = Image.new('RGB', (W0, H0), (247, 247, 244)); d = ImageDraw.Draw(im)
zc = np.nanmedian(S[:, 1]); pt = lambda dep, u: (300 + (dep - zc) * k, 400 - u * k)
for g in range(-14, 15, 2): d.line([pt(zc - 12, g), pt(zc + 16, g)], fill=(232, 232, 228))
rockb = [pt(a, u) for u, a in zip(S[:, 0], S[:, 1]) if not np.isnan(a)]; rocka = [pt(a, u) for u, a in zip(S[:, 0], S[:, 2]) if not np.isnan(a)]
d.polygon(rocka + [pt(zc + 16, S[-1, 0]), pt(zc + 16, S[0, 0])], fill=(214, 206, 190)); d.line(rockb, fill=(120, 120, 200), width=2); d.line(rocka, fill=(40, 40, 40), width=3)
dr = S[:, 2] - S[:, 1]; km = int(np.nanargmax(dr)); a0, a1, u0 = S[km, 1], S[km, 2], S[km, 0]
d.line([pt(a0, u0 - 0.6), pt(a1, u0 - 0.6)], fill=(200, 30, 30), width=2); d.text((pt(a0, u0)[0] + 4, pt(a0, u0)[1] + 18), '最大退入 %.2f m\n(沿 D)' % F['retreatMaxM'], fill=(200, 30, 30), font=FN)
def arrow(vec, lab, col):
    x, y = float(vec @ D), float(vec @ U); L = math.hypot(x, y); x, y = x / L, y / L; p0 = pt(zc - 10, 9); p1 = (p0[0] + 120 * x, p0[1] - 120 * y); d.line([p0, p1], fill=col, width=3); d.ellipse([p1[0] - 4, p1[1] - 4, p1[0] + 4, p1[1] + 4], fill=col); d.text((p1[0] + 6, p1[1] - 8), lab, fill=col, font=FS)
arrow(v, '相机视线', (30, 90, 200)); arrow(-SUN, '星光方向', (200, 140, 20))
d.text(pt(zc - 11, 13.5), '上层（保留原面）', fill=(60, 60, 60), font=FN); d.text(pt(zc - 11, -9), '下层（向里退）', fill=(60, 60, 60), font=FN)
d.text(pt(zc + 2, 3), '前唇：上层外缘\n挡住后侧断面', fill=(150, 30, 20), font=FN)
d.line([pt(zc + 10, -12.5), pt(zc + 15, -12.5)], fill=(0, 0, 0), width=3); d.text((pt(zc + 10, -12.5)[0], pt(zc + 10, -12.5)[1] + 4), '5 m', fill=(0, 0, 0), font=FS)
d.text((20, 8), '穿过前唇的剖面（过最大退入点 (%.1f, %.1f, %.1f) m，垂直断层线；横向 = 退入方向 D，1 m = 22 px）' % tuple(F['retreatMaxAtSiteM']), fill=(20, 20, 20), font=FN)
d.text((20, 30), '蓝细线 = 原岩面；黑粗线 = 断层后；D = 视线向上偏 %.0f°，所以断面背向相机' % F['params']['tiltUpDeg'], fill=(20, 20, 20), font=FS)
im.save(os.path.join(TR, 'section.png'))
# ---- sheet
ph = Image.open(PH).convert('RGB'); gb = Image.open(os.path.join(TR, 'approach-near_grey_before_720.png')); ga = Image.open(os.path.join(TR, 'approach-near_grey_after_720.png')); ra = Image.open(os.path.join(TR, 'approach-near_real-ratio_after_720.png'))
SH = Image.new('RGB', (1840, 1580), (245, 245, 242)); d = ImageDraw.Draw(SH)
d.text((20, 10), 'MAIN700 砾环进港左壁斜向断层 · MAIN698 approach-near 720p 原机位（CPU 单灰 + 实拍比值合成；标注仅供审阅）', fill=(20, 20, 20), font=FB)
for j, (g, lab) in enumerate(((gb, '单灰 前（全帧 50%）'), (ga, '单灰 后（全帧 50%）'))):
    SH.paste(g.resize((640, 360)), (20 + j * 660, 50)); d.text((20 + j * 660, 414), lab, fill=(30, 30, 30), font=FN)
box = (100, 130, 330, 450)
for j, (g, lab) in enumerate(((gb, '单灰前 1 倍'), (ga, '单灰后 1 倍'), (ph, '实拍前 1 倍'), (ra, '实拍比值合成后 1 倍'))):
    SH.paste(g.crop(box), (20 + j * 250, 450)); d.text((20 + j * 250, 774), lab, fill=(30, 30, 30), font=FS)
z = (150, 250, 300, 340)
for j, (g, lab) in enumerate(((ph, '实拍前 3 倍'), (ra, '实拍后 3 倍'))):
    SH.paste(g.crop(z).resize((450, 270), Image.NEAREST), (1020, 450 + j * 300)); d.text((1480, 450 + j * 300), lab, fill=(30, 30, 30), font=FS)
SH.paste(im, (20, 800))
fs = F['farSilhouette']
txt = ['预检：星光和视线只差 %.1f°（星光几乎在相机身后），范围 433–507 m，2.6–3.0 px/m；范围在岩面内部、29 条周界边锁定，外轮廓不能变。' % F['sunViewDeg'],
       '试件：107 面细分到 ≤ 0.6 m，一条倾 28° 的断层线斜穿后在一端收住；线下各点沿 D（视线向上偏 25°）往岩体里退，周界 9 m 内收回 0，',
       '  断面因此背向相机。最大退入 %.2f m，在站点 (%.1f, %.1f, %.1f) m；周界顶点移动 0，只往岩内退，不外凸。' % (F['retreatMaxM'], *F['retreatMaxAtSiteM']),
       '原大：单灰里多出一道弯月形投影暗带（亮度变化 > 20 的像素 %d 个），下层退入后和原面一样亮；下层采样点只有 %d / %d 被前唇遮住。' % (V['greyChangedPx>20'], F['lowerLayerSamplesHiddenByLip'], F['lowerLayerSamples']),
       '  放到实拍纹理上只剩一条暗线（变暗 > 20 的像素 %d 个，变亮 0），读不出上下两层的前后关系。' % V['realDarkerPx>20'],
       '原因：星光与视线几乎同向，平行于原面的下层同样亮，断面背光又看不到，只有前唇投影露出一条细缝；加大退入只会把暗线加粗。',
       '结论：只能看见暗线，按简报本版收口，不交 FBX。',
       '备用：2.04 km 进港镜头（approach-far）在范围投影窗口内 4×4 采样，剪影前后 %d / %d，变化 %d，剪影不变。' % (fs['subSamplesBefore'], fs['subSamplesAfter'], fs['changed'])]
y = 1050
for t in txt:
    while t:
        d.text((860, y), t[:56], fill=(150, 30, 20), font=FS); t = t[56:]; y += 24
    y += 6
SH.save(OUT); print('SHEET_OK')
