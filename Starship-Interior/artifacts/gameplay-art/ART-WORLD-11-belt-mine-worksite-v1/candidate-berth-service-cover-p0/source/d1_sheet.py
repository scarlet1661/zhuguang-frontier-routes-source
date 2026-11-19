# MAIN670 review sheet (Claude, annotated, review only): the full 720p after frame with the boundary segment and the cover marked, native 1x and 6x crops
# before / after, and the measured facts (step, hidden band, cover / frame pixels). Usage: python d1_sheet.py <est dir> <build report> <estimate json> <out png>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ED, BR, EJ, OUT = sys.argv[1:5]; R = json.load(open(BR, encoding='utf-8')); E = json.load(open(EJ))
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18)
b = Image.open(os.path.join(ED, 'berth-wide_before_720.png')).convert('RGB'); a = Image.open(os.path.join(ED, 'berth-wide_after_720.png')).convert('RGB')
W = 1500; SH = Image.new('RGB', (W, 44 + 360 + 30 + 54 + 12 + 162 + 60), (245, 245, 242)); dr = ImageDraw.Draw(SH)
dr.text((20, 10), 'MAIN670 砾环泊位检修带可拆盖面 · berth-wide 720p（同机位、同曝光；后图为 CPU 估算）', fill=(20, 20, 20), font=F)
full = a.copy(); d2 = ImageDraw.Draw(full); pc = np.array(E['projectedCorners']); x0, y0 = pc.min(0) - 4; x1, y1 = pc.max(0) + 4
d2.rectangle([x0, y0, x1, y1], outline=(255, 40, 40), width=2); d2.line([(0, 372), (520, 284)], fill=(40, 200, 255), width=1)
SH.paste(full.resize((640, 360)), (20, 44)); dr.text((670, 50), '左：后图全帧（缩至 50%）。红框 = 盖面位置；', fill=(30, 30, 30), font=FS); dr.text((670, 76), '青线 = 所选边界段（泊位板北缘 / 黄线，y ≈ 60 m）。', fill=(30, 30, 30), font=FS)
facts = ['泊位板顶 z −1.65 m，009 甲板顶 −2.05 m：高差 0.40 m，', '  立面朝北、背向相机；', '板缘挡住其后约 1.8–2.3 m 甲板（可见自 y ≈ 61.8 m），', '  到门架轨道（y ≈ 68.5 m）可见带约 6.7 m。',
         '盖面承载在 009 甲板板体上（顶 −2.05、底 −4.20 m）；', '  显示件只高出 0.4–1.2 cm，碰撞与行走面仍为 −2.05 m。', '泊位板底座 PadBaseN 在 y +53 m，不在此段。',
         '盖板 %.1f × %.1f m，接缝 %.0f cm，座框 %.0f cm；' % (*R['dimensionsM']['cover'], R['dimensionsM']['seam'] * 100, R['dimensionsM']['frame'] * 100),
         '  外形 %.1f × %.1f m，两个吊装孔 %.1f × %.1f m。' % (*R['dimensionsM']['outer'], *R['dimensionsM']['liftSlots']['size']),
         '原大投影：外形约 %d × %d px；' % (int(round(pc[:, 0].max() - pc[:, 0].min())), int(round(pc[:, 1].max() - pc[:, 1].min()))), '  座框侧边约 3 px、前后边约 1.4 px。']
for i, t in enumerate(facts): dr.text((670, 112 + i * 26), t, fill=(150, 30, 20), font=FS)
box = (60, 318, 220, 372); w, h = box[2] - box[0], box[3] - box[1]; y = 44 + 360 + 14
for j, (im, lab) in enumerate(((b, '前（原图）'), (a, '后'))):
    c = im.crop(box); x = 20 + j * (w * 3 + 60)
    dr.text((x, y), lab + '：上 原大 1 倍，下 3 倍最近邻（仅说明）', fill=(30, 30, 30), font=FS)
    SH.paste(c, (x, y + 28)); SH.paste(c.resize((w * 3, h * 3), Image.NEAREST), (x, y + 28 + h + 10))
SH.save(OUT); print('SHEET_OK', SH.size)
