# TL26 roof covers study (Claude): two sheets, tiles native 1280 x 720.
#   RC_whole.png  staging-p0 exterior_rear_port  now | A | B (materials, P0 light)
#   RC_close.png  row 1: oblique close-up from port aft and above (materials)  now | A | B (same camera, same scale)
#                 row 2: side elevation from port at crown height, one mid grey  now | A | B
# Usage: python -B rc_figs.py <work>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
OUT = j(W, 'views'); RW = j(OUT, 'raw'); CK = json.load(open(j(W, 'check.json'), encoding='utf-8')); LO = json.load(open(j(W, 'data', 'layout.json'), encoding='utf-8'))
assert CK['verdict']['A']['pass'] and CK['verdict']['B']['pass']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组（太阳 + 灰天空），曝光 0，AgX；底本 candidate-drive-radiators-a 只读；CPU 预览，不是客户端实拍'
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
A, Bv = CK['versions']['A'], CK['versions']['B']
CAM1 = '机位（staging-p0 原机位，同光照同状态同人形）：exterior_rear_port (−2800, −2600, 1250) → (17, −34, −31) hfov 40；登船坡道放下，材质预览；两处检修盖在动力舱顶脊线上，散热板 A 与双喷口保留'
NOW = '现状：roof_unit_drive（x −575…−465）与 roof_unit_aft（x −865…−775）各是一只 88 宽的合金方箱 + 陶瓷顶板，顶面高出脊线 30 cm；源件只定义了"设备罩"方箱，下面没有定义设备——下述用途为设计建议：驱动段前盖 = 拆换用大盖（机械端墙后的泵/阀组），尾盖 = 日常检查小盖（尾推进器/喷口阀与传感器）'
DA = ('A 两只独立低矮检修盖（%d 三角）：合金盖座按分面脊线逐格贴合、让进 0.3，座上密封条；陶瓷盖面 2.4 厚、比座宽 3，边缘向下折成 2.3 厚裙边、离船皮 2；大盖 110×88 顶高 9.9，可整体拆下，前后两面各两只齐平拉扣；小盖 70×60 顶高 8.9，尾边两只 r 2.2 铰链，前面一只拉扣，向上向后掀开'
      % A['newTriangles'])
DB = ('B 一段短背脊承托两块盖面（%d 三角）：合金背脊 x −880…−440、底宽 88、顶面高 8、两侧 6 cm 倒角，两端 40 cm 坡面顺圆壳收平到船皮；大盖 120×72 与小盖 70×56 各嵌在背脊顶面里、绕一圈 1 cm 深色分缝；大盖整体吊起，前后边各两只嵌入盖面的齐平拉扣；小盖尾边铰链坐在背脊上，前边一只拉扣，向上向后掀开'
      % Bv['newTriangles'])
CHK = ('规则核对（两版）：与现有件的交叉只落在 Hull_Crew/shell（盖座/背脊让进 0.3，预期连接），其他 0；宽度都在原 roof unit 的 y −314…−226 内（A 盖面外扩 3）；最高点离船皮 A %.1f / B %.1f（现状 30）；散热板与喷口三角逐角不变；驾驶员采样区视线 %d/%d 同一批点；共面 > 1 mm² 0 对；最小退化量 A %.3f / B %.3f'
       % (A['envelope']['maxOverSkin'], Bv['envelope']['maxOverSkin'], A['pilotSight']['visible'], CK['pilotSightNow']['of'], A['minCross2Cm4New'], Bv['minCross2Cm4New']))
rows = [[('现状 · 后左舷 exterior_rear_port', j(RW, 'M1_rear_port_look_now.png')), ('A 两只独立低盖 · 后左舷', j(RW, 'M1_rear_port_look_A.png')), ('B 短背脊双盖 · 后左舷', j(RW, 'M1_rear_port_look_B.png'))]]
sheet('听澜 TL-26 · 动力舱顶两处检修盖 选稿 · 整船原幅（staging-p0 exterior_rear_port 原机位，同光照）· 现状 | A 独立低盖 | B 短背脊 · CPU 预览', rows, [CAM1, NOW, DA, DB, CHK, SRC, FLAGS], 'RC_whole.png')
CAM2 = '机位：上排 斜上近景 (−1100, −700, 540) → (−660, −272, 283) hfov 44，从左舷后上方看两处盖：盖面、拉扣、铰链、盖座边与脊线分面，画面边缘带到左舷散热板上沿与喷口（材质预览）；下排 侧视灰模 (−660, −880, 285) → (−660, −270, 282) hfov 46，左舷脊线高度正侧看：盖座贴分面船壳的剖面轮廓、盖面板厚、裙边离皮缝、背脊两端收平；各排三幅同机位同尺度，单一中灰（线性 0.24，粗糙 0.5）'
rows2 = [[('现状 · 斜上近景：两只 30 高方箱 + 顶板', j(RW, 'M1_roof_close_look_now.png')), ('A 斜上近景：大盖四拉扣可拆、小盖铰链掀开；盖座逐格贴脊线', j(RW, 'M1_roof_close_look_A.png')), ('B 斜上近景：一段背脊，两块盖各有分缝；大盖吊起、小盖掀开', j(RW, 'M1_roof_close_look_B.png'))],
         [('现状 · 侧视灰模：方箱直壁落在圆壳上', j(RW, 'M1_roof_side_grey_now.png')), ('A 侧视灰模：盖座贴壳、裙边离皮 2、盖面 2.4 厚、拉扣在前后面', j(RW, 'M1_roof_side_grey_A.png')), ('B 侧视灰模：背脊顶面高 8、两端 40 cm 坡面收平、盖面嵌入分缝', j(RW, 'M1_roof_side_grey_B.png'))]]
sheet('听澜 TL-26 · 动力舱顶两处检修盖 选稿 · 斜上近景（上排）+ 盖座贴壳侧视灰模（下排）· 现状 | A | B · 同机位同尺度 · CPU 预览', rows2, [CAM2, DA, DB, SRC, FLAGS], 'RC_close.png')
