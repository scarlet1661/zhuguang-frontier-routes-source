# ART-NEED-06 (Claude): the one recognition board - A the existing atlas cells (GP-002, reused as delivered), B the two CPU stills at
# Codex's F12 camera (whole frame + the port-aft bay at screen pixels, 1080 and 720), C the atlas viewing-distance simulation tiles,
# D the per-good verdict. Review board for Codex, not a player image.
# Usage: python n06_board.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
F = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB, OK, BAD = (14, 18, 22), (232, 238, 236), (176, 190, 190), (112, 128, 132), (94, 211, 197), (255, 181, 71), (126, 200, 120), (236, 110, 100)
GP = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-GP-002-cargo-labels', 'staging')
S = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); V = json.load(open(os.path.join(W, 'data', 'verdict.json'), encoding='utf-8'))
VIS = json.load(open(os.path.join(W, 'data', 'stills-visible.json'), encoding='utf-8'))['labels']
U = json.load(open(os.path.join(GP, 'data', 'uv-table.json'), encoding='utf-8'))
GOODS = ['water', 'food', 'medicine', 'ore', 'parts', 'neutral']; CN = dict(zip(GOODS, ['净水', '食品', '药品', '矿料', '配件', '中性']))
BW = 2480; im = Image.new('RGB', (BW, 3200), BG); d = ImageDraw.Draw(im)
def T(xy, s, w='Regular', px=18, col=INK, **k): d.text(xy, s, font=F(w, px), fill=col, **k)
T((40, 26), 'ART-NEED-06 货签识别对照 · 现有 GP-002 图集（CPU 候选，非 Unreal 实机）', 'Medium', 30)
T((40, 72), '水平视角 76°（CrewCamera）· 站姿眼高 162 cm · 挂点按 CargoLabels163 rev 1 · 货签未安装进游戏，没有实拍可复用；运行时名称 / 件数不在图中。', 'Regular', 18, SUB)
y = 120
# ---- A: atlas cells as delivered ----
T((40, y), 'A  现有图集单元（T_CargoLabel_Atlas_BC，原样缩小 40%）：P3 端面 30×20 cm，P2 通道面 26×9 cm', 'Medium', 20); y += 36
atl = Image.open(os.path.join(GP, 'textures', 'T_CargoLabel_Atlas_BC.png')).convert('RGB'); x = 40
for g in GOODS:
    r = U['cells']['P3.%s' % g]['rect_px']; c = atl.crop(tuple(r)).resize((240, 160), Image.LANCZOS); im.paste(c, (x, y))
    r2 = U['cells']['P2.%s' % g]['rect_px']; c2 = atl.crop(tuple(r2)).resize((208, 72), Image.LANCZOS); im.paste(c2, (x, y + 170))
    T((x, y + 250), '%s  %s' % (CN[g], g), 'Regular', 16, SUB); x += 262
