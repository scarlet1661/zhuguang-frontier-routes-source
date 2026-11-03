# ART-COMBAT-07 (Claude): review boards from work/data/damage.json, work/data/probe.json and work/renders - engineering boards with labels;
# the renders themselves carry no marks.
#   dd-01-追尾.png / dd-02-侧后.png   four states at 1080p, one camera each, plus the port nozzle enlarged 3x from the same frames
#   dd-03-贴花与净距.png              the decal texture set, a section through the port nozzle (fan, hub, bell, exit, hit, normal, decal box,
#                                     plume root) and the numbers engineering needs
# Usage: python dd_sheets.py <游戏 root> <work dir>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]; D = json.load(open(os.path.join(W, 'data', 'damage.json'), encoding='utf-8')); PR = json.load(open(os.path.join(W, 'data', 'probe.json'), encoding='utf-8'))
TX = json.load(open(os.path.join(W, 'data', 'decal-texture.json'), encoding='utf-8'))
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
F = lambda px, w='Regular': ImageFont.truetype(os.path.join(FONTS, 'HarmonyOS_Sans_SC_%s.ttf' % w), px)
BG, INK, MUTED, LINE = (26, 26, 25), (240, 239, 236), (140, 139, 132), (56, 56, 53)
ORANGE, TEAL, BLUE = (217, 89, 38), (94, 211, 197), (57, 135, 229)
f1 = lambda v: ('%.1f' % v).replace('-', '−'); f2 = lambda v: ('%.2f' % v).replace('-', '−'); vec = lambda p, f=f1: '(' + ', '.join(f(x) for x in p) + ')'
NAME = {'intact': '受击前', 'iso': '隔离', 'limited': '旁路限功（临修）', 'repaired': '回港彻修'}
SUB = {'intact': '左 100 % / 右 100 %，外壳完好', 'iso': '左推隔离 0 %（不转）/ 右推配平到 0 %（怠速）；破口在', 'limited': '左 69 % / 右 69 %，推进恢复；破口仍在',
       'repaired': '左 100 % / 右 100 %，外壳复原'}
CAMN = {'chase': '追尾', 'rearside': '侧后'}
pad = 16


def board(cam, out):
    tw, th, z = 640, 360, 3.0; hx, hy = D['screens'][cam]['hit'][0] * 1.5, D['screens'][cam]['hit'][1] * 1.5    # 1080p pixels of the hit
    cw = 640; half = cw / (2 * z); box = (int(hx - half), int(hy - half * 0.7), int(hx + half), int(hy + half * 1.3))
    im = Image.new('RGB', (pad + 4 * (tw + pad), 108 + th + 64 + cw + 70), BG); dr = ImageDraw.Draw(im)
    dr.text((pad, 14), '红隼推进舱外伤 · %s机位（ART-FLIGHT-03 同机位、同曝光、同光照；1080p）' % CAMN[cam], fill=INK, font=F(28, 'Medium'))
    dr.text((pad, 56), '命中点沿用 ART-COMBAT-06 左推真实落点（风扇面上缘）。临修只恢复推进，破口保留；船坞彻修后贴花关闭，外壳复原。720p 受击前 / 回港彻修与 ART-FLIGHT-03 加推原图逐像素相同，引用原图。',
            fill=MUTED, font=F(18))
    for j, st in enumerate(('intact', 'iso', 'limited', 'repaired')):
        r = next(x for x in D['renders'] if x['camera'] == cam and x['state'] == st and x['size'][1] == 1080); src = Image.open(os.path.join(W, 'renders', r['file'])).convert('RGB')
        x0 = pad + j * (tw + pad); im.paste(src.resize((tw, th), Image.LANCZOS), (x0, 100))
        sx = tw / 1920; d2 = ImageDraw.Draw(im); d2.rectangle([x0 + box[0] * sx, 100 + box[1] * sx, x0 + box[2] * sx, 100 + box[3] * sx], outline=ORANGE, width=2)
        dr.text((x0, 100 + th + 8), NAME[st], fill=INK, font=F(21, 'Medium')); dr.text((x0, 100 + th + 38), SUB[st], fill=MUTED, font=F(16))
        im.paste(src.crop(box).resize((cw, cw), Image.LANCZOS), (x0, 100 + th + 64))
        dr.text((x0, 100 + th + 64 + cw + 8), '左喷口放大 3 倍（同一帧）· renders/' + r['file'], fill=MUTED, font=F(16))
    im.save(out)


