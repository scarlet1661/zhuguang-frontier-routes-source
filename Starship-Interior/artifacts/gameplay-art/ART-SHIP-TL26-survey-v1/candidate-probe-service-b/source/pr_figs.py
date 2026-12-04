# TL26 probe service position study (Claude): selection figures from the Blender CPU renders (views/raw/M1_<shot>_<kind>_<tag>.png, 1280 x 720).
#   PR_reach.png    B2_01_service_reach (standing on the platform), now / A / B stacked at native 1280 x 720, no scaling
#   PR_oblique.png  oblique grey from the wrist side: top row A | B taken apart (straps open, cartridge drawn out, capsule at the standing point); bottom row A | B clamped
# Usage: python -B pr_figs.py <work>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']; V = CK['versions']
fr = lambda name, kind, tag: j(RW, 'M1_%s_%s_%s.png' % (name, kind, tag))
SRC = '图像来源：Blender Cycles CPU 渲染（Claude），64 采样，P0 预览灯组，曝光 0；同机位、同灯光、同焦距；不是客户端实拍'
FLAGS = 'installed / unrealVerified / gpuVerified = false：未装船、未进 Unreal、未做 GPU 验证；选稿件，无正式网格'
TAGS = (('now', '现状：探头收回后只靠腕部悬在平台角上，没有承托'), ('A', 'A 承托座与固定侧：座上承托鞍、前挡块定位、后挡块靠住载板，铰链在鞍底朝船首一侧'), ('B', 'B 操作者侧：前臂落在立座胶垫上，两只黄色扳手在绑带销上朝玩家'))
W1, H1, G, LH = 1280, 720, 12, 40
def rest_line(tag):
    v = V[tag]; sp = v['probeSweep']['stowedPose']; return '收回位接点 %.1f cm（%s ↔ %s）；探臂全程离固定件 ≥ %.2f cm；站位胶囊离固定新件 %.1f cm、离收回总成 %.1f cm；R4 路线余量 %.1f cm' % (
        sp['distanceCm'], sp['fixed'].split('/')[-1], sp['moving'].split('/')[-1], v['probeSweep']['worstMovingCm'], v['standingCapsule']['fixedNewMarginCm'], v['standingCapsule']['clampedAssemblyMarginCm'], v['routes']['R4_probe_service']['marginToCapsuleCm'])
def reach_line(tag):
    r = V[tag]['reach']['targetsCm']; return '肩点 (838, 224, 134) 到各把手：' + '、'.join('%s %.0f' % (k, d) for k, d in r.items()) + '（上限 %.0f）' % V[tag]['reach']['limitCm']
foot = ['现状：没有任何件承托收回的探头，原机位答不了"靠在哪里"。A / B 都从这一机位看：绑带、销和黄把手都在玩家这一侧。',
        'A · ' + rest_line('A'), 'B · ' + rest_line('B'), '取件：取样筒（连内里托芯）沿 −X 从半圆鞍里朝玩家抽出再提起；路径离固定件最近 %.2f cm（过铰链耳），无交叉。' % V['A']['takeOffPath']['minAlongPathCm'],
        '驾驶员采样区 %d/%d，A、B 与现状同一批点，新增遮挡 0；共面重叠 0。' % (CK['sightNow']['visible'], CK['sightNow']['of']), SRC, FLAGS]
im = Image.new('RGB', (W1 + 2 * G, 56 + 3 * (LH + H1 + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 探头检修位 · 平台站位原机位 B2_01_service_reach (838, 224, 156) → (884, 249, 134)，hfov 62，检修门开', font=F(24), fill=INK)
for r, (tag, lab) in enumerate(TAGS):
    y = 56 + r * (LH + H1 + G); d.text((G + 4, y + 6), '%s · 1280 × 720 原大' % lab, font=F(20), fill=YEL)
    src = Image.open(fr('reach', 'look', tag)).convert('RGB'); assert src.size == (W1, H1); im.paste(src, (G, y + LH))
y = 56 + 3 * (LH + H1 + G)
for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
im.save(j(OUT, 'PR_reach.png')); print('PR_reach.png', im.size)
# oblique grey: rows taken apart / clamped, columns A | B
ROWS = (('obl', '拆开：绑带翻开 90°、取样筒抽出 16 并提起 10' + '；橙色胶囊 = 玩家站位 (838, 224)，r 32、高 178'), ('oblC', '收回夹紧（如现状姿态）'))
foot = ['斜侧机位 (828, 316, 194) → (884, 252, 131)，hfov 54，从腕部一侧看过去，玩家在左。A、B 同尺度。', 'A · 铰链耳 + 销帽在鞍底朝船首侧（固定侧），绑带从玩家侧翻下；B · 扳手先朝 +Y 放倒再随绑带翻下；' +
        '绑带翻开 0 → −90°：与鞍块 0 交叉、与筒从 −4° 起 0 交叉，开到底离筒 %.2f cm。' % V['A']['strapSweep']['openCm']['cartridge'], SRC, FLAGS]
im = Image.new('RGB', (2 * W1 + 3 * G, 56 + 2 * (LH + H1 + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 探头检修位 · 斜侧灰模：手够到的位置、接点和取件方向', font=F(26), fill=INK)
for r, (nm, rl) in enumerate(ROWS):
    y = 56 + r * (LH + H1 + G)
    for c, tag in enumerate(('A', 'B')):
        x = G + c * (W1 + G); d.text((x + 4, y + 6), '%s · %s' % (tag, rl), font=F(20), fill=YEL)
        src = Image.open(fr(nm, 'grey', tag)).convert('RGB'); assert src.size == (W1, H1); im.paste(src, (x, y + LH))
y = 56 + 2 * (LH + H1 + G)
for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
im.save(j(OUT, 'PR_oblique.png')); print('PR_oblique.png', im.size)