T((x + 10, y + 10), '形状承担辨认，色条只作辅助；', 'Regular', 16, DIM); T((x + 10, y + 34), '中性 = 未知 / 混装，图标格留空。', 'Regular', 16, DIM)
y += 296
# ---- B: CPU stills ----
T((40, y), 'B  CPU 静帧（本次补 2 张）· Codex F12 机位 UE (−200, 30, 166)，朝后；左舷后铺位为对照排布（同一箱体，只换货签）', 'Medium', 20); y += 36
s1080 = Image.open(os.path.join(W, 'stills', 'N06_hold_F12_1080.png')).convert('RGB'); s720 = Image.open(os.path.join(W, 'stills', 'N06_hold_F12_720.png')).convert('RGB')
im.paste(s1080.resize((700, 394), Image.LANCZOS), (40, y)); T((40, y + 400), '1920 × 1080 整帧（缩小显示）', 'Regular', 15, DIM)
def bay_box(res):
    P = [v['screenCentre'] for v in VIS if v['res'] == res]; xs = [p[0] for p in P]; ys = [p[1] for p in P]
    return [min(xs) - 40 * res // 1080, min(ys) - 45 * res // 1080, max(xs) + 40 * res // 1080, max(ys) + 45 * res // 1080]
xx = 764; zh = 0
for res, s, k in ((1080, s1080, 2), (720, s720, 2)):
    b = bay_box(res); crop = s.crop(tuple(b)); z = crop.resize((crop.size[0] * k, crop.size[1] * k), Image.NEAREST); im.paste(z, (xx, y)); dz = ImageDraw.Draw(im)
    for v in VIS:
        if v['res'] != res: continue
        px, py = (v['screenCentre'][0] - b[0]) * k + xx, (v['screenCentre'][1] - b[1]) * k + y
        T((px - 14, py + v['labelPx'][1] * k / 2 + 2), CN[v['good']], 'Medium', 14, AMB)
    T((xx, y + z.size[1] + 6), '%dp 左舷后铺位，屏幕像素 ×%d（最近邻放大）' % (res, k), 'Regular', 15, DIM); xx += z.size[0] + 24; zh = max(zh, z.size[1])
y += max(zh, 400) + 40
# ---- C: simulation tiles ----
T((40, y), 'C  图集视距模拟（按货签几何的局部屏幕投影做面积采样，8 个亚像素相位 + 0.5 px 柔化；最近邻放大，倍数见每格；从左到右：净水 食品 药品 矿料 配件 中性）', 'Medium', 20); y += 36
REPS = [('hold_near', 'P2', '货舱近 · 通道面'), ('hold_F12', 'P2', 'F12 机位 · 通道面斜看'), ('hold_F12', 'P3', 'F12 机位 · 端面'),
        ('port_near', 'P2', '矿港步行线 · 通道面斜看'), ('port_far', 'P2', '矿港服务台 · 通道面')]
TL = {t['name']: t for t in S['tiles']}
for cam, kind, cap in REPS:
    xx = 40; rh = 0
    for res in ('1080', '720'):
        t = TL['%s-%s-%s' % (cam, kind, res)]; tim = Image.open(os.path.join(W, 'sim', t['name'] + '.png')).convert('RGB')
        k = 3 if tim.size[0] * 3 <= 1160 else 2; z = tim.resize((tim.size[0] * k, tim.size[1] * k), Image.NEAREST)
        if z.size[0] > 1160: z = z.resize((1160, int(z.size[1] * 1160 / z.size[0])), Image.NEAREST)
        im.paste(z, (xx, y + 26)); w0 = min(t['sep'].items(), key=lambda kv: kv[1]); rh = max(rh, z.size[1])
        T((xx, y), '%s · %sp · %.1f m · %.0f° · 图标 %.0f×%.0f px · 色条 %.1f px · ×%d · 最近一对 %s / %s %.2f' % (cap, res, t['distance_m'], t['angle_deg'], t['iconPx'][0], t['iconPx'][1], t['bandPx'], k,
          CN[w0[0].split('|')[0]], CN[w0[0].split('|')[1]], w0[1]), 'Regular', 15, SUB)
        xx += 1200
    y += 26 + rh + 16
y += 8
# ---- D: verdict table ----
T((40, y), 'D  按货类：① CPU 模拟可分性（未经玩家标定，不等于可辨）② 静帧人工观察（F12 机位，CPU 重建场景，非实拍）③ 归类；原生实拍一律待 Codex', 'Medium', 20); y += 30
T((40, y), '正常视距：货舱 1.3–4.6 m 与矿港步行线 4 m。① 每格 1080p · 720p：高 = sep ≥ 1.5，风险 = 低分辨率风险 1.0–1.5，高风险 < 1.0；括号内为最近的一类。', 'Regular', 16, DIM); y += 34
COLS = [('货类', 150), ('① 端面 P3', 230), ('① 通道面正看 < 45°', 230), ('① 通道面斜看 ≥ 45°', 330), ('② 静帧人工观察', 940), ('③ 归类', 420)]
xx = 40
for h, wdt in COLS: T((xx, y), h, 'Medium', 17, ACC); xx += wdt
y += 32; col = {'高': OK, '低分辨率风险': AMB, '高风险': BAD}; SH = {'高': '高', '低分辨率风险': '风险', '高风险': '高风险'}
for g in GOODS:
    n = V['cpu']['normal'][g]; xx = 40; T((xx, y), '%s %s' % (CN[g], g), 'Regular', 17); xx += COLS[0][1]
    for gr, wdt in (('P3', COLS[1][1]), ('P2-square', COLS[2][1]), ('P2-oblique', COLS[3][1])):
        a, b = n[gr]['1080'], n[gr]['720']
        T((xx, y), SH[a['separability']], 'Regular', 17, col[a['separability']]); T((xx + 60, y), '·', 'Regular', 17, DIM); T((xx + 76, y), SH[b['separability']], 'Regular', 17, col[b['separability']])
        if b['separability'] != '高': T((xx + 136, y + 2), '（%s）' % CN[b['closest']], 'Regular', 14, DIM)
        xx += wdt
    o = V['observations'][g]; T((xx, y), o['seen'], 'Regular', 15, SUB); xx += COLS[4][1]
    c = V['classification'][g]; T((xx, y), c['class'], 'Medium', 16, BAD if c['class'].startswith('可观察') else AMB)
    y += 34
y += 10
T((40, y), '视距限制（不算货签缺陷）：', 'Medium', 17, INK); y += 30
for s in V['limits']: T((60, y), '· ' + s, 'Regular', 16, SUB); y += 28
y += 12
B = S['band']
OB = [c for c in S['conditions'] if c['camera'] in V['normalCameras'] and c['kind'] == 'P2' and 45 <= c['angle_deg'] < 80]
F12 = [c for c in OB if c['camera'] == 'hold_F12' and c['res'] == '1080']
NOTES = ['· 旧提案的「图标像素」取投影外框，斜看通道面时把透视倾斜也算进去，最多偏大 %.1f 倍。本次按货签几何重算局部像素：F12 机位通道面图标约 %.0f–%.0f × %.0f–%.0f px，不是 31–47 px。'
         % (max(c['bboxIconPx'] / c['iconPx'][1] for c in OB), min(c['iconPx'][0] for c in F12), max(c['iconPx'][0] for c in F12), min(c['iconPx'][1] for c in F12), max(c['iconPx'][1] for c in F12)),
         '· 唯一能在静帧里看出的问题：矿料与配件在斜看通道面、720p 原尺寸时难分（两者都缩成带内纹的小圆形）；端面 1080p / 720p 都清楚。',
         '· 色条只作辅助：斜看通道面时只有 %.1f–%.1f px（1080p）；矿料色条与箱体固定带 ΔE %.1f、琥珀牌 %.1f（OKLab×100）；药品与矿料色条常人 %.1f、绿色弱 %.1f。'
         % (min(c['bandPx'] for c in OB if c['res'] == '1080'), max(c['bandPx'] for c in OB if c['res'] == '1080'),
            B['normal']['toCrate']['ore']['strap'], B['normal']['toCrate']['ore']['amberTag'], B['normal']['pairs']['medicine|ore'], B['deutan']['pairs']['medicine|ore']),
         '· 局限：CPU 理想采样不等于 Unreal 的抗锯齿 / mip / 真实光照；可见性沿用旧提案的中心射线；静帧是旧场景重建，不是当前游戏实拍。',
         '· 结论：未证实货签缺陷，本轮不改图。矿料 / 配件斜看通道面（尤其 720p）待 Codex 安装后在 GPU 实机同一 F12 机位确认；确有问题时只调这两枚图标的轮廓。']
for s in NOTES: T((40, y), s, 'Regular', 17, SUB); y += 30
im = im.crop((0, 0, BW, y + 30)); im.save(os.path.join(W, 'n06-01-货签识别对照.png')); print('N06_BOARD_OK', im.size)
