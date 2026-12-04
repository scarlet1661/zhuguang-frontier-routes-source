# TL26 sample module exterior A, formal (Claude): figures and the frame comparison.
#   SXA_before_after.png   now | formal A, material preview, native 1280 x 720 tiles; rows: fixed eye 1 (whole ship), fixed eye 2 (on the service platform), eye 2 with the cover open and the probe
#                          at deliver, from above (neck side)
#   SXA_eye1_detail.png    the sample module region of the eye-1 frames, now | formal A, enlarged 2x (pixels repeated, no filtering) to read the carrier from the whole-ship view
#   data/frame-compare.json   formal grey frames against the chosen study grey frames (same cameras): per-channel max difference, share of pixels off by more than 8, MD5
# Usage: python -B sxa_figs.py <work> <preview-sample-exterior dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, STUDY = sys.argv[1:3]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); SP = json.load(open(j(W, 'data', 'split.json'), encoding='utf-8'))
assert CK['allPassed']
fr = lambda name, kind, tag: j(RW, 'M1_%s_%s_%s.png' % (name, kind, tag))
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组，材质预览（汐原现有色区），曝光 0；左右两列同机位、同灯光、同焦距；不是客户端实拍'
FLAGS = 'installed / unrealVerified / gpuVerified = false：未装船、未进 Unreal、未做 GPU 验证'
DESC = ('A 纵向承托正式件：承托脊、肘板、接收口外框用石墨色区（graphite，与探臂座横梁同色），脊下压条用箍环金属色区（ring，与三道箍环同色），螺栓用 alloy；'
        'SM_TL26_Hull_Sample %d → %d 三角形（新增 %d，选稿是 %d）' % (SP['hullSampleTrianglesBase'], SP['hullSampleTriangles'], SP['newTriangles'], SP['studyNewTriangles']))
R = CK['study']['equalToStudyA']
CHK = ('核对全部通过：底本 1,735 个多边形逐角不变、新增 %d；接收口盖全扫掠 ≥ %.1f；探臂 + 样品盒全序列 ≥ %.1f；离栏杆 %.1f；R4 余量 %.1f；驾驶员采样区 %d/81（同现状）；'
       '平台上任何站位的人体胶囊离新件 ≥ %.1f，不加碰撞盒' % (SP['newFaces'], R['coverSweep']['formal'][0], R['probeSweep']['formal'], R['platformDistanceCm']['formal'], R['routes']['formal'],
                                                   R['pilotSight']['formal'][0], CK['collision']['reach']['minMarginCm']))
ROWS = [('eye1_whole', '固定眼点 1 · 整船外视 exterior_front_starboard (2600, 2700, 1300) → (261, −242, −25)，hfov 40'),
        ('eye2_platform', '固定眼点 2 · 检修平台 R4 终点站姿 (838, 224, 156) → (760, 300, 112)，hfov 90'),
        ('aux_platform_deliver', '辅助 · 眼点 2，接收口盖打开、探臂在交样位'),
        ('aux_above', '辅助 · 上方斜看 (2100, 1000, 1700) → (560, 160, 100)，hfov 50')]
W1, H1, G, LH = 1280, 720, 12, 40; foot = [DESC, CHK, SRC, FLAGS]
im = Image.new('RGB', (2 * W1 + 3 * G, 56 + len(ROWS) * (LH + H1 + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 采样舱外壳 A 纵向承托 · 正式件 · 同机位前后对比（材质预览）', font=F(26), fill=INK)
for r, (nm, lab) in enumerate(ROWS):
    y = 56 + r * (LH + H1 + G)
    for c, (tag, t) in enumerate((('now', '现状'), ('cand', 'A 正式件'))):
        x = G + c * (W1 + G); d.text((x + 4, y + 4), '%s · %s' % (t, lab), font=F(20), fill=YEL)
        src = Image.open(fr(nm, 'look', tag)).convert('RGB'); assert src.size == (W1, H1); im.paste(src, (x, y + LH))
y = 56 + len(ROWS) * (LH + H1 + G)
for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
im.save(j(OUT, 'SXA_before_after.png')); print('SXA_before_after.png', im.size)
# detail: eye-1 module region, 2x nearest
box = (260, 200, 760, 560); tiles = [Image.open(fr('eye1_whole', 'look', t)).convert('RGB').crop(box) for t in ('now', 'cand')]
tiles = [t.resize((t.width * 2, t.height * 2), Image.NEAREST) for t in tiles]
im = Image.new('RGB', (2 * tiles[0].width + 3 * G, 56 + LH + tiles[0].height + G + 28 * 3), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 采样舱外壳 A 正式件 · 眼点 1 圆舱局部（原帧 x 260–760、y 200–560 裁出，像素放大 2 倍，未插值）', font=F(24), fill=INK)
for c, (t, lab) in enumerate((('now', '现状'), ('cand', 'A 正式件'))):
    x = G + c * (tiles[0].width + G); d.text((x + 4, 60), lab, font=F(20), fill=YEL); im.paste(tiles[c], (x, 56 + LH))
y = 56 + LH + tiles[0].height + G
for i, t in enumerate(['石墨色的承托脊沿圆舱顶部内侧跑过弓环和弓顶，落到接收口外框；箍环色的压条贴在脊下两侧', SRC]): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
im.save(j(OUT, 'SXA_eye1_detail.png')); print('SXA_eye1_detail.png', im.size)
# frame comparison: formal grey vs study grey A
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
CMP = {}
for nm in ('eye1_whole', 'eye2_platform'):
    a = np.asarray(Image.open(j(STUDY, 'views', 'raw', 'M1_%s_grey_A.png' % nm)).convert('RGB')).astype(int); b = np.asarray(Image.open(fr(nm + 'G', 'grey', 'cand')).convert('RGB')).astype(int)
    dd = np.abs(a - b)
    CMP[nm] = {'study': 'preview-sample-exterior/views/raw/M1_%s_grey_A.png' % nm, 'formal': 'views/raw/M1_%sG_grey_cand.png' % nm, 'maxDiffPerChannel': dd.reshape(-1, 3).max(0).tolist(),
               'pixelsOver8Percent': round(float((dd.max(2) > 8).mean() * 100), 4), 'meanAbsDiff': round(float(dd.mean()), 4), 'md5Study': md5(j(STUDY, 'views', 'raw', 'M1_%s_grey_A.png' % nm)), 'md5Formal': md5(fr(nm + 'G', 'grey', 'cand'))}
json.dump({'note': 'formal grey frames against the chosen study frames, same cameras, lights and samples; the formal is re-sampled (fewer triangles, crown at full height through the folds), so a few edge pixels differ; Cycles noise differs with the triangulation',
           'frames': CMP}, open(j(W, 'data', 'frame-compare.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print(json.dumps(CMP))
