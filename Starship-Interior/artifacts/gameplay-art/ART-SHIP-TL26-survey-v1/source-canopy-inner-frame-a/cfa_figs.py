# TL26 canopy inner frame A, formal (Claude): figures.
#   CFA_before_after.png  now | formal A, native 1280 x 720 tiles; rows: pilot forward (r2-helm-forward camera), oblique on the central joint, standing behind the helm seat
#                         (the now frames of the first two rows are the preview's now frames: same base scene, cameras, script and samples)
#   CFA_collar.png        the collar region of the joint grey frames, preview A | formal A, pixels repeated 2x (no filtering): the frame bands now end under the raised rim
# Usage: python -B cfa_figs.py <work> <preview-canopy-inner-frame dir>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W, PRE = sys.argv[1:3]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组，材质预览（汐原现有色区），曝光 0；左右两列同机位、同灯光、同焦距；不是客户端实拍'
FLAGS = 'installed / unrealVerified / gpuVerified = false：未装船、未进 Unreal、未做 GPU 验证'
SP = CK['split']; FB = CK['fbx']['SM_TL26_Interior_Crew']; st = CK['study']
DESC = ('A 正式件：窗框、斜柱、领口、窗台裙边用舱壁色区（bulkhead），密封唇用垫圈色区（gasket）；SM_TL26_Interior_Crew %d → %d 三角形（新增 %d 个面 / %d 三角形，原有 %d 个多边形逐角不变）'
        % (SP['interiorCrewTrianglesBase'], SP['interiorCrewTriangles'], SP['newFaces'], SP['newTriangles'], FB['polygonsEqualToBase']))
g0 = sum(st['forwardGlassPxNow'][k] for k in ('pane_canopy_port', 'pane_canopy_top', 'pane_canopy_starboard')); g1 = sum(st['forwardGlassPx'][k] for k in ('pane_canopy_port', 'pane_canopy_top', 'pane_canopy_starboard'))
CHK = ('核对全部通过：只接入圆头衬板（领口压入 0.1）；与玻璃 0 交叉、最近 %.2f；正前方玻璃可见 %d → %d px（%+.1f%%）；转椅 80° 驾驶员采样区 %d/81，与现状同一批点，新增遮挡 0；'
       '碰撞提案不变（241 个盒，风挡衬板和圆头本来就没有盒）' % (st['minDistToGlassCm'], g0, g1, 100.0 * (g1 - g0) / g0, st['sight']['visible']))
NOWSRC = {'fwd': j(PRE, 'views', 'raw', 'M1_fwd_look_now.png'), 'joint': j(PRE, 'views', 'raw', 'M1_joint_look_now.png'), 'walkin': j(RW, 'M1_walkin_look_now.png')}
ROWS = [('fwd', '驾驶员正前方原机位 (1012, −230, 120) → (1400, −230, 130)，hfov 76'), ('joint', '斜看中央接头 (1140, −370, 165) → (1278, −262, 100)，hfov 62'),
        ('walkin', '辅助 · 站在驾驶椅后 (925, −255, 165) → (1283, −262, 110)，hfov 90')]
W1, H1, G, LH = 1280, 720, 12, 40; foot = [DESC, CHK, SRC, FLAGS]
im = Image.new('RGB', (2 * W1 + 3 * G, 56 + len(ROWS) * (LH + H1 + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 驾驶舱风挡内框 A 一体浅折边窗柱 · 正式件 · 同机位前后对比（材质预览）', font=F(26), fill=INK)
for r, (nm, lab) in enumerate(ROWS):
    y = 56 + r * (LH + H1 + G)
    for c, (src, t) in enumerate(((NOWSRC[nm], '现状'), (j(RW, 'M1_%s_look_cand.png' % nm), 'A 正式件'))):
        x = G + c * (W1 + G); d.text((x + 4, y + 6), '%s · %s' % (t, lab), font=F(20), fill=YEL)
        s_ = Image.open(src).convert('RGB'); assert s_.size == (W1, H1); im.paste(s_, (x, y + LH))
y = 56 + len(ROWS) * (LH + H1 + G)
for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
im.save(j(OUT, 'CFA_before_after.png')); print('CFA_before_after.png', im.size)
box = (400, 150, 800, 450); tiles = [Image.open(q).convert('RGB').crop(box) for q in (j(PRE, 'views', 'raw', 'M1_jointG_grey_A.png'), j(RW, 'M1_jointG_grey_cand.png'))]
tiles = [t.resize((t.width * 2, t.height * 2), Image.NEAREST) for t in tiles]
im = Image.new('RGB', (2 * tiles[0].width + 3 * G, 56 + LH + tiles[0].height + G + 28 * 3), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '圆头领口上缘 · 斜看灰模（原帧 x %d–%d、y %d–%d 裁出，像素放大 2 倍，未插值）' % (box[0], box[2], box[1], box[3]), font=F(24), fill=INK)
for c, lab in enumerate(('选稿 A（领口外沿高 1.5）', 'A 正式件（领口外沿抬到 2.8）')):
    x = G + c * (tiles[0].width + G); d.text((x + 4, 60), lab, font=F(20), fill=YEL); im.paste(tiles[c], (x, 56 + LH))
y = 56 + LH + tiles[0].height + G
for i, t in enumerate(['选稿里 2.0 高的窗框带在领口外沿（1.5 高）上露出一圈小折面；正式件把领口外沿抬到 2.8，窗框带收进外沿下面，其余件逐点不变',
                       SRC.replace('材质预览（汐原现有色区）', '灰模（单一灰材质）')]): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
im.save(j(OUT, 'CFA_collar.png')); print('CFA_collar.png', im.size)
