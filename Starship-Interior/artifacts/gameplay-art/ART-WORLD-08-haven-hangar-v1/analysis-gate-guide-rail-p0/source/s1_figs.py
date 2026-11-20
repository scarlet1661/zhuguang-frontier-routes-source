# MAIN699 (Claude): figures — side section of the trial rail / guide seat at the -x gate jamb (cut y = -1355, looking -y), a plan of the gate
# corner with closed / open leaf, and the labelled haven-glass photo; plus the review sheet. All annotated, review only.
# Usage: python s1_figs.py <photo.png> <after.png> <trial.json> <lum.json> <out dir> <sheet.png>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
PH, AF, TJ, LJ, OUT, SHEET = sys.argv[1:7]; T = json.load(open(TJ)); LU = json.load(open(LJ)); EF = LU['jamb']
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22)
G1, G2, DK, OC, LT = (150, 154, 154), (110, 114, 114), (60, 64, 64), (200, 170, 90), (200, 230, 240)
# ---- section: horizontal axis = UE x (hall to the right), vertical = z; 1 cm = 4 px; window x -4880..-4680, z -200..-50
sec = Image.new('RGB', (900, 720), (247, 247, 244)); d = ImageDraw.Draw(sec); k = 4.0
pt = lambda x, z: (40 + (x + 4880) * k, 680 - (z + 200) * k)
def R(x0, z0, x1, z1, fill, outline=(40, 40, 40)): d.rectangle([pt(x0, z1), pt(x1, z0)], fill=fill, outline=outline)
R(-4880, -200, -4680, -163, (215, 210, 196)); d.text(pt(-4700, -172), '地坪 z −163', fill=(60, 60, 60), font=FS)
R(-4870, -163, -4835, -50, (225, 225, 220), (120, 120, 120)); R(-4765 + 0.01, -163, -4730, -50, (238, 238, 234), (170, 170, 170))
d.text(pt(-4878, -58), '固定门框 00568\n(切面后方，y < −1400)', fill=(90, 90, 90), font=FS)
R(-4835, -170, -4765, -50, DK); d.text(pt(-4832, -60), '门扇 00584\n(828 组)', fill=(240, 240, 240), font=FS)
R(-4762, -164, -4733, -161, G1); R(-4752, -161, -4743, -149, G1)                      # rail base + head
R(-4764, -164, -4755, -88, G2); R(-4740, -164, -4731, -88, G2); R(-4764, -147, -4731, -88, G2)   # seat cheeks + bridge
R(-4724, -155, -4696, -50, LT, (120, 150, 170)); d.text(pt(-4722, -60), '灯带\n00615', fill=(40, 70, 90), font=FS)
d.text(pt(-4763, -66), '导向座\n(两颊+上桥)', fill=(30, 30, 30), font=FS); d.text(pt(-4740, -176), '导轨 9×12 cm\n底板 29 cm', fill=(30, 30, 30), font=FS)
for x in (-4835, -4765, -4730, -4696):
    d.line([pt(x, -200), pt(x, -192)], fill=(80, 80, 80)); d.text((pt(x, -200)[0] - 20, pt(x, -200)[1] + 2), str(x), fill=(80, 80, 80), font=FS)