board('chase', os.path.join(W, 'dd-01-追尾.png')); board('rearside', os.path.join(W, 'dd-02-侧后.png'))
# ---------------------------------------------------------------- 3. decal + section + numbers
Wd = 2000; im = Image.new('RGB', (Wd, 1800), BG); dr = ImageDraw.Draw(im)
dr.text((pad, 14), '破口贴花 · 命中点、表面法线、贴花尺寸与喷口净距（UE 船体系 cm）', fill=INK, font=F(28, 'Medium'))
T = os.path.join(W, 'textures'); bc = Image.open(os.path.join(T, 'T_K01_DriveBreach_BC.png'))
grey = Image.new('RGBA', bc.size, (128, 130, 134, 255)); glow = Image.new('RGBA', bc.size, (228, 238, 250, 255)); s = 300
tiles = [(Image.alpha_composite(grey, bc).convert('RGB'), 'BC 叠在机壳灰上'), (Image.alpha_composite(glow, bc).convert('RGB'), 'BC 叠在风扇发光上'),
         (Image.open(os.path.join(T, 'T_K01_DriveBreach_N.png')).convert('RGB'), 'N（DirectX，G = −Y）'), (Image.open(os.path.join(T, 'T_K01_DriveBreach_ORM.png')).convert('RGB'), 'ORM（AO / 粗糙 / 金属）')]
for j, (t, lab) in enumerate(tiles):
    x0 = pad + j * (s + pad); im.paste(t.resize((s, s), Image.LANCZOS), (x0, 64)); dr.text((x0, 64 + s + 6), lab, fill=MUTED, font=F(16))
dr.text((pad, 64 + s + 32), '1024 × 1024 = 96 × 96 cm（10.7 px/cm）；u = UE +Y（向内侧），v = UE +Z（向上），中心 = 命中点', fill=MUTED, font=F(16))
# section through the port exhaust axis (vertical plane y = -470): x to the left = aft (dx < 0), up = radius above the axis
sx0, sy0, sc = 1680, 470, 3.4                                                 # fan-face / axis point on screen, px per cm
P = lambda dx, r: (sx0 + dx * sc, sy0 - r * sc)
dr.text((1320, 40), '剖面（过左推排气轴的竖直面；左 = 船尾，上 = 轴上方）', fill=MUTED, font=F(16))
ext = D['clearances']['nozzleExitAftOfFanCm']; bell = [(0.0, 54.0)] + [(row['dx'], row['0']) for row in PR['duct'] if row['dx'] <= -25 and row['0'] is not None] + [(-ext, 54.0 + 1.2 * ext)]
for sgn in (1, -1):
    col = (150, 150, 145) if sgn > 0 else (80, 80, 76)
    dr.line([P(dx, sgn * r) for dx, r in bell], fill=col, width=3)
    hub = [(0.0, 22.0)] + [(row['dx'], row['0']) for row in PR['duct'] if -20 <= row['dx'] <= -2 and row['0'] is not None] + [(-D['clearances']['hubTipAftOfFanCm'], 0.0)]
    dr.line([P(dx, sgn * r) for dx, r in hub], fill=col, width=3)
    dr.line([P(0, sgn * 22.0), P(0, sgn * 54.0)], fill=col, width=4)              # fan face
dr.line([P(-ext - 25, 0), P(15, 0)], fill=LINE, width=1); dr.text(P(-ext - 25, -2), '排气轴', fill=MUTED, font=F(15))
dr.line([P(-ext, -120), P(-ext, 125)], fill=LINE, width=1); dr.text(P(-ext - 1, -122), '喷口出口 −%s' % f2(ext), fill=MUTED, font=F(15), anchor='mt')
rh = D['clearances']['hitToExhaustAxisCm']; dec = D['decal']
dr.rectangle([P(-dec['aftCm'], rh + 48), P(dec['intoCm'], rh - 48)], outline=ORANGE, width=2); dr.text(P(-dec['aftCm'], rh + 50), '贴花盒 44 × 96（深 × 高）', fill=ORANGE, font=F(16), anchor='lb')
pl = D['clearances']['plumeRootRadiusCm']; dr.line([P(-1.5, -pl['limited']), P(-1.5, pl['limited'])], fill=BLUE, width=3)
dr.text(P(-3, -pl['limited'] - 2), '尾焰锥根 r %s（限功）/ %s（满推）' % (f1(pl['limited']), f1(pl['full'])), fill=BLUE, font=F(15), anchor='rt')
h = P(0, rh); dr.ellipse([h[0] - 7, h[1] - 7, h[0] + 7, h[1] + 7], fill=TEAL); dr.line([h, P(-22, rh)], fill=TEAL, width=3)
dr.line([P(-22, rh), (P(-22, rh)[0] + 10, P(-22, rh)[1] - 7)], fill=TEAL, width=3); dr.line([P(-22, rh), (P(-22, rh)[0] + 10, P(-22, rh)[1] + 7)], fill=TEAL, width=3)
dr.text((h[0] + 12, h[1] - 10), '命中点 r %s\n法线 (−1, 0, 0)' % f1(rh), fill=TEAL, font=F(16))
for rr, lab in ((rh + TX['holeRadiusCm']['max'], '破口外缘 r %s' % f1(rh + TX['holeRadiusCm']['max'])), (rh - TX['holeRadiusCm']['max'], '破口内缘 r %s' % f1(rh - TX['holeRadiusCm']['max']))):
    dr.line([P(0, rr), P(9, rr)], fill=(200, 60, 60), width=3); dr.text(P(10, rr), lab, fill=(200, 120, 110), font=F(15), anchor='lm')
