# TL26 sample-module exterior study (Claude): figures. One sheet per camera, native 1280 x 720 tiles in one row: now | A | B
# (same camera, lights, focal length and exposure), labelled as grey previews.
#   SX_eye1_whole.png        fixed eye 1: staging-p0 whole-ship exterior camera exterior_front_starboard
#   SX_eye2_platform.png     fixed eye 2: standing on the service platform at the R4 end point, looking at the receiving port
#   SX_aux_deliver.png       helper: eye 2 with the port cover open and the probe at deliver
#   SX_aux_above.png         helper: from above, the neck side (A knee) readable
# Usage: python -B sx_figs.py <work> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W, OUT = sys.argv[1:3]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); LO = json.load(open(j(W, 'data', 'layout.json'), encoding='utf-8')); RW = j(W, 'views', 'raw')
A, B = CK['versions']['A'], CK['versions']['B']
assert CK['passed'] == CK['total'], CK['checks']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组，统一灰模材质；同一行三张同机位、同灯光、同焦距、同曝光；不是客户端实拍'
FLAGS = '灰模预览，供选稿：未出正式网格 / FBX、未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
DA = ('A 纵向承托：一道承托脊（宽 34、高 15，到弓面收成宽 28、高 9）沿圆舱上内侧（φ 108°）从连接颈根部 x 232 跑过弓环和弓顶，落到接收口跑道形外框（外 r 52 / 内 r 38，凸出弓面 5.4）的上拱；'
      '脊下一条 48 宽、2.4 厚的压条，蒙皮收进它两侧的边；后端一段肘板从脊下绕下去落进连接颈样品侧端环（4 颗螺栓）；外框下缘让探臂座横梁插穿（框上 7 颗螺栓）')
DB = ('B 局部环抱：两条弧肋（腹板 8 宽、14 高，到弓面收到 8 高），从弓环前的圆舱背部（φ −10° / 75°）从蒙皮里长出来，斜绕过弓顶，收进接收口平台一侧的两只支座（底板 29 × 26、两片夹板 + 端块 + 横销）；'
      '肋下各压一条 6→22 宽的加强带；两肋之间的弓顶上留一块可拆弧面检修盖（1.2 厚，8 颗螺栓、2 个吊耳），其余蒙皮保持连续')
CHK = ('核对（%d/%d 项通过）：接收口盖 0→150° 全程离新件 ≥ A %.1f / B %.1f cm；探臂 + 样品盒整套 P0 动作序列离新件 ≥ A %.1f / B %.1f cm；离平台栏杆 ≥ A %.1f / B %.1f cm，'
       'R4 通道余量 A %.1f / B %.1f cm；驾驶员采样区仍 %d/81 点可见（与现状同，一个不少），探头尖可见；新件与船上任何面共面重叠 0' %
       (CK['passed'], CK['total'], A['coverSweep']['minDistanceCm'], B['coverSweep']['minDistanceCm'], A['probeSweep']['worstCm'], B['probeSweep']['worstCm'],
        A['platformDistanceCm']['min'], B['platformDistanceCm']['min'], A['routes']['R4_probe_service']['marginToCapsuleCm'], B['routes']['R4_probe_service']['marginToCapsuleCm'],
        CK['pilotSightNow']['visible']))


def sheet(tiles, title, foot, fn):
    W1, H1, G, LH = 1280, 720, 12, 40; cols = len(tiles)
    im = Image.new('RGB', (cols * W1 + (cols + 1) * G, 56 + LH + H1 + G + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab) in enumerate(tiles):
        x = G + k * (W1 + G); y = 56; d.text((x + 4, y + 4), lab, font=F(22), fill=YEL)
        src = Image.open(p).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (x, y + LH))
    y = 56 + LH + H1 + G
    for i, t in enumerate(foot):
        d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, fn)); print(fn, im.size)


os.makedirs(OUT, exist_ok=True)
fr = lambda name, tag: j(RW, 'M1_%s_grey_%s.png' % (name, tag))
LAB = {'now': '现状（灰模预览）', 'A': 'A 纵向承托（灰模预览）', 'B': 'B 局部环抱（灰模预览）'}
for name, title, cam in (
        ('eye1_whole', '听澜 TL-26 · 采样舱外壳 · 固定眼点 1：整船外视 · 现状 / A / B · 灰模预览',
         '眼点 1：staging-p0 整船外视 exterior_front_starboard，(2600, 2700, 1300) → (261, −242, −25)，hfov 40，登船梯放下；橙色胶囊 = 178 cm 高的人（参照尺度）'),
        ('eye2_platform', '听澜 TL-26 · 采样舱外壳 · 固定眼点 2：站在检修平台看交样口 · 现状 / A / B · 灰模预览',
         '眼点 2：检修平台 R4 路线终点 (838, 224)，站姿眼高 162（Z 156）→ 看接收口 (760, 300, 112)，hfov 90（UE 默认玩家视角）；人离弓面约 80 cm，弓面顶部和最下沿出画；接收口盖合着'),
        ('aux_platform_deliver', '听澜 TL-26 · 采样舱外壳 · 辅助：眼点 2 同机位，接收口盖打开、探臂在交样位 · 现状 / A / B · 灰模预览',
         '辅助：机位同眼点 2；接收口盖开到 150°（P0 port_cover t1），探臂停在 P0 deliver 姿态，样品盒跟着探头'),
        ('aux_above', '听澜 TL-26 · 采样舱外壳 · 辅助：上方斜看连接颈一侧 · 现状 / A / B · 灰模预览',
         '辅助：(2100, 1000, 1700) → (560, 160, 100)，hfov 50；看 A 的肘板怎样落进连接颈端环、B 的两条弧肋怎样绕过弓顶')):
    sheet([(fr(name, t), LAB[t]) for t in ('now', 'A', 'B')], title, [DA, DB, CHK, cam, SRC, FLAGS], 'SX_%s.png' % name)