d.text((40, 8), '侧剖（切在 y −1355，向 −y 看；门扇滑动方向 = 垂直纸面向里，−y）  1 cm = 4 px', fill=(20, 20, 20), font=F)
d.text((40, 30), '咬合：导轨头 9 cm 落在导向座 13 cm 宽、15 cm 高的槽里；导向座贴着固定门框露在库内的 35 cm 端面，离门扇扫掠 1 cm、离灯带 6 cm', fill=(20, 20, 20), font=FS)
sec.save(os.path.join(OUT, 'section.png'))
# ---- plan: x -5000..-4600 (hall to the right), y -3000..+200 (up = +y); 1 m = 30 px
pl = Image.new('RGB', (520, 1060), (247, 247, 244)); d = ImageDraw.Draw(pl); s = 0.30
pp = lambda x, y: (60 + (x + 5000) * s, 40 + (200 - y) * s)
def RP(x0, y0, x1, y1, fill, outline=(40, 40, 40), w=1): d.rectangle([pp(x0, y1), pp(x1, y0)], fill=fill, outline=outline, width=w)
RP(-4870, -2400, -4730, -1400, (225, 225, 220)); RP(-4885, -2900, -4715, -2400, (225, 225, 220)); RP(-4730, -3000, -4600, -2400, (205, 205, 200))
RP(-4835, -1400, -4765, 0, DK); RP(-4835, -2820, -4765, -1420, None, (200, 40, 40), 2)
RP(-4762, -1400, -4733, -2, G1, (90, 90, 90)); RP(-4764, -1405, -4730, -1310, G2); RP(-4724, -1431, -4696, -1409, LT, (90, 120, 140))
d.line([pp(-4800, -300), pp(-4800, -1250)], fill=(200, 40, 40), width=3); d.polygon([pp(-4820, -1200), pp(-4780, -1200), pp(-4800, -1300)], fill=(200, 40, 40))
d.text(pp(-4690, -250), '门扇 828 关闭位\n开门沿 −y 滑 1420 cm\n（红箭头）', fill=(200, 40, 40), font=F); d.text(pp(-4690, -2000), '开门后门扇藏进\n固定门框（红框）', fill=(200, 40, 40), font=F)
d.text(pp(-4690, -1650), '固定门框 00568', fill=(60, 60, 60), font=F); d.text(pp(-4690, -1440), '灯带 00615', fill=(40, 70, 90), font=F); d.text(pp(-4690, -800), '导轨（试）在门扇\n库内一侧地面', fill=(60, 60, 60), font=F)
d.text(pp(-4690, -1300), '导向座（试）', fill=(60, 60, 60), font=F)
d.text((10, 8), '平面（UE cm，库内在右；相机在右上方远处）', fill=(20, 20, 20), font=F)
for y in (0, -1400, -2400, -2820): d.text((4, pp(-5000, y)[1] - 8), str(y), fill=(90, 90, 90), font=FS)
pl.save(os.path.join(OUT, 'plan.png'))
# ---- labelled photo crop
ph = Image.open(PH).convert('RGB'); c = ph.crop((0, 60, 360, 420)).resize((720, 720), Image.LANCZOS); d = ImageDraw.Draw(c)
d.text((40, 300), '活动门扇 wpart_00584（828 组）', fill=(255, 210, 120), font=F); d.text((40, 120), '门扇横带 00593', fill=(255, 210, 120), font=FS); d.text((40, 440), '门扇横带 00587', fill=(255, 210, 120), font=FS)
d.text((452, 300), '灯带 00615\n= 活动门边\n(门扇边 y −1400)', fill=(140, 220, 255), font=F); d.text((470, 120), '固定门框 00568', fill=(220, 220, 220), font=F)
d.line([(160, 560), (390, 560)], fill=(255, 80, 80), width=4); d.polygon([(390, 548), (390, 572), (420, 560)], fill=(255, 80, 80)); d.text((150, 575), '开门：门扇向灯带方向滑入固定门框（−y）', fill=(255, 120, 120), font=F)
c.save(os.path.join(OUT, 'photo-labelled.png'))
# ---- sheet
b = Image.open(PH).convert('RGB'); a = Image.open(AF).convert('RGB')
SH = Image.new('RGB', (1840, 1830), (245, 245, 242)); d = ImageDraw.Draw(SH)
d.text((20, 10), 'MAIN699 启明港 −x 端闸门左扇导轨试件 · Access698 haven-glass 720p 原机位（后图为单灰 CPU 合成，未加光；标注仅供审阅）', fill=(20, 20, 20), font=FB)
SH.paste(c.resize((560, 560)), (20, 50)); d.text((20, 614), '原图左侧放大 2×（标注）', fill=(30, 30, 30), font=FS)
box = (0, 260, 300, 370)
for j, (im, lab) in enumerate(((b, '前（原图）1 倍'), (a, '后（单灰，高估对比）1 倍'))):
    SH.paste(im.crop(box), (600, 50 + j * 140)); d.text((910, 50 + j * 140), lab, fill=(30, 30, 30), font=FS)
z = (110, 290, 240, 355)
for j, (im, lab) in enumerate(((b, '前 4 倍'), (a, '后 4 倍'))):
    SH.paste(im.crop(z).resize((520, 260), Image.NEAREST), (600 + j * 540, 340)); d.text((600 + j * 540, 604), lab, fill=(30, 30, 30), font=FS)
SH.paste(Image.open(os.path.join(OUT, 'section.png')), (20, 640)); SH.paste(Image.open(os.path.join(OUT, 'plan.png')).resize((364, 742)), (940, 640))
sc = T['screen']
txt = ['核对：画面最左侧竖向白灯是灯带 00615，正是活动门边。门是机库 −x 端成对滑动压力闸门的左扇（828 组，主板 wpart_00584，14×16 m，y −1400…0）。',
       '  船离港且距港 380 m 内时，它沿 −y 滑 1420 cm（WayfarerWorld.cpp:134 按 bindings.json 叶序；原 Godot station_hangar.gd 相同），整扇藏进固定门框 00568 / 00571 的墙体；停靠时关闭。',
       '固定门框可见度：门框和门扇咬合的端面（x −4765…−4730）在这个角度只是灯带左侧约 3 px 宽的竖缝（%d px，地坪附近仅 %d px）。' % (EF['endFacePx'], EF['endFaceBelowZ0Px']),
       '轨道位置：门扇在墙内槽 x −4835…−4765 里走，承重轨道在门扇下面和墙里，库内看不到（藏在门扇和墙后）。',
       '试件（一版）：放在门框露出的端面和门扇前地面。导轨 9×12 cm（底板 29 cm），y −1400…0；导向座 34×90×76 cm 骑在轨上，贴门框端面；共 72 三角，离门扇扫掠 1 cm，离灯带 6 cm。',
       '原大：13.1 px/m。单灰合成里，导轨是约 2–3 px 高的细线，导向座约 10×10 px，共 %.0f px，单灰对比被高估。' % sc['coveredPx'],
       '  实拍这里极暗：门前 1.6 m 地坪亮度中位 %.1f，门扇下部 %.1f。现装结构材质的轨和座会黑压黑，从画面读不出门板沿哪里滑。' % (LU['floorNear'], LU['leafLow']),
       '结论：不交私有显示件，按简报附剖面收口。灯带、门洞净空、门扇行程都没动。',
       '备用（只读）：开门后门扇滑走，导轨和导向座在原机位几何上仍有 %.0f px 可见；但只在离港时开门，停靠视角下看不到开门状态。' % T['openGateCoveredPx']]
for i, t in enumerate(txt): d.text((20, 1400 + i * 30), t, fill=(150, 30, 20), font=FS)
SH.save(SHEET); print('FIGS_OK')
