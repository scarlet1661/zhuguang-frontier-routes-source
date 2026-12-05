# TL26 roof covers B, formal (Claude): one sheet.
#   RCB_formal.png  one row: staging-p0 exterior_rear_port (materials, P0 light) | oblique close-up (materials) | side elevation (one mid grey), formal scene
# Usage: python -B rcb_figs.py <work>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
FB = CK['fbx']['SM_TL26_Hull_Crew']; st = CK['study']; FR = CK['frameCompare']; SP = CK['split']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组，曝光 0；底本 candidate-drive-radiators-a 只读；不是客户端实拍'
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
CAM = '机位：左 staging-p0 原机位 exterior_rear_port (−2800, −2600, 1250) → (17, −34, −31) hfov 40，同光照同状态同人形，材质预览；中 斜上近景 (−1100, −700, 540) → (−660, −272, 283) hfov 44，材质预览；右 侧视 (−660, −880, 285) → (−660, −270, 282) hfov 46，单一中灰'
DESC = ('B 短背脊正式件：几何与选稿 B 逐点相同、件名不变。合金背脊 x −880…−440、底宽 88、顶面离船皮 8、两侧 6 cm 倒角，两端 40 cm 坡面顺圆壳收平；大盖 120×72（拆换，盖面内嵌四只齐平拉扣，整体吊起）与小盖 70×56（检查，尾边铰链坐在背脊上、前边一只拉扣，向上向后掀开）嵌在顶面里各绕一圈 1 cm 深色分缝。去掉旧 roof_unit_drive / _aft 及顶板（%d 面 / %d 三角），新增 %d 面 / %d 三角；用途为设计建议（源件下方无设备）'
        % (SP['droppedFaces'], SP['droppedTriangles'], SP['newFaces'], SP['newTriangles']))
CHK = ('选稿规则在正式场景重跑：与选稿 B 结果逐项相等（%d 项）；与现有件交叉只在 Hull_Crew/shell（让进 0.3，预期）；最高离船皮 %.2f；宽度在原 roof unit 包络内；散热板 A 与喷口三角逐角不变；采样区视线 %d/81 同现状；共面 0；碰撞不变（245 盒，roof unit 原本无盒、仍无盒）'
       % (len(st['equalToStudyB']), st['envelope']['maxOverSkin'], st['pilotSight']['visible']))
FBX = ('FBX 逐角比对（位置 / 法线 / UV0 / UV1）：SM_TL26_Hull_Crew 对 candidate-drive-radiators-a %d 面保留、−%d（四件 roof unit，按位置核对 %d/20）、+%d（按位置核对 %d/254；平面着色 %d，铰链节 12 边筒平滑 %d），%d → %d 三角；节点 / 槽 MI_TL26_Surface / UVMap+UV1 / 导出设置同底本，包围盒偏差 %.3f'
       % (FB['polygonsEqualToBase'], FB['polygonsRemoved'], FB['removedAreTheRoofUnits']['matchedByPosition'], FB['polygonsAdded'], FB['addedAreTheNewFaces']['matchedByPosition'], FB['newPolygonsFlatShaded']['flat'], FB['newPolygonsFlatShaded']['notFlat'], FB['base']['triangles'], FB['candidate']['triangles'], FB['boundsDeviationCm']))
FRM = '帧对照（正式帧 vs 选稿 B 帧，同机位同采样）：' + '；'.join('%s 逐通道最大差 %s、>8 像素 %.3f%%%s' % (k, v['maxDiffPerChannel'], v['pixelsOver8Percent'], '，像素完全相同' if v['pixelsIdentical'] else '') for k, v in FR.items())
rows = [[('后左舷原幅 · 正式场景（材质预览）', j(RW, 'M1_rear_port_look_F.png')), ('斜上近景 · 正式场景：背脊、两盖分缝、拉扣、铰链', j(RW, 'M1_roof_close_look_F.png')), ('侧视灰模 · 正式场景：背脊剖面、两端坡面、盖面板厚', j(RW, 'M1_roof_side_grey_F.png'))]]
sheet('听澜 TL-26 · 动力舱顶两处检修盖 B 短背脊 · 正式件 candidate-roof-covers-b · 整船原幅 · 近景 · 侧视', rows, [CAM, DESC, CHK, FBX, FRM, SRC, FLAGS], 'RCB_formal.png')
