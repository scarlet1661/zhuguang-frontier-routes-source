# TL26 probe strap latch B, formal (Claude): one sheet.
#   LTB_formal.png  row 1: the service position at B2_01_service_reach (materials), locked | oblique grey, taken apart (hooks laid, straps open, cartridge lifted)
#                   row 2: from the player's eye: locked | just released | straps swung down (grey, orange = the hook parts)
# Usage: python -B ltb_figs.py <work>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
st, FB, NP, FR = CK['study'], CK['fbx'], CK['newParts'], CK['frameCompare']; HEAD, STRAP = 'SM_TL26_Probe_Head', 'SM_TL26_ProbeStrap'
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组，曝光 0；底本 candidate-probe-service-b 只读；不是客户端实拍'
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
rb, sb, tb = st['released'], st['strapSwing']['releasedLatch'], st['takeOff']
CAM = '机位：上排左 B2_01_service_reach (838, 224, 156) → (884, 249, 134) hfov 62，检修门开，材质预览；上排右 腕侧斜视灰模 (828, 316, 194) → (884, 252, 131) hfov 54，taken_off 态，站位画人体胶囊；下排 玩家眼位 (838, 224, 156) → (882.5, 251.5, 148) hfov 32 灰模，橙色 = 钩件（预览着色，不是材质）'
DESC = ('B 压钩正式件：几何与选稿 B 完全相同。鞍块顶 U 形耳座（两块带孔板 + 挡块，归 SM_TL26_Probe_Head，+172 面）；绑带顶端端耳（归 SM_TL26_ProbeStrap，+12 面，去掉旧中高销 carrier_latch 10 面）；钩件 SM_TL26_ProbeHookF / R（各 %d 三角）：轴 r 0.5 穿板孔 r 0.6，钩桥跨端耳顶，钩嘴压端耳 −X 面，黄柄立在槽里靠挡块；向船首放倒 60° 钩嘴抬 %.1f，再翻带 90°，再抽筒 −X 16 提 10'
        % (NP['SM_TL26_ProbeHookF']['candidate']['triangles'], rb['noseLiftCm']))
CHK = ('选稿规则在正式场景重跑：与选稿 B 结果逐项相等（%d 项，仅钩件改名）；轴与孔 0 交叉、径向 %.2f（实心会有 %d 处交叉）；锁住时绑带转 %g° 就撞钩、抽筒 %d 处交叉；脱开后翻带 0 交叉，端耳过两板之间 %.2f，离鞍块面 −3° 起 ≥ %.2f；抽筒路径最近 %.2f、0 交叉；手够前/后黄柄 %.1f / %.1f（限 75）；采样区视线 %d/81 同一批点；共面 0'
       % (len(st['equalToStudyB']), st['fit']['radialClearanceCm'], st['fit']['crossingsIfSolid'], -st['strapSwing']['lockedLatch']['firstBlockedDeg'], tb['strapsClosedLocked']['crossingsAlongPath'], sb['minEarToLugsCm'], sb['minEarToBlockFrom3DegCm'],
          tb['strapsOpenLatchReleased']['minAlongPathCm'], *st['reach']['handlesCm'].values(), st['sight']['visible']))
FBX = ('FBX 逐角比对（位置 / 法线 / UV0 / UV1）：Probe_Head 对 candidate-probe-service-b %d 面全保留、+%d、−0，%d → %d 三角；ProbeStrap %d 面保留、−%d（carrier_latch，按位置核对 %d/10）、+%d，%d → %d 三角；钩件节点 / 材质槽 MI_TL26_Surface / UVMap+UV1 / 导出设置同头部底本，包围盒偏差 < 0.01，后钩 = 前钩关于 y %.1f 镜像（点集相同）；碰撞方案不变（245 盒，新件随头部运动、无盒）'
       % (FB[HEAD]['polygonsEqualToBase'], FB[HEAD]['polygonsAdded'], FB[HEAD]['base']['triangles'], FB[HEAD]['candidate']['triangles'], FB[STRAP]['polygonsEqualToBase'], FB[STRAP]['polygonsRemoved'], FB[STRAP]['removedAreCarrierLatch']['matchedByPosition'], FB[STRAP]['polygonsAdded'],
          FB[STRAP]['base']['triangles'], FB[STRAP]['candidate']['triangles'], NP['aftIsForeMirrored']['aboutY']))
FRM = '帧对照（正式帧 vs 选稿 B 帧，同机位同采样）：' + '；'.join('%s 逐通道最大差 %s、>8 像素 %.3f%%%s' % (k, v['maxDiffPerChannel'], v['pixelsOver8Percent'], '，像素完全相同' if v['pixelsIdentical'] else '') for k, v in FR.items())
rows = [[('原大检修位 · 锁住（材质预览）', j(RW, 'M1_reach_look_cand.png')), ('腕侧斜视 · 钩放倒、绑带翻下、样筒抽出提起（灰模）', j(RW, 'M1_obl_grey_cand.png'))],
        [('锁住：钩桥跨端耳，钩嘴压端耳 −X 面，黄柄立在槽里', j(RW, 'M1_lock_grey_cand.png')), ('刚脱开：黄柄向船首放倒 60°，钩嘴抬离端耳顶 %.1f' % rb['noseLiftCm'], j(RW, 'M1_rel_grey_cand.png')), ('绑带翻下 90°：端耳从钩嘴下落下，耳座和钩留在鞍块上', j(RW, 'M1_open_grey_cand.png'))]]
sheet('听澜 TL-26 · 探头检修位绑带锁件 B 压钩 · 正式件 candidate-probe-latch-b · 原大 · 拆开 · 锁住 · 刚脱开 · 绑带翻下', rows, [CAM, DESC, CHK, FBX, FRM, SRC, FLAGS], 'LTB_formal.png')
