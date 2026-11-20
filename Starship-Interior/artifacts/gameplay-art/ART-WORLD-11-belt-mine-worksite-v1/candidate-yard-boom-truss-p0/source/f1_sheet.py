# MAIN701 (Claude): truss elevation (in the truss plane, true scale) and the review sheet (annotated, review only).
# Usage: python f1_sheet.py <work dir> <tr dir> <photo.png> <sheet.png>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
WK, TR, PH, OUT = sys.argv[1:5]; sys.dont_write_bytecode = True; sys.path.insert(0, WK); import c0_common as C
J = json.load(open(os.path.join(TR, 'truss.json'))); CL = json.load(open(os.path.join(TR, 'clearance.json'))); VW = json.load(open(os.path.join(TR, 'views.json')))
RB = json.load(open(os.path.join(TR, 'SM_W11_BeltYard_StorageYard_Truss701_readback.json'))); M = np.load(os.path.join(TR, 'truss.npz')); TRI = M['TRI']
FN = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22)
Y = C.Yard(); H = np.array([-32.0, -71.0, 38.45]); ax = np.array(J['boomAxis']); up = np.array(J['trussPlaneUp'])
to2 = lambda P: np.stack([(P - H) @ ax, (P - H) @ up], -1)
k = 13.0; W0, H0 = 900, 330; im = Image.new('RGB', (W0, H0), (247, 247, 244)); d = ImageDraw.Draw(im); pt = lambda a, b: (40 + (a + 4) * k, 150 - b * k)
def poly(T_, fill, outline):
    for t in T_: d.polygon([pt(*q) for q in to2(t)], fill=fill, outline=outline)
poly(Y.P[48:60], (90, 90, 90), (60, 60, 60)); poly(Y.P[444:468], (110, 110, 110), (70, 70, 70)); poly(Y.P[C.BOOM], (200, 150, 60), (150, 100, 30)); poly(Y.P[480:504], (80, 80, 80), (50, 50, 50))
poly(TRI, (225, 120, 40), (170, 70, 20))
L0, L1 = to2(np.array(J['lowerHeelSiteM'])), to2(np.array(J['lowerEndSiteM']))
d.text(pt(L0[0] - 3, L0[1] - 1.5), '下弦起点（立柱角）\n深 %.1f m' % J['depthAtHeelM'], fill=(150, 30, 20), font=FS); d.text(pt(L1[0] - 4, L1[1] - 1.4), '下弦末节点 s 0.84\n收口杆接上弦 s 0.95', fill=(150, 30, 20), font=FS)
d.text(pt(56, 12), '吊绳 / 吊钩', fill=(60, 60, 60), font=FS); d.text(pt(-3, 9), '转座', fill=(60, 60, 60), font=FS)
d.line([pt(40, -9), pt(50, -9)], fill=(0, 0, 0), width=3); d.text(pt(40, -9.3), '10 m', fill=(0, 0, 0), font=FS)
d.text((10, 6), '桁架立面（在主臂竖直面内，真比例 1 m = 13 px；橙 = 新增下弦与斜撑，黄 = 现有主臂 / 上弦）', fill=(20, 20, 20), font=FN)
im.save(os.path.join(TR, 'elevation.png'))
ph = Image.open(PH).convert('RGB'); af = Image.open(os.path.join(TR, 'mouth_after_720.png')).convert('RGB')
SH = Image.new('RGB', (1840, 1480), (245, 245, 242)); d = ImageDraw.Draw(SH)
d.text((20, 10), 'MAIN701 砾环南堆场吊机主臂 · Beacon666 mouth 720p 雪鸮驾驶座 180 m 原机位（后图：CPU 合成，新件取主臂同位置的实拍颜色；标注仅供审阅）', fill=(20, 20, 20), font=FB)
for j, (g, lab) in enumerate(((ph, '前（原图）全帧 50%'), (af, '后 全帧 50%'))):
    SH.paste(g.resize((640, 360)), (20 + j * 660, 50)); d.text((20 + j * 660, 414), lab, fill=(30, 30, 30), font=FN)
box = (880, 95, 1260, 300)
for j, (g, lab) in enumerate(((ph, '前 1 倍'), (af, '后 1 倍'))):
    SH.paste(g.crop(box), (20 + j * 400, 450)); d.text((20 + j * 400, 660), lab, fill=(30, 30, 30), font=FS)
z = (910, 105, 1220, 250)
SH.paste(af.crop(z).resize((930, 435), Image.NEAREST), (820, 450)); d.text((1760, 450), '后 3 倍', fill=(30, 30, 30), font=FS)
SH.paste(im, (20, 900))
txt = ['做法：现有直梁作上弦；下弦从立柱角（转座下 5.1 m）起，向吊头收拢到 s 0.84 的节点（上弦下 2.4 m），再用收口杆接到 s 0.95 的上弦底；',
       '  4 根大斜撑锯齿连接（上弦 s 0.04 / 0.40 / 0.76，下弦 s 0.22 / 0.58）；下弦 1.2 m 方、斜撑 0.8 m 方，槽 1 = MI_AGP006_HazardAmber，共 72 三角。',
       '原大：约 4.0–4.9 px/m；开孔透出后面暗岩，下弦起点落在立柱上、末端在收口杆折点接回主臂，1 倍可辨；新件 %d px（覆盖 ≥ 50%%）。' % VW['trussPxCov50'],
       '注意：画面很暗，主臂亮度中位 %.1f、背景 %.1f；新件颜色借主臂同位置的实拍 35%% 分位色，引擎实拍可能更暗，以工程实拍为准。' % (VW['boomLumMedian'], VW['backgroundLumMedianInWindow']),
       '保留：转座、吊绳、吊钩、箱堆与位置不动；与吊绳最近 %.1f m、吊钩 %.1f m；只嵌入立柱（下弦根）和主臂（各杆端），不碰其它件。' % (J['clearance']['ropeMinM'], J['clearance']['hookMinM']),
       '备用（只读）：新增下弦离箱堆顶最近 %.2f m（箱顶 (%.1f, %.1f, %.1f)），离现有横梁最近 %.2f m（立柱顶旁 (%.1f, %.1f, %.1f)）；' % (CL['lowerChord_containerTops']['minM'], *CL['lowerChord_containerTops']['partPointSiteM'], CL['lowerChord_yardCrossbeams']['minM'], *CL['lowerChord_yardCrossbeams']['partPointSiteM']),
       '  含斜撑时离横梁最近 %.2f m（第一根斜撑上端）；离其它现装行 %.1f m（%s）。' % (CL['yardCrossbeams']['minM'], CL['otherInstalledRows']['minM'], CL['otherInstalledRows']['row']),
       'FBX：LOD2 原 900 面逐值保留（位置、法线、UV、材质读回一致），追加 72 面 → 972 面；名为 SM_W11_BeltYard_StorageYard_Truss701，只作砾环 reuse02 私有显示件。']
y = 1250
for t in txt:
    d.text((20, y), t, fill=(150, 30, 20), font=FS); y += 26
SH.save(OUT); print('SHEET_OK')
