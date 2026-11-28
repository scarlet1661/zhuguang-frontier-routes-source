# TL26 vestibule, port side study (Claude): plan view of version B unfolded with a seated figure at real proportions, the R2 lane and the door pockets. Author diagram, annotated.
# Usage: python v6_plan.py <out png>
import sys
from PIL import Image, ImageDraw, ImageFont
S = 4.0; X0, X1, Y0, Y1 = 676.0, 892.0, -478.0, -206.0; M = 70; W, H = int((Y1 - Y0) * S) + 2 * M, int((X1 - X0) * S) + 2 * M + 150
def font(sz):
    for f in (r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf'):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default()
F1, F2, F3 = font(26), font(17), font(15); im = Image.new('RGB', (W, H), (247, 246, 242)); d = ImageDraw.Draw(im, 'RGBA')
P = lambda x, y: (M + (y - Y0) * S, M + 60 + (X1 - x) * S)                     # screen right = starboard (+Y), screen up = forward (+X)
def rect(x0, y0, x1, y1, fill=None, outline=None, width=2): a, b = P(x1, y0), P(x0, y1); d.rectangle([a[0], a[1], b[0], b[1]], fill=fill, outline=outline, width=width)
def label(x, y, t, f=F3, fill=(40, 40, 40), anchor='mm'): d.text(P(x, y), t, font=f, fill=fill, anchor=anchor)
d.text((M, 18), '听澜 TL-26 前室左舷 · B 版翻座展开时的占位核对（俯视，作者示意图，单位 cm）', font=F1, fill=(30, 30, 30))
rect(694, -447.4, 876, -206, fill=(232, 233, 235))                                                              # vestibule floor
rect(758, -420, 822, -300, fill=(120, 170, 220, 70)); label(812, -360, 'R2 通行带（胶囊半径 32，X 758–822）', F2, (40, 80, 130))
rect(686, -471, 694, -315, fill=(120, 124, 128)); rect(686, -225, 694, -206, fill=(120, 124, 128)); rect(876, -471, 884, -315, fill=(120, 124, 128)); rect(876, -225, 884, -206, fill=(120, 124, 128))
rect(688, -409.5, 692, -316.5, fill=(250, 200, 80)); label(681, -363, '值班舱门门袋（门扇在墙内 X 688–692）', F3, (140, 90, 0)); label(681, -270, '值班舱门洞 Y −315…−225', F3)
label(889, -270, '驾驶舱门洞（实拍时敞开，光从这里照进来）', F3); label(889, -393, '隔舱壁 bulkhead_helm', F3);
rect(676, -478, 892, -447.4, fill=(200, 202, 205)); rect(740, -478, 840, -447.4, fill=(247, 246, 242), outline=(90, 90, 90)); label(790, -462, '登船门洞 X 740–840（坡道在外）', F3)
rect(700, -440, 736, -386, fill=(214, 208, 190), outline=(70, 70, 70)); label(722, -413, '服装柜', F2); label(710, -413, '柜口朝右（舱内）', F3)
rect(694, -440, 700, -386, fill=(190, 184, 166), outline=(70, 70, 70)); rect(694.6, -392.5, 701.4, -386, fill=(60, 60, 60)); d.ellipse([P(697.3, -388.3)[0] - 4, P(697.3, -388.3)[1] - 4, P(697.3, -388.3)[0] + 4, P(697.3, -388.3)[1] + 4], fill=(230, 180, 30))
label(705, -446, '交界立柱 + 嵌入抓位', F3, (120, 80, 0))
rect(694, -378.6, 698.6, -335.4, fill=(50, 50, 55)); rect(694, -377, 728, -337, fill=(200, 160, 90, 150), outline=(140, 90, 20)); label(704, -330, '翻座展开：34 × 40，座高 52', F3, (110, 60, 0), 'lm')
cx = lambda x, y, rx, ry, **k: d.ellipse([P(x, y)[0] - ry * S, P(x, y)[1] - rx * S, P(x, y)[0] + ry * S, P(x, y)[1] + rx * S], **k)
cx(706, -357, 12, 23, fill=(90, 130, 90, 120), outline=(40, 90, 40)); rect(712, -367, 754, -361, fill=(90, 130, 90, 120), outline=(40, 90, 40), width=1); rect(712, -353, 754, -347, fill=(90, 130, 90, 120), outline=(40, 90, 40), width=1)
rect(742, -368, 770, -360, fill=(60, 100, 60, 150)); rect(742, -354, 770, -346, fill=(60, 100, 60, 150)); rect(754, -353, 799, -347, outline=(40, 90, 40), width=1)
label(748, -338, '坐姿：膝前缘 X 754，鞋尖 X 770', F3, (30, 80, 30), 'lm'); label(792, -338, '伸腿穿靴：鞋跟到 X 799', F3, (30, 80, 30), 'lm')
d.line([P(799, -330), P(876, -330)], fill=(180, 40, 40), width=2); label(838, -322, '余 77', F2, (180, 40, 40)); d.line([P(770, -372), P(770, -300)], fill=(180, 40, 40, 160), width=1)
cx(726, -354, 32, 32, outline=(40, 80, 130), width=2); label(730, -316, '站在柜前取物的位置（半径 32）：翻座展开时被占', F3, (40, 80, 130), 'lm')
y = M + 60 + (X1 - X0) * S + 16
for i, t in enumerate(['· 翻座收起时只占舱壁前 4.6 cm（拉手处 6 cm），R2 通行带和柜前站位都不受影响。', '· 展开后：屈膝坐着时鞋尖伸进通行带 12 cm；伸腿穿靴时占到 X 799，另一人仍可从前侧 77 cm 宽处通过（胶囊直径 64）。',
                       '· 展开后柜前站位被座面占用：取放改为坐着向右侧伸手；着服肩宽按 56 算，离柜体正面 1 cm、离值班舱门洞 14 cm。', '· 值班舱门在墙内滑动，翻座和抓位都在墙面以外，没有扫掠冲突；但墙皮只有 2 cm，座架落地承重，不吃墙。']):
    d.text((M, y + i * 26), t, font=F2, fill=(40, 40, 40))
im.save(sys.argv[1]); print('plan', sys.argv[1], im.size)
