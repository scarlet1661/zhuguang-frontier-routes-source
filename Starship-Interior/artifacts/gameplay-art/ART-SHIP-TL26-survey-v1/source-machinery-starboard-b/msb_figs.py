# TL26 machinery-room starboard cabinet B, formal (Claude): one sheet, tiles native 1280 x 720.
#   MSB_formal.png  row 1: door station  now (study frame) | formal OFF | aisle station formal OFF      row 2: grey close-up formal OFF | ON | the study's plan + elevation figure
# Usage: python -B msb_figs.py <work> <preview-machinery-starboard dir>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W, PRE = sys.argv[1:3]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); PRW = j(PRE, 'views', 'raw'); OUT = j(W, 'views'); CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
st, FB, NP, FR, CD = CK['study'], CK['fbx'], CK['newParts'], CK['frameCompare'], CK['collision']; IC, HAND = 'SM_TL26_Interior_Crew', 'SM_TL26_IsoHandle'; fb = FB[IC]; m = st['mechanism']; sd = st['stand']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组（舱内点光 (−300, −270, 240) + 太阳 + 灰天空），曝光 0，AgX；底本 candidate-machinery-module-b 只读；不是客户端实拍'
FLAGS = 'installed / unrealVerified / gpuVerified = false：正式 FBX 已出，未装船、未进 Unreal、未做 GPU 验证'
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
CAM = '机位：上排左 现状（选稿帧，底本整船）与正式件 门口站位 眼 (−150, −270, 162) → (−340, −210, 95) hfov 76（门开）；上排右 过道站位 眼 (−245, −255, 162) → (−305, −195, 118) hfov 60；下排 灰模近景 眼 (−250, −222, 150) → (−303, −195, 112) hfov 60，OFF / ON（手柄涂人形橙色）；右下为选稿的平面 + 立面示意'
DESC = ('B 内凹操作龛正式件：几何与选稿 B 完全相同。SM_TL26_Interior_Crew 重出：machine_starboard 换掉朝过道一面，开 70 × 62 × 20 的操作龛（liner_tech 壁、合金口沿凸 1、一块 0.4 折板 + 4 只隔套螺钉、隔离开关体 + 轴座、r 13 护圈 + 三立柱、线束 + 压线夹 + 90° 弯头 + 背板锁紧螺母，+%d 面 %d 三角）；'
        '新件 SM_TL26_IsoHandle（%d 三角：轮毂 + 黄色手柄 10 + 旋钮），按 OFF 姿态建模' % (fb['polygonsAdded'], st['byPart'][IC], NP[HAND]['candidate']['triangles']))
MECH = ('机构（data/placements.json）：iso_handle 绕 +Y 过 (x −315, z 118) 转 0…+90°（t0 OFF 手柄朝下，t1 ON 手柄朝端墙 −X），与左舷 service_module / 压钩无关；手柄最大半径 %.1f < 护圈内径 %.1f，旋钮在护圈平面之后；扫掠 0…90° 每 5° 对固定件 0 交叉（轴座作轴承，轮毂让进 0.1）'
        % (m['guardRing']['handleMaxRadius'], m['guardRing']['ringInnerRadius']))
CHK = ('选稿规则在正式场景重跑：与选稿 B 结果逐项相等（%d 项，仅零件改名）；与现有件交叉只有新面板与甲板面（预期）；共面 0；龛内无凸出，口沿凸 %.1f；站位（模块抽到止挡）：人形离模块 %.1f、离右舷面 %.1f、离手柄 %.1f'
       % (len(st['equalToStudyB']), max(st['proudOfFace']['cm'].values()), sd['toPulledModule'], sd['toStarboardFacePlane'], sd['toHandleOff']))
FBX = ('FBX 逐角比对（位置 / 法线 / UV0 / UV1）：Interior_Crew 对 candidate-machinery-module-b（39f04ec5）%d 面保留、−1（machine_starboard 朝过道面，按位置核对 %d/1）、+%d，%d → %d 三角；手柄节点 / 材质槽 MI_TL26_Surface / UVMap+UV1 / 导出设置同 Interior_Crew 底本，包围盒偏差 < 0.01'
       % (fb['polygonsEqualToBase'], fb['removedIsMachineStarboardFace']['matchedByPosition'], fb['polygonsAdded'], fb['base']['triangles'], fb['candidate']['triangles']))
COL = ('碰撞提案（data/collision-proposal.json，%d → %d 盒）：machine_starboard 一盒换成龛四周五盒（同体积减龛）；手柄一只活动盒随 iso_handle 走 t0 / t1，两态都在龛内；口沿、折板、开关体、护圈、线束与配件为无盒图形；过道与门洞不变'
       % (CD['baseCounts']['total'], CD['counts']['total']))
FRM = '帧对照（正式帧 vs 选稿 B 帧，同机位同采样）：' + '；'.join('%s 逐通道最大差 %s、>8 像素 %.3f%%%s' % (k, v['maxDiffPerChannel'], v['pixelsOver8Percent'], '，像素完全相同' if v['pixelsIdentical'] else '') for k, v in FR.items())
rows = [[('现状 · 门口站位（选稿帧）', j(PRW, 'M1_door_look_now.png')), ('正式件 · 门口站位 · OFF', j(RW, 'M1_door_look_cand.png')), ('正式件 · 过道站位转身 · OFF', j(RW, 'M1_oblique_look_cand.png'))],
        [('正式件 · 灰模近景 · OFF：护圈里手柄朝下；线束 → 压线夹 → 弯头 → 背板螺母', j(RW, 'M1_close_off_grey_cand.png')), ('正式件 · 灰模近景 · ON：手柄扳向端墙 90°，仍在护圈里', j(RW, 'M1_close_on_grey_cand.png')), ('选稿平面 + 立面（尺寸、站位）', j(PRE, 'views', 'MS_plan.png'))]]
sheet('听澜 TL-26 · 机务舱右舷机柜 电源隔离位 B 内凹龛 · 正式件 candidate-machinery-starboard-b · 现状 | 正式 | 近景 OFF / ON · CPU 预览', rows, [CAM, DESC, MECH, CHK, FBX, COL, FRM, SRC, FLAGS], 'MSB_formal.png')
