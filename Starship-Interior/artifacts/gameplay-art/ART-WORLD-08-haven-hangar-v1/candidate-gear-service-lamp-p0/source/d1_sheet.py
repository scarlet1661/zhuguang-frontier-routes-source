# MAIN690 review sheet (Claude, annotated, review only): full after frame 50 % with the lamp boxed, native 1x and 4x crops before / after with the head /
# base witness points, and the facts. Usage: python d1_sheet.py <cmp dir> <trial json> <composite json> <out png>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
CM, TJ, CJ, OUT = sys.argv[1:5]; T = json.load(open(TJ)); C = json.load(open(CJ))
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17)
b = Image.open(os.path.join(CM, 'gear-stock_before_720.png')).convert('RGB'); a = Image.open(os.path.join(CM, 'gear-stock_after_720.png')).convert('RGB')
SH = Image.new('RGB', (1720, 900), (245, 245, 242)); d = ImageDraw.Draw(SH)
d.text((20, 10), 'MAIN690 启明港红隼前脚架落地检修灯 · gear-stock 720p 同机位（后图为 CPU 比值合成，未加灯光；标注仅供审阅）', fill=(20, 20, 20), font=F)
full = a.copy(); g = ImageDraw.Draw(full); g.rectangle([765, 500, 815, 575], outline=(255, 40, 40), width=2); SH.paste(full.resize((640, 360)), (20, 46))
box = (740, 440, 840, 590); w, h = box[2] - box[0], box[3] - box[1]; Z = 4
for j, (im, lab) in enumerate(((b, '前（原图）'), (a, '后'))):
    x = 680 + j * 520; c = im.crop(box); SH.paste(c, (x, 46)); d.text((x + w + 10, 46), lab + '：左 1 倍，右 4 倍', fill=(30, 30, 30), font=FS)
    big = c.resize((w * Z, h * Z), Image.NEAREST)
    if j == 1:
        gg = ImageDraw.Draw(big)
        for (px, py), lab2 in ((T['headPx'], '灯头 (791, 525)'), (T['basePx'], '底座 (790, 567)')):
            X, Y = (px - box[0]) * Z, (py - box[1]) * Z; gg.ellipse([X - 6, Y - 6, X + 6, Y + 6], outline=(255, 40, 40), width=2); gg.text((X + 10, Y - 10), lab2, fill=(255, 40, 40), font=FS)
    SH.paste(big, (x + w + 10, 72))
px = T['visiblePx']; e = T['envelopeWorldCm']
L = ['构成：三脚架（1 腿朝后、2 腿前外，赭 wmat_0011）+ 深色脚垫 / 轮毂 / U 形叉架 / 前大后小灯壳 + 散热片（wmat_0009）+ 赭色遮光檐与提手；', '  透光面单列 wmat_0008（机库灯具发光材质）；%d 三角。底座 (700, 750, −163) cm，发光面中心 (700, 750, −73)，光轴 (−0.3576, −0.9327, −0.0468)。' % T['triangles'],
     '外包络（世界 cm）：x %.1f–%.1f，y %.1f–%.1f，z %.1f–%.1f；离船体平面 %.1f m，离登船通行区 %.1f m；透光面 13.3° 光锥内 %d 条射线被自身遮挡 %d 条。' % (e['xCm'][0], e['xCm'][1], e['yCm'][0], e['yCm'][1], e['zCm'][0], e['zCm'][1], T['clearance']['toK01PlanCm'] / 100, T['clearance']['toWalkZoneXCm'] / 100, T['selfShadow']['rays'], T['selfShadow']['blocked']),
     '原大可见像素：灯壳 %d、叉架 %d、遮光檐 %d、三脚架 %d、脚垫 %d、散热片 %d、提手 %d、透光面 %d；合成亮度：遮光檐 %.0f、三脚架 %.0f、灯壳 %.0f，周围地面 %.0f。' % (px['housing'], px['yoke'], px['visor'], px['tripod'], px['foot'], px['fins'], px['handle'], px['lens'], C['visor']['lumAfter'], C['tripod']['lumAfter'], C['housing']['lumAfter'], C['floorAround']),
     '读法：原大能认出前脚架下方一盏落地三脚架灯，落地关系清楚（三脚 + 投影）；', '  但相机在光轴背后约 %.0f°，透光面不可见，单靠造型只看到灯头背面，"朝哪照"需工程开灯实拍以脚架光斑确认。' % T['cameraVsAxisDeg']]
for i, t in enumerate(L): d.text((20, 690 + i * 30), t, fill=(150, 30, 20), font=FS)
SH.save(OUT); print('SHEET_OK')
