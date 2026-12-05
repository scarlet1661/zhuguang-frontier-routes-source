# TL26 machinery starboard cabinet study (Claude): four sheets, tiles native 1280 x 720.
#   MS_door.png     door station      now | A | B
#   MS_oblique.png  aisle station     now | A | B   (turned to operate)
#   MS_close.png    grey close-up     A off | A on | B off | B on   (moving parts in the person orange)
#   MS_stand.png    standing check    A | B   (port module pulled to the stops, capsule at the operating point)
# Usage: python -B ms_figs.py <work>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
OUT = j(W, 'views'); RW = j(OUT, 'raw'); CK = json.load(open(j(W, 'check.json'), encoding='utf-8')); LO = json.load(open(j(W, 'data', 'layout.json'), encoding='utf-8'))
assert CK['verdict']['A']['pass'] and CK['verdict']['B']['pass']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组（舱内点光 (−300, −270, 240) + 太阳 + 灰天空），曝光 0，AgX；底本 candidate-machinery-module-b 只读；CPU 预览，不是客户端实拍'
FLAGS = 'installed / unrealVerified / gpuVerified = false：选稿阶段，无 FBX，未装船、未进 Unreal、未做 GPU 验证；本轮到选图为止'
W1, H1, G, LH = 1280, 720, 12, 40
def wrap(lines, width, font):
    out = []
    for t in lines:
        cur = ''
        for ch in t:
            if font.getlength(cur + ch) > width and cur: out.append(cur); cur = '　' + ch
            else: cur += ch
        out.append(cur)
    return out
