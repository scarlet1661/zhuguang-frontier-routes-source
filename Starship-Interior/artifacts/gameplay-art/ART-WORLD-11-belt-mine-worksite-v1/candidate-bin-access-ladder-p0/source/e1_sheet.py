# MAIN691 review sheet (Claude, annotated, review only). Usage: python e1_sheet.py <before.png> <after.png> <plan.png> <trial.json> <route.json> <out.png>
import sys, json
from PIL import Image, ImageDraw, ImageFont
BF, AF, PL, TJ, RJ, OUT = sys.argv[1:7]; T = json.load(open(TJ)); R = json.load(open(RJ, encoding='utf-8'))
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17)
b = Image.open(BF).convert('RGB'); a = Image.open(AF).convert('RGB')
SH = Image.new('RGB', (1840, 1380), (245, 245, 242)); d = ImageDraw.Draw(SH)
d.text((20, 10), 'MAIN691 砾环南侧矿仓上桥通路 · MAIN665 泊位 berth-wide 720p 原机位（后图：011 仓壁笼梯单灰 CPU 合成，未加灯光；标注仅供审阅）', fill=(20, 20, 20), font=F)
full = a.copy(); g = ImageDraw.Draw(full); x0, y0, x1, y1 = T['screen']['bbox']; g.rectangle([x0 - 4, y0 - 4, x1 + 4, y1 - 1], outline=(255, 40, 40), width=3); SH.paste(full.resize((640, 360)), (20, 50))
d.text((20, 414), '后图整帧 50%（红框为笼梯）', fill=(30, 30, 30), font=FS)
box = (760, 380, 1060, 720)
for j, (im, lab) in enumerate(((b, '前（原图）1 倍'), (a, '后 1 倍'))):
    SH.paste(im.crop(box), (680 + j * 320, 50)); d.text((680 + j * 320, 394), lab, fill=(30, 30, 30), font=FS)
z = (860, 470, 960, 720); SH.paste(a.crop(z).resize((300, 750), Image.NEAREST), (1330, 50)); d.text((1640, 50), '后 3 倍\n(860–960,\n470–720)', fill=(30, 30, 30), font=FS)
SH.paste(Image.open(PL), (20, 450))
c = T['checks']; v = R['berthWideVisibility']; L = R['legs']
txt = ['现状：现装 008 甲板到 011/012 仓顶之间没有梯、楼梯或平台；仓壁 z 3.05→26.05 竖直，桥的两端坡道只落在仓顶。断点在泊位原机位里',
       '  只看得到上段：011 迎镜仓壁可见 z ≈ 19.5–26 m，地面段（泊位南沿台阶、甲板、仓间通道）都在画框之外。',
       '起点：泊位坪南沿 (66, −60, −1.65) 下 0.40 m 台阶到 belt_mine/008（z −2.05），经 011/012 之间（离仓脚柱 ≥ %.2f m）走 %.1f m 到梯脚。' % (R['walkClearOfBinLegsM'], L[1]['planM'] + L[2]['planM'] + L[3]['planM']),
       '试件：belt_mine/011 仓壁 −15° 面上、向 0° 角 1.6 m，一架带护笼的直爬梯；梯脚 (%.2f, %.2f, −2.05)，梯身升 28.1 m 到仓檐 26.05，' % tuple(R['path'][3]['siteM'][:2]),
       '  梯梃再高 1.10 m 后向内弯过檐口落到仓顶 (z 26.24)；20 组墙撑每 2.4 m 一层，入墙 1 cm；%d 三角，组 rail / girder 对应桥的护栏 / 支撑两槽。' % T['triangles'],
       '  梯顶到上桥点（坡道尖 x 76.15）仓顶步行 %.2f m；坡道 0.85 m 升 %.2f m 到桥面 27.25，净宽 1.53 m，栏高 1.10 m。' % (L[5]['planM'], R['bridgeBoarding']['riseM'][0]),
       '检查：%s 个盒体外法线正确；墙撑入墙 ≤ %.2f cm，弯头入仓顶 ≤ %.1f cm，脚板入甲板 1 cm；护笼离檐口外沿 %.1f cm；未碰桥、012 与其它件。' % (c['boxesOutward'], c['maxWallEmbedM'] * 100, c['maxRoofEmbedM'] * 100, c['minGapCageToEaveLipM'] * 100),
       '原大：笼梯在 720p 可见 z %.1f–%.1f m（约 %.0f px/m），覆盖 %.0f px，仓壁上能读出梯梃、横档、护笼箍与翻檐扶手，梯顶紧挨桥端；梯脚和地面路线看不到。' % (T['screen']['visibleZ'][0], T['screen']['visibleZ'][1], T['screen']['pxPerMetreAtWall'], T['screen']['coveredPx']),
       '限制：CPU 单灰合成，无引擎材质、灯光与阴影；实际 28 m 单跑笼梯按工业规范需分段并加歇脚平台（隐藏在画框下方，可由工程另定），本版未做。']
for i, t in enumerate(txt): d.text((20, 1124 + i * 27), t, fill=(150, 30, 20), font=FS)
SH.save(OUT); print('SHEET_OK')