dr.line([P(0, 54), P(9, 54)], fill=MUTED, width=2); dr.text(P(10, 54), '风扇外缘 r 54', fill=MUTED, font=F(15), anchor='lm')
C, H, Tg = D['clearances'], D['decal'], D['decalTargets']
lines = [('命中点', '%s cm，在左推风扇面上缘（离排气轴 %s cm，正上方偏外 1.8 cm）；ART-COMBAT-06 pod.json 原值' % (vec(H['hitUe'], f2), f1(C['hitToExhaustAxisCm']))),
         ('表面法线 / 来弹', '法线 (−1, 0, 0)，朝船尾；来弹方向 (1.000, −0.002, 0.001)，从正后方射入喷口'),
         ('挂点提案', 'thrust_l_breach = 命中点，贴花沿 UE +X 投射（射入风扇面）；右推对称 thrust_r_breach 仅作镜像备用'),
         ('贴花盒', '96 × 96 cm（Y × Z），深 44 cm：风扇面后 40 cm 到面内 4 cm；UE DecalSize 半尺寸 (22, 48, 48)，盒心 = 命中点 + (−18, 0, 0)'),
         ('贴图', 'BC（RGBA，A = 不透明度）、N、ORM 各 1024²'),
         ('', '破口半径 %s–%s cm（名义 16，同 ART-COMBAT-06），烟熏 %s–%s cm，46 cm 外全透明' % (
             f1(TX['holeRadiusCm']['min']), f1(TX['holeRadiusCm']['max']), f1(TX['sootRadiusCm']['min']), f1(TX['sootRadiusCm']['max']))),
         ('落点', '实船 %d 个三角形：风扇面 %d，喇叭内壁与整流锥斜面 %d（烟熏在喇叭上壁拉长约 1.3 倍）' % (Tg['triangles'], Tg['facingAftTriangles'], Tg['slantedTriangles'])),
         ('与喷口净距', '贴花中心离排气轴 %s；破口内缘离轴 %s；破口外缘超出风扇外缘 %s（落到喇叭壁根部）' % (f1(C['hitToExhaustAxisCm']), f1(C['holeInnerEdgeToAxisCm']), f1(C['holePastFanRimCm']))),
         ('', '尾焰锥根半径 %s（限功）/ %s（满推），贴花中心在锥外 %s / %s，破口靠轴的约 1/3 被尾焰叠亮' % (
             f1(C['plumeRootRadiusCm']['limited']), f1(C['plumeRootRadiusCm']['full']), f1(C['decalCentreOutsidePlumeRootCm']['limited']), f1(C['decalCentreOutsidePlumeRootCm']['full']))),
         ('', '喷口出口在风扇面后 %s，贴花盒后端离出口 %s，不投到外壳外表面；整流锥尖在风扇面后 %s' % (f2(C['nozzleExitAftOfFanCm']), f2(C['decalBoxAftFaceToExitCm']), f1(C['hubTipAftOfFanCm']))),
         ('画面大小', '破口直径：720p 约 %d px，1080p 约 %d px（追尾、侧后相同）' % (round(D['screens']['chase']['holePx']), round(D['screens']['chase']['holePx'] * 1.5)))]
y = 450                                                                      # left column, beside the section
for a, b in lines:
    dr.text((pad, y), a, fill=INK, font=F(18, 'Medium')); dr.text((pad + 150, y), b, fill=MUTED, font=F(18)); y += 33
y = max(y, int(P(0, -112)[1])) + 24; dr.text((pad, y), '字段缺口（工程）', fill=INK, font=F(22, 'Medium')); y += 40
GAPS = ['1. 每侧推进需要一个持久的「破口」状态：受击置位，隔离、旁路限功保持，船坞彻修清除。现有 FTwinDrive 只有 Port / Starboard 出力和 ImpactAge，FFieldPatch 注明是可重置的演练档，不是战役损伤。',
        '2. 破口位置要落在网格上：命中瞬间的网格落点与法线，或固定挂点 thrust_l_breach。FIncoming::ContactLocal 是椭球接触点（约 −1230.0, −471.7, 125.9），在风扇面后 32.8 cm 的空中，不能直接放贴花。',
        '3. 风扇发光材质需要每侧出力（ART-FLIGHT-03 已提）和破口遮罩（中心 y −471.81 / z 125.94，破口半径 16、烟熏 40 cm）；DBuffer 贴花压不暗自发光，旁路限功时黑缺口要靠这个遮罩。',
        '4. 彻修完成事件：关闭贴花与遮罩。价格、修理规则和碰撞仍由工程维护；喷气 / 火花等特效精修排在后面。']
for g in GAPS:
    dr.text((pad, y), g, fill=MUTED, font=F(18)); y += 33
im = im.crop((0, 0, Wd, y + 16)); im.save(os.path.join(W, 'dd-03-贴花与净距.png'))
print('DD_SHEETS ok')