def sheet(title, rows, foot, name, tw=W1, th=H1):
    cols = max(len(r) for r in rows); foot = wrap(foot, cols * tw + (cols - 1) * G, F(16)); im = Image.new('RGB', (cols * tw + (cols + 1) * G, 56 + len(rows) * (LH + th + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
    d.text((G, 12), title, font=F(26), fill=INK)
    for r, row in enumerate(rows):
        y = 56 + r * (LH + th + G)
        for c, (t, src) in enumerate(row):
            x = G + c * (tw + G); d.text((x + 4, y + 6), t, font=F(18), fill=YEL); s_ = Image.open(src).convert('RGB'); assert s_.size == (W1, H1), src
            im.paste(s_, (x, y + LH))
    y = 56 + len(rows) * (LH + th + G)
    for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, name)); print(name, im.size)
A, Bv = CK['versions']['A'], CK['versions']['B']; MA, MB = A['mechanism'], Bv['mechanism']; SA, SB = A['stand'], Bv['stand']
NOW = '现状：右舷箱 machine_starboard 是 graphite 光板箱（x −390…−215 / y −195…−115 / z −0.6…170），朝过道的面 y −195 上没有任何东西；门口站位（眼 (−150, −270, 162)，门开）被门框遮住 x > −240 的一段，能看到 x −240…−390 的面；过道站位转身正对该面。两版都把这面做成左侧泵组的电源隔离位，操作面定在 x −335…−265 / z 90…150（手够得到、门口看得见）'
SH = '改动只落在 SM_TL26_Interior_Crew 的 machine_starboard 分件：换掉其朝过道的一面（1 面），其余四面保留；左泵抽出模块与既有机构沿用 candidate-machinery-module-b（57de9824），placements 状态 pulled 原样复用'
DA = ('A 齐平隔离面板（%d 三角：面板等固定件 %d 在 Interior_Crew，手柄 %d / 连杆 %d / 指针 %d 为预览活动件）：面上开 64 × 54 口、6 深凹槽，0.4 厚折边薄板（2.5 折边）靠 4 只角隔套螺钉嵌平；轴座 r 3.5 在 (−315, 118) → 轮毂 → 黄色手柄 15 带旋钮，曲柄销 r 4；指针座 (−290, 118) → 轮毂 → 曲柄臂 + 黄色指针 10 扫过指针座舱门侧的陶瓷扇形刻度（两端深色标记：OFF 指针朝舱门 +X、ON 朝下）；合金连杆（0.8 × 1.8，长 %.1f = 轴距 25）在轮毂前方把两只曲柄销连成平行四边形：扳手柄 +90°（绕 +Y，朝端墙），指针同转 90°，连杆平移；指针与连杆在 OFF / ON 都不重叠'
      % (A['newTriangles'], A['byPart']['SM_TL26_Interior_Crew'], A['byPart']['SM_TL26_PV_IsoHandle'], A['byPart']['SM_TL26_PV_IsoLink'], A['byPart']['SM_TL26_PV_IsoPointer'], MA['link']['lengthX']))
DB = ('B 内凹操作龛（%d 三角：龛 / 折板 / 开关体 / 护圈 / 线束等固定件 %d 在 Interior_Crew，手柄 %d 为预览活动件）：面上开 70 × 62 口、20 深龛（liner_tech 壁），合金口沿 2.5 宽凸 1；一块 0.4 折板（背板 y −180 + 顶/底/两侧折边向前到 y −193）靠 4 只隔套 + 螺钉装在龛侧壁；隔离开关体 16 × 19 装在折板上，轴座 → 轮毂 → 黄色手柄 10 带旋钮，在 r 13 合金护圈（三只立柱）里；线束（深色 r 1.6）从开关体下方锁紧头出来沿折板向下 → 压线夹（两只螺钉）→ 90° 弯头 → 水平腿穿过背板上的六角锁紧螺母 (z %.1f) 进入柜体；龛内没有东西凸出面，只有口沿凸 1'
      % (Bv['newTriangles'], Bv['byPart']['SM_TL26_Interior_Crew'], Bv['byPart']['SM_TL26_PV_IsoHandleB'], LO['B']['harness']['elbowZ']))
CHK = ('规则核对（两版 pass）：与现有件的交叉只有新面板与甲板面（新面板和原面一样下探 0.6，预期），其他 0；共面 > 1 mm² 0 对；最小退化量 A %.3f / B %.3f；手柄扫掠 OFF→ON 0…90° 每 5° 对固定件 0 交叉（轴座为轴承，轮毂让进 0.1），A 连杆 / 手柄 / 指针互相 0 交叉（曲柄销穿连杆为关节）；A 凸出面最多 %.1f（曲柄销 / 旋钮），B 只有口沿 1.0；B 旋钮在护圈平面之后、手柄最大半径 %.1f < 护圈内径 %.1f'
       % (A['minCross2Cm4New'], Bv['minCross2Cm4New'], max(A['proudOfFace']['cm'].values()), MB['guardRing']['handleMaxRadius'], MB['guardRing']['ringInnerRadius']))
RD = ('可读性（numpy 光栅 1280 × 720，门开）：门口站位 操作位像素 A %d / B %d，其中手柄+旋钮 A %d / B %d，A 指针+刻度 %d；过道站位 手柄+旋钮 A %d / B %d，A 指针+刻度 %d'
      % (A['readability']['door_off']['stationPx'], Bv['readability']['door_off']['stationPx'], A['readability']['door_off']['leverKnobPx'], Bv['readability']['door_off']['leverKnobPx'], A['readability']['door_off']['pointerScalePx'], A['readability']['oblique_off']['leverKnobPx'], Bv['readability']['oblique_off']['leverKnobPx'], A['readability']['oblique_off']['pointerScalePx']))
ST = ('站位（左泵模块抽到止挡 +Y 18.3，前缘 y %.1f）：操作站位 (%d, %d) 面向 +Y，人形 r 32 占 y −282…−218；离抽出模块 %.1f、离右舷面 %.1f、离手柄 A %.1f / B %.1f；旋钮水平距离 A %.1f（z %d）/ B %.1f（z %d）；人形旁过道余量 %.1f'
      % (SA['moduleFrontPulledY'], SA['standing'][0], SA['standing'][1], SA['toPulledModule'], SA['toStarboardFacePlane'], SA['toHandleOff'], SB['toHandleOff'], SA['reach']['knob']['horizontal'], SA['reach']['knob']['height'], SB['reach']['knob']['horizontal'], SB['reach']['knob']['height'], SA['aisleLeftBesideCapsulePulled']))
CAM1 = '机位：门口站位 眼 (−150, −270, 162) → (−340, −210, 95) hfov 76（机务舱门开，向尾看，转向右舷，门框遮住近段）；同光照同曝光'
rows = [[('现状 · 门口站位：右舷光板箱面 + 右缘的左舷检修舱位', j(RW, 'M1_door_look_now.png')), ('A 齐平隔离面板 · 门口站位', j(RW, 'M1_door_look_A.png')), ('B 内凹操作龛 · 门口站位', j(RW, 'M1_door_look_B.png'))]]
sheet('听澜 TL-26 · 机务舱右舷机柜 电源隔离位 选稿 · 门口站位同机位原幅 · 现状 | A 齐平面板 | B 内凹龛 · CPU 预览', rows, [CAM1, NOW, SH, DA, DB, CHK, RD, SRC, FLAGS], 'MS_door.png')
CAM2 = '机位：过道站位 眼 (−245, −255, 162) → (−305, −195, 118) hfov 60（站在过道里离右舷面 60，转身朝右舷偏尾，操作时的斜视）；同光照同曝光'
rows2 = [[('现状 · 过道站位转身：光板面', j(RW, 'M1_oblique_look_now.png')), ('A 齐平隔离面板 · 过道站位（OFF）', j(RW, 'M1_oblique_look_A.png')), ('B 内凹操作龛 · 过道站位（OFF）', j(RW, 'M1_oblique_look_B.png'))]]
sheet('听澜 TL-26 · 机务舱右舷机柜 电源隔离位 选稿 · 过道转身斜视 · 现状 | A | B · CPU 预览', rows2, [CAM2, NOW, SH, DA, DB, CHK, SRC, FLAGS], 'MS_oblique.png')
CAM3 = '机位：灰模近景 眼 (−250, −222, 150) → (−303, −195, 112) hfov 60，从舱门一侧斜看操作面（离面约 70）；四幅同机位同尺度；活动件（手柄 / 连杆 / 指针）涂人形橙色，其余一色灰'
rows3 = [[('A 灰模 OFF：手柄朝下，指针朝舱门侧指 OFF，连杆在两只曲柄销之间', j(RW, 'M1_close_off_grey_A.png')), ('A 灰模 ON：手柄扳向端墙 90°，连杆平移带动指针同转 90° 朝下指 ON', j(RW, 'M1_close_on_grey_A.png'))],
         [('B 灰模 OFF：护圈里手柄朝下；线束 → 压线夹 → 弯头 → 背板螺母', j(RW, 'M1_close_off_grey_B.png')), ('B 灰模 ON：手柄扳向端墙 90°，仍在护圈里', j(RW, 'M1_close_on_grey_B.png'))]]
sheet('听澜 TL-26 · 机务舱右舷机柜 电源隔离位 选稿 · 灰模近景 OFF / ON · A 齐平面板 | B 内凹龛 · CPU 预览', rows3, [CAM3, DA, DB, CHK, SRC, FLAGS], 'MS_close.png')
CAM4 = '机位：眼 (−396, −235, 205) → (−240, −255, 75) hfov 80，从端墙角上方沿过道向舱门俯看；左泵模块按已交 placements 状态 pulled 抽到止挡（压钩抬起 40°，+Y 18.3）在画面左侧，右舷操作位在右侧；人形 r 32 / 高 178 站在操作站位 (−300, −250)，两侧都留有间隙'
rows4 = [[('A · 模块抽出 + 人形在操作站位', j(RW, 'M1_stand_look_A.png')), ('B · 模块抽出 + 人形在操作站位', j(RW, 'M1_stand_look_B.png'))]]
sheet('听澜 TL-26 · 机务舱右舷机柜 电源隔离位 选稿 · 左泵抽到止挡时人还能站在哪里 · A | B · CPU 预览', rows4, [CAM4, ST, SRC, FLAGS], 'MS_stand.png')
