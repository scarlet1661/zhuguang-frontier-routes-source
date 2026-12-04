# TL26 probe strap latch study (Claude): figures.
#   LT_poses.png    rows A | B, columns locked | just released | straps swung down, all from the player's eye (B2_01 standing point), narrow field; orange = the moving latch part
#   LT_service.png  row 1: the whole service position at B2_01_service_reach, A | B (materials as the formal B); row 2: side profiles (-Y side), latch just released, A | B
# Usage: python -B lt_figs.py <work>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']; LO = json.load(open(j(W, 'data', 'layout.json'), encoding='utf-8'))
A, Bv = CK['versions']['A'], CK['versions']['B']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组，曝光 0；底本 candidate-probe-service-b 只读；不是客户端实拍'
FLAGS = 'installed / unrealVerified / gpuVerified = false：方案对照，无 FBX，未装船、未进 Unreal、未做 GPU 验证'
W1, H1, G, LH = 1280, 720, 12, 40
def sheet(title, rows, foot, name, tw=W1, th=H1):
    cols = max(len(r) for r in rows); im = Image.new('RGB', (cols * tw + (cols + 1) * G, 56 + len(rows) * (LH + th + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
    d.text((G, 12), title, font=F(26), fill=INK)
    for r, row in enumerate(rows):
        y = 56 + r * (LH + th + G)
        for c, (t, src) in enumerate(row):
            x = G + c * (tw + G); d.text((x + 4, y + 6), t, font=F(18), fill=YEL); s_ = Image.open(src).convert('RGB'); assert s_.size == (W1, H1), src
            if (tw, th) != (W1, H1): s_ = s_.resize((tw, th), Image.LANCZOS)
            im.paste(s_, (x, y + LH))
    y = 56 + len(rows) * (LH + th + G)
    for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, name)); print(name, im.size)
fa, fb = A['fit'], Bv['fit']; ra, rb = A['released'], Bv['released']; sa, sb = A['strapSwing']['releasedLatch'], Bv['strapSwing']['releasedLatch']; ta, tb = A['takeOff'], Bv['takeOff']
CAM = '机位：玩家眼位 (838, 224, 156)（B2_01 站位），A 看向 (881.8, 251.5, 144.5) hfov 28，B 看向 (882.5, 251.5, 148) hfov 32；灰模；橙色 = 可动锁件（预览着色，不是材质）'
DESC_A = 'A 销穿端耳：绑带顶端加带孔端耳（孔 r 0.5），鞍块面外侧一只带孔耳座，销 r 0.4 穿耳座 + 端耳（单剪），外端黄色 T 柄；沿 Y 向外拔 2.1 退销（前带向 −Y，后带向 +Y），销留在耳座里，然后翻带。黄柄是拔的，不是放倒的'
DESC_B = 'B 压钩：鞍块顶上 U 形耳座（两块带孔板 + 挡块），钩轴 r 0.5 穿板孔；钩桥跨过端耳顶、钩嘴挂在端耳 −X 面（承力面，间隙 0.1），黄柄立在槽里靠着挡块。黄柄向船首放倒 60°，钩嘴先竖直抬起、离开端耳顶 %.1f，然后翻带' % rb['noseLiftCm']
CHK = ('核对（两版全过）：销/轴与孔 0 交叉、径向 %.2f（同件改成实心盒会有 A %d / B %d 处交叉 = 互穿）；锁住时绑带转 3° 就撞锁件（A/B 首撞 %g° / %g°）、抽筒 %d 处交叉 = 抽不出；脱开后翻带 0 交叉，端耳离耳座最近 A %.2f / B %.2f，离鞍块面 0° 时 0.2、−3° 起 ≥ %.2f；抽筒路径最近 %.2f、0 交叉；耳座底离杆顶 A %.1f / B %.1f'
       % (fa['radialClearanceCm'], fa['crossingsIfSolid'], fb['crossingsIfSolid'], -A['strapSwing']['lockedLatch']['firstBlockedDeg'], -Bv['strapSwing']['lockedLatch']['firstBlockedDeg'], ta['strapsClosedLocked']['crossingsAlongPath'],
          sa['minEarToLugsCm'], sb['minEarToLugsCm'], min(sa['minEarToBlockFrom3DegCm'], sb['minEarToBlockFrom3DegCm']), min(ta['strapsOpenLatchReleased']['minAlongPathCm'], tb['strapsOpenLatchReleased']['minAlongPathCm']),
          ta['strapsOpenLatchReleased']['lugsToRodTopCm'], tb['strapsOpenLatchReleased']['lugsToRodTopCm']))
rows = [[('A 锁住：销穿过耳座和端耳，T 柄贴着耳座', j(RW, 'M1_lockA_grey_A.png')), ('A 刚脱开：两销各向外拔 2.1，销头离开端耳 %.2f，仍在耳座里 %.1f' % (ra['latchToEarCm'], ra['shankStillInLug']['SM_TL26_PV_LatchPinF']['overlapCm']), j(RW, 'M1_relA_grey_A.png')), ('A 绑带翻下 90°：端耳随箍落下，销和耳座留在鞍块上', j(RW, 'M1_openA_grey_A.png'))],
        [('B 锁住：钩桥跨过端耳，钩嘴压在端耳 −X 面，黄柄立在耳座槽里', j(RW, 'M1_lockB_grey_B.png')), ('B 刚脱开：黄柄向船首放倒 60°，钩嘴抬离端耳顶 %.1f' % rb['noseLiftCm'], j(RW, 'M1_relB_grey_B.png')), ('B 绑带翻下 90°：端耳从抬起的钩嘴下落下，耳座和钩留在鞍块上', j(RW, 'M1_openB_grey_B.png'))]]
sheet('听澜 TL-26 · 探头检修位绑带锁件 · A 销穿端耳 / B 压钩 · 锁住 · 刚脱开 · 绑带翻下（玩家眼位局部灰模，同比例）', rows, [CAM, DESC_A, DESC_B, CHK, SRC, FLAGS], 'LT_poses.png')
CAM2 = '机位：上排 B2_01_service_reach (838, 224, 156) → (884, 249, 134) hfov 62，检修门开，材质预览，锁住态；下排 细看灰模，刚脱开态：A 俯前视 (864, 236, 166) → (881.8, 245.5, 144.6) hfov 30，B 低前视 (855, 238.5, 150) → (881.5, 245.5, 146) hfov 30'
SPACE = ('空间：A 前带装不下双耳座 U 形夹——拔销 3.8 + 销头 1.7 = 5.5 > 耳座到样筒端面 (y 236.6) 5.6 − 轴环 0.6，销头会拔进样筒里，所以改单耳座（外侧），余 1.1；'
         'B 黄柄不能向玩家放倒——绑带端高度 (z 144–148) 的任何枢轴，柄向 −X 放倒后都落在 x ≤ 873.2、z ≤ 151.5，正是样筒抽出 16 后提起 10 时探杆扫过的位置（杆 y 237–263），所以柄向船首放倒，钩座放到鞍块顶上')
LOAD = ('承力与脱开方向：绑带受杆外推，顶端向 −X 拉。A：端耳孔壁 → 销（单剪）→ 耳座 → 鞍块；退销沿 Y 向外，与受力方向垂直。B：端耳 −X 面 → 钩嘴 → 钩桥 → 轴 → 耳座板 → 鞍块；钩嘴承力面中心比枢轴高 0.1，拉力把黄柄压向挡块而不是推开；脱开时钩嘴与枢轴同高，先竖直抬起再偏向 +X')
RUB = ('翻带擦碰：端耳 +X 面离鞍块面 0.2，绕铰链转开后 −3° 时 %.2f、−6° 时 %.2f、−12° 时 %.2f（箍端自身与鞍块的 0–0.2 擦碰同正式件）；A 端耳从耳座内侧经过 %.1f，B 端耳在两板之间经过 %.2f；翻到底离筒 %.2f'
       % (sa['earToBlockByDeg']['-3'], sa['earToBlockByDeg']['-6'], sa['earToBlockByDeg']['-12'], sa['minEarToLugsCm'], sb['minEarToLugsCm'], sa['strapToCartridgeOpenCm']))
REACH = '手够：肩点 (838, 224, 134) 到 A 前/后 T 柄 %.1f / %.1f，到 B 前/后黄柄 %.1f / %.1f（限 75）；采样区视线 %d/81 同一批点；共面 0；UE 退化限 OK' % (*A['reach']['handlesCm'].values(), *Bv['reach']['handlesCm'].values(), A['sight']['visible'])
rows2 = [[('A · 原大检修位（锁住，材质预览）', j(RW, 'M1_reachA_look_A.png')), ('B · 原大检修位（锁住，材质预览）', j(RW, 'M1_reachB_look_B.png'))],
         [('A · 俯前视细看，刚脱开：外侧耳座、旁边的端耳、退出端耳仍在耳座里的销杆、轴环、T 柄', j(RW, 'M1_sideA_grey_A.png')), ('B · 低前视细看，刚脱开：钩嘴抬在端耳 −X 面上方，钩桥、毂在后，两板之间黄柄向船首', j(RW, 'M1_sideB_grey_B.png'))]]
sheet('听澜 TL-26 · 探头检修位绑带锁件 · 原大检修位与细看 · A | B', rows2, [CAM2, SPACE, LOAD, RUB, REACH, SRC, FLAGS], 'LT_service.png')
