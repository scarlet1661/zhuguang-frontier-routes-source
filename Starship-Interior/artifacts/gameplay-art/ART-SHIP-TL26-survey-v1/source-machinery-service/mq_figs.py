# TL26 machinery service study (Claude): two sheets, tiles native 1280 x 720.
#   MQ_stations.png  row 1 door station   now | A | B      row 2 inside station   now | A | B   (materials, preview room light)
#   MQ_close.png     row: oblique close-up  A | B latched | B pulled (same camera, same scale)
# Usage: python -B mq_figs.py <work>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
OUT = j(W, 'views'); RW = j(OUT, 'raw'); CK = json.load(open(j(W, 'check.json'), encoding='utf-8')); LO = json.load(open(j(W, 'data', 'layout.json'), encoding='utf-8'))
assert CK['verdict']['A']['pass'] and CK['verdict']['B']['pass']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组（舱内点光 (−300, −270, 240) + 太阳 + 灰天空），曝光 0，AgX；底本 candidate-roof-covers-b 只读；CPU 预览，不是客户端实拍'
FLAGS = 'installed / unrealVerified / gpuVerified = false：选稿阶段，无 FBX，未装船、未进 Unreal、未做 GPU 验证；本轮到选图为止'
W1, H1, G, LH = 1280, 720, 12, 40
def sheet(title, rows, foot, name, tw=W1, th=H1):
    cols = max(len(r) for r in rows); im = Image.new('RGB', (cols * tw + (cols + 1) * G, 56 + len(rows) * (LH + th + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
    d.text((G, 12), title, font=F(26), fill=INK)
    for r, row in enumerate(rows):
        y = 56 + r * (LH + th + G)
        for c, (t, src) in enumerate(row):
            x = G + c * (tw + G); d.text((x + 4, y + 6), t, font=F(18), fill=YEL); s_ = Image.open(src).convert('RGB'); assert s_.size == (W1, H1), src
            im.paste(s_, (x, y + LH))
    y = 56 + len(rows) * (LH + th + G)
    for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, name)); print(name, im.size)
A, Bv = CK['versions']['A'], CK['versions']['B']; M = Bv['mechanism']
CAM1 = '机位：上排 门口站位 眼 (−150, −270, 162) → (−370, −300, 90) hfov 76（机务舱门开，向尾看，稍偏左舷）；下排 舱内站位 眼 (−290, −240, 162) → (−300, −345, 95) hfov 76（过道里离左舷机箱面 105 cm）；同光照同曝光'
NOW = '现状：机务舱只有端墙（x −400，liner_tech）和两只 graphite 光板箱 machine_port（y −430…−345）/ machine_starboard（y −195…−115），P0 源件没有定义任何泵、阀或管路；选用左舷箱朝过道的面（门口可见 25 %，舱内正对），下述回路用途为设计建议（动力段冷却液）'
SH = '共用：在该面开 132 × 116 × 35 深的设备舱位（liner_tech 壁、合金口沿 1.5 凸），供液主管从端墙侧壁法兰（z 72）进，回程从舱门侧壁法兰（z 128）出；改动只落在 SM_TL26_Interior_Crew 的 machine_port 分件（换掉其朝过道的一面，其余四面保留）'
DA = ('A 固定泵组（%d 三角，全在 Interior_Crew）：底板上一台轴向吸入的蜗壳泵（轴沿 X，泵壳 r 11 搪瓷色、分半环、电机 r 9.5 石墨色），主管 r 5 沿舱位后壁进来 → 集管块转到泵平面 → 黄色手轮闸阀 → 泵壳轴端吸入法兰；蜗壳顶切向出口 → r 4 立管 → z 128 回程（杆阀 + 压力表）→ 回程块 → 舱门侧法兰；底板、泵脚、联轴罩、接线盒、放液旋塞'
      % A['newTriangles'])
DB = ('B 抽出模块（%d 三角：固定座 %d 在 Interior_Crew，模块 %d + 两只压钩各 %d 为预览活动件）：舱位地板两根导轨（+Y 抽出）、后壁歧管块带供/回两只插接头、侧壁两只定位销、导轨前端止挡；模块 = 托盘 + 两侧颊板 + 前横梁与黄色 U 形拉手 + 同一台泵 + 吸入/排出弯头各接一只套管，套在插接头上；两只黄色压钩鼻子卡在定位销后（间隙 0.3），拉向过道 40° 抬起 → 抽出 %.1f cm 到止挡（前梁离面 %.1f）→ 抬离导轨'
      % (Bv['newTriangles'], Bv['byPart']['SM_TL26_Interior_Crew'], Bv['byPart']['SM_TL26_PV_ServiceModule'], Bv['byPart']['SM_TL26_PV_ModuleHookL'], M['stop']['travel'], Bv['aisle']['moduleFrontPulled']))
CHK = ('规则核对（两版）：与现有件的交叉只有新面板与甲板面（新面板和原面一样下探 0.6，预期），其他 0；共面 > 1 mm² 0 对；最小退化量 A %.3f / B %.3f；过道净宽 230 → A %.1f / B %.1f（抽出时 %.1f）；B 机构：锁止时鼻子在销后 %.1f、解锁扫掠 0…40° 与抽出扫掠 0…%.1f 均无交叉、抽出后插接头脱离（套管后端 y %.1f > 插头端 y %.1f）、托盘离导轨 %.1f'
       % (A['minCross2Cm4New'], Bv['minCross2Cm4New'], A['aisle']['clearWidth'], Bv['aisle']['clearWidth'], Bv['aisle']['clearWidthPulled'], M['latched']['noseToPinRear'], M['stop']['travel'], M['couplings']['mq_b_spigot_supply']['socketBackYPulled'], M['couplings']['mq_b_spigot_supply']['spigotTipY'], M['trayOverRails']))
RD = ('可读性（numpy 光栅 1280 × 720，门开）：门口站位 设备像素 A %d / B %d（握持件 %d / %d）；舱内站位 设备像素 A %d / B %d（握持件 %d / %d）；维修站位 A (−305, −300) / B (−300, −300) 面向 −Y，站在过道里，手轮 / 杆阀 / 拉手 / 压钩都在 60 cm 水平距离、z 91…137 内'
      % (A['readability']['door']['equipmentPx'], Bv['readability']['door']['equipmentPx'], A['readability']['door']['gripPx'], Bv['readability']['door']['gripPx'], A['readability']['inside']['equipmentPx'], Bv['readability']['inside']['equipmentPx'], A['readability']['inside']['gripPx'], Bv['readability']['inside']['gripPx']))
rows = [[('现状 · 门口站位：端墙 + 两只光板箱', j(RW, 'M1_door_look_now.png')), ('A 固定泵组 · 门口站位', j(RW, 'M1_door_look_A.png')), ('B 抽出模块 · 门口站位', j(RW, 'M1_door_look_B.png'))],
        [('现状 · 舱内站位：左舷箱朝过道的面', j(RW, 'M1_inside_look_now.png')), ('A 固定泵组 · 舱内站位', j(RW, 'M1_inside_look_A.png')), ('B 抽出模块（锁止）· 舱内站位', j(RW, 'M1_inside_look_B.png'))]]
sheet('听澜 TL-26 · 机务舱左舷检修设备 选稿 · 门口 / 舱内两站位同机位原幅 · 现状 | A 固定泵组 | B 抽出模块 · CPU 预览', rows, [CAM1, NOW, SH, DA, DB, CHK, RD, SRC, FLAGS], 'MQ_stations.png')
CAM2 = '机位：斜上近景 眼 (−240, −275, 135) → (−305, −362, 92) hfov 54，从舱门一侧上方看进舱位；三幅同机位同尺度（材质预览）'
rows2 = [[('A 近景：主管 → 手轮阀 → 泵壳轴端吸入；蜗壳顶出口 → 立管 → z 128 回程 → 舱门侧', j(RW, 'M1_close_look_A.png')), ('B 近景（锁止）：模块在导轨上，套管套住歧管插接头，压钩卡住定位销', j(RW, 'M1_close_look_B.png')),
          ('B 近景（解锁并抽出 %.1f cm）：压钩抬起，插接头脱开，歧管与导轨露出' % M['stop']['travel'], j(RW, 'M1_close_pulled_look_B.png'))]]
sheet('听澜 TL-26 · 机务舱左舷检修设备 选稿 · 斜上近景 · A | B 锁止 | B 抽出 · 同机位同尺度 · CPU 预览', rows2, [CAM2, DA, DB, CHK, SRC, FLAGS], 'MQ_close.png')
