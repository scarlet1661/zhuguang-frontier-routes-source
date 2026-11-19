# MAIN685 review sheet (Claude, annotated, review only): full after frame (50 %) with the MAIN686 patch and the reel marked, native 1x and 6x crops before /
# after, and the measured facts. Usage: python d1_sheet.py <cmp dir> <trial json> <composite json> <out png>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
CM, TJ, CJ, OUT = sys.argv[1:5]; T = json.load(open(TJ)); C = json.load(open(CJ))
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17)
b = Image.open(os.path.join(CM, 'haven-glass_before_720.png')).convert('RGB'); a = Image.open(os.path.join(CM, 'haven-glass_after_720.png')).convert('RGB')
SH = Image.new('RGB', (1720, 880), (245, 245, 242)); d = ImageDraw.Draw(SH)
d.text((20, 10), 'MAIN685 / MAIN686 启明港货运机库壁挂岸电卷盘 · haven-glass 720p 同机位（后图为 CPU 比值合成；标注仅供审阅）', fill=(20, 20, 20), font=F)
full = a.copy(); g = ImageDraw.Draw(full); patch = [(1073.9, 366.5), (1163.8, 372.8), (1167.6, 332.2), (1077.0, 327.8)]; g.polygon(patch, outline=(255, 170, 0)); g.rectangle([1083, 329, 1170, 373], outline=(255, 40, 40), width=2)
SH.paste(full.resize((640, 360)), (20, 46)); d.text((670, 50), '左：后图全帧 50%。橙框 = MAIN686 可挂墙范围（X 1050–1440，Z −135–65）；红框 = 卷盘组。', fill=(30, 30, 30), font=FS)
box = (1060, 315, 1180, 385); w, h = box[2] - box[0], box[3] - box[1]
for j, (im, lab) in enumerate(((b, '前（原图）'), (a, '后'))):
    x = 670 + j * 400; c = im.crop(box); SH.paste(c, (x, 90)); d.text((x + w + 10, 90), lab + ' 1 倍', fill=(30, 30, 30), font=FS); SH.paste(c.resize((w * 3, h * 3), Image.NEAREST), (x, 90 + h + 12))
SH.paste(a.crop(box).resize((w * 6, h * 6), Image.NEAREST), (20, 430)); d.text((20 + w * 6 + 12, 430), '后 6 倍最近邻（仅说明）', fill=(30, 30, 30), font=FS)
e = T['envelopeWorldCm']; px = T['visiblePx']
L = ['构成：赭黄后挡板 + 开口前挡板（外圈 + 3 根辐条 + 轴帽，wmat_0011）；', '  深色电缆满绕（绕线圈 + 前端同心圈，wmat_0002）；深色轮毂 / 支架 / 插头座（wmat_0009）；',
     '  盘底引出电缆沿墙 0.8–1 m 到插头座，赭色插头握把离地 117.5 cm（地面 z −163.5）。',
     '包络（世界 cm）：x %.1f–%.1f，y %.1f–%.1f（离墙 ≤ 58 cm），z %.1f–%.1f；%d 三角。' % (e['xCm'][0], e['xCm'][1], e['yCm'][0], e['yCm'][1], e['zCm'][0], e['zCm'][1], T['triangles']),
     '净距：港名牌板下沿 z 180（约 1.6 m）；右侧立柱 x 1777（约 3.7 m）；船头约 20 m；地面标线带 y −2250 外。',
     '原大可见像素：电缆 %d、挡板 %d、轮毂 %d、插头座 %d、插头 %d；' % (px['cable'], px['flange'], px['hub'], px['holster'], px['plug']),
     '  合成亮度：墙 %.1f，挡板 %.1f，电缆 %.1f，插头 %.1f，插头座 %.1f。' % (C['wallAround'], C['flange']['lumAfter'], C['cable']['lumAfter'], C['plug']['lumAfter'], C['holster']['lumAfter']),
     '读法：原大是一只赭黄卷盘满绕深色电缆，线头引到旁边座上的赭色插头 → 交件。',
     '弱点：同心绕线纹在 1 倍下分不出；3 根辐条略像方向盘；CPU 光照为四盏高位灯近似，需实拍确认。']
for i, t in enumerate(L): d.text((20 + w * 6 + 30 if i < 0 else 760, 430 + 30 + i * 30), t, fill=(150, 30, 20), font=FS)
SH.save(OUT); print('SHEET_OK')
