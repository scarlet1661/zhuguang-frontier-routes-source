# TL26 drive radiator study (Claude): two sheets, tiles native 1280 x 720.
#   RD_whole.png  row 1: staging-p0 exterior_front_starboard  now | A | B (materials, P0 light)
#                 row 2: staging-p0 exterior_rear_port        now | A | B
#   RD_root.png   port radiator root from above and aft, one mid grey: now | A | B (same camera)
# Usage: python -B rd_figs.py <work>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
OUT = j(W, 'views'); RW = j(OUT, 'raw'); CK = json.load(open(j(W, 'check.json'), encoding='utf-8')); LO = json.load(open(j(W, 'data', 'layout.json'), encoding='utf-8'))
assert CK['verdict']['A']['pass'] and CK['verdict']['B']['pass']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组（太阳 + 灰天空），曝光 0，AgX；底本 candidate-probe-latch-b 只读；CPU 预览，不是客户端实拍'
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
CAM1 = '机位（staging-p0 原机位，同光照同状态同人形）：上排 exterior_front_starboard (2600, 2700, 1300) → (261, −242, −25) hfov 40；下排 exterior_rear_port (−2800, −2600, 1250) → (17, −34, −31) hfov 40；登船坡道放下，材质预览'
NOW = '现状：每舷 radiator 石墨板 6 面（x −940…−330，z 23…147，离船壳母线 14，厚 2.4）+ 16 根竖肋 + 6 根 6×6 撑杆 + 6 块 18×18 安装脚；两版都去掉这 152 面/舷，沿用外轮廓、三个撑点站位（x −900/−640/−370，z 45/125）、石墨板 + 合金结构配色和固定姿态'
DA = ('A 薄壁压道板：整张 2.4 厚石墨板；根部（下沿）一根 r 6.5 合金集管 u 10…600；板面浅压出 3 组 U 形流道（竖道底宽 34 顶宽 26、凸 2.5，顶部横道相连）从集管分出；两端 2.4 厚连续折边向船壳回折 8；中下站位改为两根 r 3.5 供回管 + 船壳侧波纹接头进集管背后的接管块；其余 5 站 6×6 撑杆 + 板背 14×14 鞍座 + 船壳 18×18 安装脚。新增 %d 三角/两舷'
      % A['newTriangles'])
DB = ('B 换片脊梁板：7 片 70×124×2.4 石墨片、片间空 20；一根 16×10.4 合金承力脊梁沿板长在 z 77…93（外凸 1，向船壳伸 7），片插穿脊梁，脊梁上下各一道 6 高夹箍；每站位脊梁背后 12×12 根块 + 两根 6×6 斜腿落到原安装脚（z 45/125）；中站两根 r 3.5 供回管 + 波纹接头进脊梁背后（脊梁即集管）。新增 %d 三角/两舷'
      % Bv['newTriangles'])
CHK = ('规则核对（两版）：与现有件的交叉只落在 Hull_Crew/shell（安装脚嵌 1.2、撑杆/腿/管嵌 1.0、波纹接头贴面，预期连接），其他 0；板内面到船壳 %s；A 流道外凸 %.2f、B 夹箍外凸 %.2f（相对现状外板面），x/z 轮廓 A %s / %s、B %s / %s；驾驶员采样区视线 %d/%d 同一批点；共面 > 1 mm² 0 对；最小退化量 %.2f'
       % (A['outlinePort']['innerPlaneToHullCm'], A['outlinePort']['maxProudOfCurrentOuterFaceCm'], Bv['outlinePort']['maxProudOfCurrentOuterFaceCm'], A['outlinePort']['x'], A['outlinePort']['z'], Bv['outlinePort']['x'], Bv['outlinePort']['z'],
          A['pilotSight']['visible'], CK['pilotSightNow']['of'], A['minCross2Cm4New']))
rows = [[('现状 · 前右舷 exterior_front_starboard', j(RW, 'M1_front_sb_look_now.png')), ('A 薄壁压道板 · 前右舷', j(RW, 'M1_front_sb_look_A.png')), ('B 换片脊梁板 · 前右舷', j(RW, 'M1_front_sb_look_B.png'))],
        [('现状 · 后左舷 exterior_rear_port', j(RW, 'M1_rear_port_look_now.png')), ('A 薄壁压道板 · 后左舷', j(RW, 'M1_rear_port_look_A.png')), ('B 换片脊梁板 · 后左舷', j(RW, 'M1_rear_port_look_B.png'))]]
sheet('听澜 TL-26 · 两舷外置散热板 选稿 · 整船原幅（staging-p0 两原机位，同光照）· 现状 | A 薄壁压道 | B 换片脊梁 · CPU 预览', rows, [CAM1, NOW, DA, DB, CHK, SRC, FLAGS], 'RD_whole.png')
CAM2 = '机位：上排 板根斜视 (−1150, −500, 250) → (−640, −456, 90) hfov 30，从后上方顺着板与船壳间 14 cm 的缝看：板外面与顶沿、缝里的撑杆/斜腿与安装脚、船壳；下排 补充仰视 (−640, −570, −200) → (−640, −462, 45) hfov 40，从中站下方仰看板根：板底沿、A 集管与供回管/波纹接头、B 片间空隙/脊梁/根块与斜腿、下排安装脚（地面隐藏，曝光 +0.7）；各排三幅同机位同尺度，单一中灰（线性 0.24，粗糙 0.5）'
rows2 = [[('现状 · 板根斜视：平板 + 竖肋，缝里 6×6 撑杆落 18×18 脚', j(RW, 'M1_root_grey_now.png')), ('A 板根斜视：压道板面、端折边；缝里撑杆 + 鞍座落到原脚', j(RW, 'M1_root_grey_A.png')), ('B 板根斜视：片厚与片间空隙、脊梁与夹箍；每站根块 + 两斜腿落到原脚', j(RW, 'M1_root_grey_B.png'))],
         [('现状 · 补充仰视：板底沿、下排撑杆与脚', j(RW, 'M1_root_below_grey_now.png')), ('A 补充仰视：根部集管，中站两根供回管 + 波纹接头从船壳进接管块', j(RW, 'M1_root_below_grey_A.png')), ('B 补充仰视：片间空隙里的脊梁，中站根块 + 斜腿，供回管进脊梁背后', j(RW, 'M1_root_below_grey_B.png'))]]
sheet('听澜 TL-26 · 两舷外置散热板 选稿 · 板根斜视灰模（上排）+ 补充仰视（下排）· 现状 | A | B · 同机位同尺度 · CPU 预览', rows2, [CAM2, DA, DB, SRC, FLAGS], 'RD_root.png')
