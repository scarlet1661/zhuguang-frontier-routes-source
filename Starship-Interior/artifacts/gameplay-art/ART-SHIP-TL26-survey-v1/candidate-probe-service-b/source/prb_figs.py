# TL26 probe service position B, formal (Claude): figures.
#   PRB_before_after.png  row 1: now | formal B from B2_01_service_reach (the now frame is the preview's: same base scene, camera, script and samples); row 2: oblique grey taken apart | clamped
#   PRB_hinge.png         row 1: the open straps in the oblique grey frame, preview B | formal B, pixels repeated 2x (no filtering); row 2: the hinge detail frame (player's side, low, probe clamped)
# Usage: python -B prb_figs.py <work> <preview-probe-service dir>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W, PRE = sys.argv[1:3]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组，曝光 0；同机位、同灯光、同焦距；不是客户端实拍'
FLAGS = 'installed / unrealVerified / gpuVerified = false：未装船、未进 Unreal、未做 GPU 验证'
SP = CK['split']; FB = CK['fbx']; NP = CK['newParts']; st = CK['study']; P = SP['parts']
DESC = ('B 正式件：SM_TL26_ProbeMount %d → %d 三角形（脚座、立座、前臂垫 + 胶顶、侧挡，原 %d 个多边形逐角不变）；SM_TL26_Probe_Head %d → %d（4 对铰链耳加入，绑带和销 46 个多边形移出）；'
        '新件 SM_TL26_ProbeStrap %d（绑带 + 销 + 内面 + 端盖 + 卷耳）、SM_TL26_ProbeLeverF / R 各 %d；色区只用现有 graphite / gasket / alloy / rail'
        % (FB['SM_TL26_ProbeMount']['base']['triangles'], FB['SM_TL26_ProbeMount']['candidate']['triangles'], FB['SM_TL26_ProbeMount']['polygonsEqualToBase'], FB['SM_TL26_Probe_Head']['base']['triangles'], FB['SM_TL26_Probe_Head']['candidate']['triangles'],
           NP['SM_TL26_ProbeStrap']['candidate']['triangles'], NP['SM_TL26_ProbeLeverF']['candidate']['triangles']))
sp = st['probeSweep']['stowedPose']
CHK = ('核对全部通过：收回位接点 %.1f（%s / %s）；探臂 P0 全序列离固定件 ≥ %.2f；绑带翻开与鞍块 0 交叉、开到底离筒 %.2f；扳手放倒最近 %.1f；抽筒路径最近 %.2f、0 交叉；R4 余量 %.1f；采样区 %d/81 同一批点；共面 0；碰撞提案 +4 盒（%d → %d）'
       % (sp['distanceCm'], sp['fixed'].split('/')[-1], sp['moving'].split('/')[-1], st['probeSweep']['worstMovingCm'], st['strapSweep']['openCm']['cartridge'], st['leverThrow']['minCm'], st['takeOffPath']['minAlongPathCm'],
          st['routes']['R4_probe_service']['marginToCapsuleCm'], st['sight']['visible'], CK['collision']['baseCounts']['total'], CK['collision']['counts']['total']))
W1, H1, G, LH = 1280, 720, 12, 40
CAMS = '机位：上排 B2_01_service_reach (838, 224, 156) → (884, 249, 134)，hfov 62，检修门开，探头收回夹紧，材质预览；下排 斜侧灰模 (828, 316, 194) → (884, 252, 131)，hfov 54，从腕部一侧看，玩家在左'
foot = [CAMS, DESC, CHK, SRC, FLAGS]
ROWS = [(('现状 · 选稿包的现状帧（同底本、同机位、同采样）', j(PRE, 'views', 'raw', 'M1_reach_look_now.png')), ('B 正式件 · 材质预览', j(RW, 'M1_reach_look_cand.png')), ''),
        (('B 正式件 · 拆开：扳手放倒、绑带翻开 90°、筒连托芯抽出 16 提起 10；橙色胶囊 = 站位', j(RW, 'M1_obl_grey_cand.png')), ('B 正式件 · 收回夹紧', j(RW, 'M1_oblC_grey_cand.png')), '')]
im = Image.new('RGB', (2 * W1 + 3 * G, 56 + len(ROWS) * (LH + H1 + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 探头检修位 B 操作者侧解锁与取件 · 正式件 · 同机位前后对比', font=F(26), fill=INK)
for r, (c0, c1, cam) in enumerate(ROWS):
    y = 56 + r * (LH + H1 + G)
    for c, (t, src) in enumerate((c0, c1)):
        x = G + c * (W1 + G); d.text((x + 4, y + 6), t, font=F(18), fill=YEL)
        s_ = Image.open(src).convert('RGB'); assert s_.size == (W1, H1); im.paste(s_, (x, y + LH))
y = 56 + len(ROWS) * (LH + H1 + G)
for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
im.save(j(OUT, 'PRB_before_after.png')); print('PRB_before_after.png', im.size)
box = (380, 360, 780, 620); tiles = [Image.open(q).convert('RGB').crop(box) for q in (j(PRE, 'views', 'raw', 'M1_obl_grey_B.png'), j(RW, 'M1_obl_grey_cand.png'))]
tiles = [t.resize((t.width * 2, t.height * 2), Image.NEAREST) for t in tiles]; det = Image.open(j(RW, 'M1_hinge_grey_cand.png')).convert('RGB'); assert det.size == (W1, H1)
TW = max(2 * tiles[0].width + 3 * G, W1 + 2 * G); fr = CK['frameCompare']['obl']
foot = ['选稿里绑带是 B2 的开口 C 形壳，翻开后从内侧看是空壳，铰链端只是贴着鞍块转；正式件给每道绑带补内面（r 6.7，15° 弦）、两端封口（缩进鞍块面 0.1），并在铰链轴上加卷耳（r 1.0，夹在探头铰链耳之间），其余逐点不变',
        '同机位帧差（斜侧拆开态）：逐通道最大差 %s，差超过 8 的像素 %.2f %%，范围 x %d–%d、y %d–%d' % (fr['maxDiffPerChannel'], fr['pixelsOver8Percent'], *((fr['over8Box'][0], fr['over8Box'][2], fr['over8Box'][1], fr['over8Box'][3]) if fr['over8Box'] else (0, 0, 0, 0))),
        SRC.replace('材质预览（汐原现有色区）', '灰模'), FLAGS]
im = Image.new('RGB', (TW, 56 + LH + tiles[0].height + G + LH + H1 + G + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '绑带铰链 · 斜侧灰模拆开态（原帧 x %d–%d、y %d–%d 裁出，像素放大 2 倍，未插值）与玩家侧细看' % (box[0], box[2], box[1], box[3]), font=F(24), fill=INK)
for c, lab in enumerate(('选稿 B（开口壳，无卷耳）', 'B 正式件（内面、端盖、卷耳）')):
    x = G + c * (tiles[0].width + G); d.text((x + 4, 60), lab, font=F(20), fill=YEL); im.paste(tiles[c], (x, 56 + LH))
y = 56 + LH + tiles[0].height + G; d.text((G + 4, y + 6), 'B 正式件 · 玩家侧低机位细看 (862, 240, 116) → (882.7, 252, 130)，hfov 40：夹紧态，鞍块底的卷耳夹在铰链耳之间，绑带端头封口，扳手立着', font=F(18), fill=YEL); im.paste(det, (G, y + LH))
y += LH + H1 + G
for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
im.save(j(OUT, 'PRB_hinge.png')); print('PRB_hinge.png', im.size)
