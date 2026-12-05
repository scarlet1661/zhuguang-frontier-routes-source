# TL26 machinery service study (Claude): plan drawing (PIL) of the port half of the machinery room for A and B: block, bay, pump, pipe routes, module
# (latched + pulled), rails / manifold, the service standing point (capsule r 32) and the player stations. 1280 x 720. Usage: python -B mq_plan.py <work>
import sys, os, json, math
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
LO = json.load(open(j(W, 'data', 'layout.json'), encoding='utf-8'))
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120); GRY = (120, 124, 128); ALY = (170, 174, 176); ENA = (118, 140, 128); PER = (220, 120, 60); DRK = (70, 74, 78); BLU = (120, 170, 220)
im = Image.new('RGB', (1280, 720), BG); d = ImageDraw.Draw(im)
d.text((12, 10), '听澜 TL-26 · 机务舱左舷设备舱位 平面示意（UE cm，+X 向右 = 朝舱门，+Y 向上 = 朝右舷；下方为左舷机箱）· A 固定泵组 | B 抽出模块', font=F(20), fill=INK)
X0, X1, Y0, Y1 = -412.0, -188.0, -440.0, -216.0; S = 2.4
def panel(ox, oy, tag, title):
    P = lambda x, y: (ox + (x - X0) * S, oy + (Y1 - y) * S)
    R = lambda x0, x1, y0, y1, **k: d.rectangle([P(x0, y1), P(x1, y0)], **k)
    d.text((ox, oy - 26), title, font=F(18), fill=YEL)
    # room: end wall x -400, bulkhead x -204..-196 with the door opening y -315..-225, port block, aisle
    R(-412, -400, Y0, Y1, fill=DRK); R(-204, -196, Y0, -315, fill=DRK); R(-204, -196, -225, Y1, fill=DRK); d.line([P(-200, -315), P(-200, -225)], fill=BLU, width=2)
    R(-390, -215, -430, -345, outline=GRY, width=2, fill=(40, 42, 44)); d.text(P(-388, -428), 'machine_port（现装光板箱）', font=F(13), fill=SUB)
    R(-366, -234, -380, -345, outline=ALY, width=2, fill=(58, 62, 66)); d.text(P(-364, -381.5), '设备舱位 132 × 35，z 35…151', font=F(13), fill=SUB)
    d.text(P(-320, -230), '过道 y −345…−115（画外）', font=F(13), fill=SUB)
    if tag == 'A':
        yc = LO['A']['pumpAxis'][0]
        d.line([P(-366, -374), P(-348, -374)], fill=ALY, width=9); R(-353, -343, -379, yc + 5, fill=ALY); d.line([P(-343, yc), P(-323, yc)], fill=ALY, width=9)      # supply main + header block
        d.ellipse([P(-334 - 7, yc + 7), P(-334 + 7, yc - 7)], fill=YEL)                                                                                           # handwheel
        R(-318, -302, yc - 11, yc + 11, fill=ENA); R(-302, -262, yc - 9.5, yc + 9.5, fill=(60, 62, 64)); R(-314, -306, yc - 4, yc + 4, fill=ENA)                  # casing / motor / volute nozzle
        d.line([P(-310, yc), P(-262, yc)], fill=ALY, width=7); R(-266, -258, -378, yc + 4, fill=ALY); d.line([P(-258, -374), P(-234, -374)], fill=ALY, width=7)   # return run (z 128) + block
        R(-292, -284, yc - 5.5, yc + 5.5, fill=(70, 74, 78)); d.line([P(-288, yc), P(-272, yc)], fill=YEL, width=4)                                               # lever valve
        d.text(P(-366, -341), '进：主管从端墙侧法兰 z 72 进舱位 → 手轮闸阀 → 泵壳轴向吸入口', font=F(13), fill=INK)
        d.text(P(-366, -330), '回：蜗壳顶切向出口 → 立管 → z 128 回程（杆阀 + 压力表）→ 舱门侧法兰出舱位', font=F(13), fill=INK)
        sx, sy = -305.0, -300.0
    else:
        yc = LO['B']['pumpAxis'][0]; tr = LO['B']['module']['travel']
        R(-352, -258, -380, -368, fill=(50, 54, 58)); d.text(P(-351, -381.5), '固定歧管块 + 两只插接头', font=F(12), fill=SUB)
        for xr in (-350, -250): R(xr - 2, xr + 2, -380, -346, fill=ALY)
        d.line([P(-366, -374), P(-352, -374)], fill=ALY, width=9); d.line([P(-258, -374), P(-234, -374)], fill=ALY, width=7)
        R(-360, -240, -367.5, -344, outline=ALY, width=2); R(-318, -302, yc - 11, yc + 11, fill=ENA); R(-302, -262, yc - 9.5, yc + 9.5, fill=(60, 62, 64))
        d.line([P(-341, -341.6), P(-259, -341.6)], fill=YEL, width=4)
        R(-360, -240, -367.5 + tr, -344 + tr, outline=BLU, width=2); d.text(P(-358, -344 + tr + 3), '抽出 +Y %.1f cm 到止挡' % tr, font=F(13), fill=BLU)
        for xh in (-361, -239): d.rectangle([P(xh - 1, -345.5), P(xh + 1, -353.5)], fill=YEL)
        d.line([P(-300, -344), P(-300, -344 + tr)], fill=BLU, width=3); d.polygon([P(-300, -344 + tr + 4), P(-304, -344 + tr - 2), P(-296, -344 + tr - 2)], fill=BLU)
        d.text(P(-366, -333), '两只黄色压钩（鼻子卡在舱位侧壁的定位销后）拉向过道 40° 解锁；拉前手柄抽出；再抬离导轨', font=F(13), fill=INK)
        sx, sy = -300.0, -300.0
    d.ellipse([P(sx - 32, sy + 32), P(sx + 32, sy - 32)], outline=PER, width=3); d.line([P(sx, sy), P(sx, sy - 40)], fill=PER, width=3)
    d.text(P(sx + 36, sy + 14), '维修站位 (%d, %d) 面向 −Y' % (sx, sy), font=F(13), fill=PER)
    d.ellipse([P(-150 - 14, -270 + 14), P(-150 + 14, -270 - 14)], outline=BLU, width=2); d.text(P(-186, -258), '门口站位 (−150, −270)', font=F(12), fill=BLU)
    d.ellipse([P(-290 - 14, -240 + 14), P(-290 + 14, -240 - 14)], outline=BLU, width=2); d.text(P(-330, -222), '舱内站位 (−290, −240)', font=F(12), fill=BLU)
panel(40, 70, 'A', 'A 固定泵组：主管进 → 泵壳 → 回程（手轮、杆阀、压力表在过道侧可及）')
panel(660, 70, 'B', 'B 抽出模块：导轨 + 歧管插接座，模块上压钩解锁后向过道抽出')
d.text((12, 690), '比例 %.1f px/cm；人形 r 32 cm；蓝圈 = 两处玩家站位（眼高 162）。CPU 示意图，不是客户端实拍。' % S, font=F(14), fill=SUB)
im.save(j(W, 'views', 'MQ_plan.png')); print('MQ_plan.png', im.size)
