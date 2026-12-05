# TL26 drive radiators A, formal (Claude): one sheet.
#   RDA_formal.png  row 1: the two staging-p0 exterior cameras (materials, P0 light), formal scene | row 2: root oblique along the gap, root from below (one mid grey)
# Usage: python -B rd2_figs.py <work>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
FB = CK['fbx']['SM_TL26_Hull_Crew']; st = CK['study']; FR = CK['frameCompare']; SP = CK['split']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组，曝光 0（仰视 +0.7）；底本 candidate-probe-latch-b 只读；不是客户端实拍'
FLAGS = 'installed / unrealVerified / gpuVerified = false：正式 FBX 已出，未装船、未进 Unreal、未做 GPU 验证'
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
CAM = '机位：上排 staging-p0 原机位 exterior_front_starboard (2600, 2700, 1300) → (261, −242, −25) / exterior_rear_port (−2800, −2600, 1250) → (17, −34, −31)，hfov 40，同光照同状态同人形，材质预览；下排 板根斜视 (−1150, −500, 250) → (−640, −456, 90) hfov 30 / 补充仰视 (−640, −570, −200) → (−640, −462, 45) hfov 40（地面隐藏，曝光 +0.7），单一中灰'
DESC = ('A 薄壁压道板正式件：几何与选稿 A 逐点相同，仅鞍座件改名 rad_a_saddle（平面着色）。每舷：整张 2.4 石墨板 + 两端 8 cm 回折折边；根部 r 6.5 合金集管；3 组 U 形压道（外凸 2.5）从集管分出；中下站两根 r 3.5 供回管 + 波纹接头从船壳进接管块；5 根 6×6 撑杆 + 14×14 鞍座 + 18×18 安装脚。去掉旧 radiator / rib / strut / foot（%d 面 / %d 三角），新增 %d 面 / %d 三角'
        % (SP['droppedFaces'], SP['droppedTriangles'], SP['newFaces'], SP['newTriangles']))
CHK = ('选稿规则在正式场景重跑：与选稿 A 结果逐项相等（%d 项）；与现有件交叉只在 Hull_Crew/shell（预期嵌入）；板内面到船壳 %s；外凸 %.2f；采样区视线 %d/81 同现状；共面 0；碰撞不变（245 盒，散热板原本无盒、仍无盒）'
       % (len(st['equalToStudyA']), st['outlinePort']['innerPlaneToHullCm'], st['outlinePort']['maxProudOfCurrentOuterFaceCm'], st['pilotSight']['visible']))
FBX = ('FBX 逐角比对（位置 / 法线 / UV0 / UV1）：SM_TL26_Hull_Crew 对 candidate-b2-g3-exterior-works %d 面保留、−%d（八件旧散热板，按位置核对 %d/292）、+%d（按位置核对 %d/496，全部平面着色），%d → %d 三角；节点 / 槽 MI_TL26_Surface / UVMap+UV1 / 导出设置同底本，包围盒偏差 %.3f'
       % (FB['polygonsEqualToBase'], FB['polygonsRemoved'], FB['removedAreTheRadiators']['matchedByPosition'], FB['polygonsAdded'], FB['addedAreTheNewFaces']['matchedByPosition'], FB['base']['triangles'], FB['candidate']['triangles'], FB['boundsDeviationCm']))
FRM = '帧对照（正式帧 vs 选稿 A 帧，同机位同采样）：' + '；'.join('%s 逐通道最大差 %s、>8 像素 %.3f%%%s' % (k, v['maxDiffPerChannel'], v['pixelsOver8Percent'], '，像素完全相同' if v['pixelsIdentical'] else '') for k, v in FR.items())
rows = [[('前右舷原幅 · 正式场景（材质预览）', j(RW, 'M1_front_sb_look_F.png')), ('后左舷原幅 · 正式场景（材质预览）', j(RW, 'M1_rear_port_look_F.png'))],
        [('板根斜视灰模：板面、端折边、顶沿，缝里撑杆 + 鞍座落到安装脚', j(RW, 'M1_root_grey_F.png')), ('补充仰视灰模：根部集管，中站供回管 + 波纹接头从船壳进接管块', j(RW, 'M1_root_below_grey_F.png'))]]
sheet('听澜 TL-26 · 两舷外置散热板 A 薄壁压道 · 正式件 candidate-drive-radiators-a · 整船原幅 · 板根', rows, [CAM, DESC, CHK, FBX, FRM, SRC, FLAGS], 'RDA_formal.png')
