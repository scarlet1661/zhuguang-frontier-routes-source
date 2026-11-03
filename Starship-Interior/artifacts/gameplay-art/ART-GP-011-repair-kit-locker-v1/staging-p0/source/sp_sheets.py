# ART-GP-011 (Claude): review boards from work/data/kit.json and work/renders - engineering boards, so labels are allowed; the renders
# themselves (renders/) carry no marks.
#   sp-01-领用前后.png   one standing camera: 2/2 after the port purchase -> taking -> 1/2 after the in-flight use -> 0/2; the slot close-up row
#   sp-02-分件.png       the two meshes, their parts, sizes, materials and triangle counts, with product views
#   sp-03-摆放与净空.png  slot origins, pick path and clearance drawn over the side and standing views, a plan beside the bench, the numbers
# Usage: python sp_sheets.py <游戏 root> <work dir>
import sys, os, json, math
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]; D = json.load(open(os.path.join(W, 'data', 'kit.json'), encoding='utf-8'))
CP = json.load(open(os.path.join(W, 'data', 'coplanar-raw.json'), encoding='utf-8'))
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
F = lambda px, w='Regular': ImageFont.truetype(os.path.join(FONTS, 'HarmonyOS_Sans_SC_%s.ttf' % w), px)
BG, INK, MUTED, LINE = (26, 26, 25), (240, 239, 236), (140, 139, 132), (56, 56, 53)
TEAL, ORANGE, BLUE = (94, 211, 197), (217, 89, 38), (57, 135, 229)
R = {(r['view'], r['state']): r for r in D['renders']}
img = lambda r, w, h: Image.open(os.path.join(W, 'renders', r['file'])).convert('RGB').resize((w, h), Image.LANCZOS)
f1 = lambda v: ('%.1f' % v).replace('-', '−')
f2 = lambda v: ('%.2f' % v).replace('-', '−')
vec = lambda p, f=f1: '(' + ', '.join(f(x) for x in p) + ')'
P, S, K, L = D['placement'], D['locker']['slots'], D['kit'], D['locker']
# ---------------------------------------------------------------- 1. before / after, one camera
tw, th, pad, cap = 640, 360, 16, 64
STAND = [('2of2', '2 / 2 · 港口买入一件后（领用前）'), ('taking', '领用中 · 上格抬 1 cm、外拉 30 cm'), ('1of2', '1 / 2 · 船上用掉一件后'), ('0of2', '0 / 2 · 两件都用掉（或 B 档没带件）')]
SLOT = [('2of2', '两格都满'), ('1of2', '上格空：浅色地垫露出'), ('0of2', '两格都空')]
im = Image.new('RGB', (pad + 4 * (tw + pad), 108 + 2 * (th + cap) + 14), BG); dr = ImageDraw.Draw(im)
dr.text((pad, 14), '抢修包实物 · 双格备件柜 · 同一机位的领用前后（舰长站位，眼高 165 cm；左侧白色为工程检修台参照）', fill=INK, font=F(28, 'Medium'))
dr.text((pad, 56), '沿用 ART-UI-10：港口买一件（柜内 +1）、船上用一件（柜内 −1）。先取上格；箱体青色标识对应工作台「在柜」格，空格露出浅色地垫和深色背板。两行各自机位固定，只改箱子。',
        fill=MUTED, font=F(19))
for j, (st, lab) in enumerate(STAND):
    x0, y0 = pad + j * (tw + pad), 100; im.paste(img(R[('stand', st)], tw, th), (x0, y0))
    dr.text((x0, y0 + th + 8), lab, fill=INK, font=F(20, 'Medium')); dr.text((x0, y0 + th + 36), 'renders/' + R[('stand', st)]['file'], fill=MUTED, font=F(16))
for j, (st, lab) in enumerate(SLOT):
    x0, y0 = pad + j * (tw + pad), 100 + th + cap; im.paste(img(R[('slots', st)], tw, th), (x0, y0))
    dr.text((x0, y0 + th + 8), '柜格近景 · ' + lab, fill=INK, font=F(20, 'Medium')); dr.text((x0, y0 + th + 36), 'renders/' + R[('slots', st)]['file'], fill=MUTED, font=F(16))
x0, y0 = pad + 3 * (tw + pad), 100 + th + cap
for i, t in enumerate(['看库存的三处实物变化', '· 满格：灰色硬箱 + 青色标识带 + 金属提手', '· 空格：深色背板 + 浅色地垫（42 × 13 cm）', '· 领用中：箱体越过 1.5 cm 前挡边外拉',
                       '', '价格与工时留给工程，模型上不写字。']):
    dr.text((x0, y0 + 10 + i * 34), t, fill=INK if i == 0 else MUTED, font=F(20, 'Medium') if i == 0 else F(19))
im.save(os.path.join(W, 'sp-01-领用前后.png'))
# ---------------------------------------------------------------- 2. parts
CN = {'tray': '箱底', 'lid': '箱盖', 'seam core': '合缝芯', 'front ID band': '前标识带', 'lid ID band': '盖标识带', 'handle post L': '提手立柱 ×2', 'handle grip': '提手握杆',
      'latch L': '侧扣 ×2', 'bumper': '护角 ×8', 'base': '底柜', 'base front panel': '底柜面板', 'wall L': '侧板 ×2', 'back panel': '背板', 'top cap': '顶盖',
      'floor': '格底板', 'rail L': '导轨 ×2', 'back stop': '后挡', 'front lip': '前挡边', 'empty pad': '空格地垫'}
PAIR = {'handle post R': 'handle post L', 'latch R': 'latch L', 'wall R': 'wall L', 'rail R': 'rail L'}
def rows(parts):                                                             # one row per part kind; mirrored pairs, the eight bumpers and slot 1 fold in
    out, seen = [], set()
    for p in parts:
        n = p['name']
        if n.startswith('slot1'): continue
        per_slot = n.startswith('slot0'); key = 'bumper' if n.startswith('bumper') else (n.split(' ', 1)[1] if per_slot else n); key = PAIR.get(key, key)
        if key in seen: continue
        seen.add(key); b = p['boxCm']
        out.append((CN[key] + ('（每格）' if per_slot else ''), '%s × %s × %s' % (f1(b[1] - b[0]), f1(b[3] - b[2]), f1(b[5] - b[4])), p['material']))
    return out
Wd = 1960; im = Image.new('RGB', (Wd, 1150), BG); dr = ImageDraw.Draw(im)
dr.text((pad, 14), '分件 · 两个网格：可领用的 SM_RepairKit 与固定的 SM_KitLocker2（UE 厘米；长 × 宽 × 高 = 局部 X × Y × Z）', fill=INK, font=F(28, 'Medium'))
pw, ph = 620, 349
for j, (key, lab) in enumerate([(('kit', 'product'), 'SM_RepairKit · 提手端 / 正面'), (('kit-back', 'product'), 'SM_RepairKit · 背面'), (('locker', '1of2'), 'SM_KitLocker2 · 上格空、下格有件')]):
    x0 = pad + j * (pw + pad); im.paste(img(R[key], pw, ph), (x0, 64)); dr.text((x0, 64 + ph + 8), lab, fill=INK, font=F(19, 'Medium'))
def table(x0, y0, title, sub, rs):
    dr.text((x0, y0), title, fill=INK, font=F(22, 'Medium')); dr.text((x0, y0 + 32), sub, fill=MUTED, font=F(17)); y = y0 + 66
    for a, b, c in [('部件', '尺寸 cm', '材质槽')] + rs:
        hd = a == '部件'; fc = MUTED if hd else INK
        dr.text((x0, y), a, fill=fc, font=F(18)); dr.text((x0 + 230, y), b, fill=fc, font=F(18)); dr.text((x0 + 450, y), c, fill=fc, font=F(18)); y += 30
        if hd: dr.line([(x0, y - 3), (x0 + 900, y - 3)], fill=LINE, width=1)
    return y
pk, pl = D['pieces']['SM_RepairKit'], D['pieces']['SM_KitLocker2']
y1 = table(pad, 460, 'SM_RepairKit · %d 三角形 · %d 材质槽' % (pk['triangles'], len(pk['materials'])),
           '外形 %s × %s × %s cm（含提手、侧扣、护角）；原点 = 箱底中心（护角底面在 z −0.3），+X = 提手端' % tuple(f1(v) for v in K['overallCm']), rows(K['parts']))
y2 = table(pad + 980, 460, 'SM_KitLocker2 · %d 三角形 · %d 材质槽' % (pl['triangles'], len(pl['materials'])),
           '外形 %s × %s × %s cm；原点 = 柜底地面中心，+X = 开口 / 取件方向；两格净高 19.9 cm' % tuple(f1(v) for v in L['sizeCm']), rows(L['parts']))
y = max(y1, y2) + 16
for t in ['· 两件分开导出（FBX，1 单位 = 1 cm，−Y 前 / Z 上，与 P1 机器人一致）：箱子是可拿走的道具，柜体是固定件；柜体自带两个空格地垫，被箱子盖住时看不见。',
          '· 材质为纯色 PBR 候选（无贴图）：M_Kit_Shell / M_Kit_Bumper / M_Bare_Metal / M_ID_Teal；M_Locker_Coated / M_Locker_Dark / M_Slot_Pad。青色取自 ART-UI-10「在柜」格 #5ED3C5；琥珀色留给界面的「买入」，模型上不用。',
          '· 面与面：同一网格内各盒体的任意朝向面都不共面（解析检查 0 处）；原始 FBX 水平三角形共面 > 1 mm²：单件 %d 处、入柜组合 %d 处。箱子在柜内与导轨留 0.1 cm，不接触。' % (
              CP['sets']['pieces']['positiveAreaPairs'], CP['sets']['stored']['positiveAreaPairs'])]:
    dr.text((pad, y), t, fill=MUTED, font=F(18)); y += 32
im = im.crop((0, 0, Wd, y + 12)); im.save(os.path.join(W, 'sp-02-分件.png'))
# ---------------------------------------------------------------- 3. placement and clearance
EDGES = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]
def overlay(r, w, h, slots=(1,)):
    tile = img(r, w, h); d = ImageDraw.Draw(tile); sx, sy = w / 1280.0, h / 720.0; q = lambda p: (p[0] * sx, p[1] * sy)
    for s in r['overlay']['slots']:
        if s['index'] not in slots: continue
        for a, b in EDGES: d.line([q(s['zone'][a]), q(s['zone'][b])], fill=ORANGE, width=2)
        o, e, lf = q(s['origin']), q(s['pullEnd']), q(s['lifted'])
        d.line([o, lf, e], fill=TEAL, width=3); d.ellipse([o[0] - 6, o[1] - 6, o[0] + 6, o[1] + 6], fill=TEAL)
        ang = math.atan2(e[1] - lf[1], e[0] - lf[0]); hd = [(e[0] - 18 * math.cos(ang - 0.4), e[1] - 18 * math.sin(ang - 0.4)), e, (e[0] - 18 * math.cos(ang + 0.4), e[1] - 18 * math.sin(ang + 0.4))]
        d.line(hd, fill=TEAL, width=3)
    lo = q(r['overlay']['lockerOrigin']); d.line([(lo[0] - 9, lo[1]), (lo[0] + 9, lo[1])], fill=BLUE, width=3); d.line([(lo[0], lo[1] - 9), (lo[0], lo[1] + 9)], fill=BLUE, width=3)
    return tile
Wd, Ht = 1960, 1500; im = Image.new('RGB', (Wd, Ht), BG); dr = ImageDraw.Draw(im)
dr.text((pad, 14), '摆放、柜格原点、取件方向与净空（检修台右端，柜背对齐台后板外包框前 0.3 cm，离最近实面 %s cm；正面朝机器人一侧）' % f1(D['checks']['lockerMinDistCm'][0]),
        fill=INK, font=F(28, 'Medium'))
dr.text((pad, 56), '青点 = 柜格原点（箱底中心）；青线 = 取件路径（先抬 1 cm，再沿柜体 +X 外拉 48 cm）；橙框 = 上格取件净空；蓝十字 = 柜体原点（地面中心）。', fill=MUTED, font=F(19))
tw, th = 760, 428
im.paste(overlay(R[('side', 'pulled')], tw, th, (0, 1)), (pad, 96)); dr.text((pad, 96 + th + 8), '侧面 · 上格拉出到位（下格仍在柜内）', fill=INK, font=F(19, 'Medium'))
im.paste(overlay(R[('stand', '2of2')], tw, th), (pad, 96 + th + 48)); dr.text((pad, 96 + 2 * th + 56), '舰长站位 · 领用前', fill=INK, font=F(19, 'Medium'))
# plan (author frame): screen right = author −Y (right), screen up = author +X (towards the bench)
px0, py0, sc = pad + tw + 40, 96, 4.0; XMIN, XMAX, YMIN, YMAX = -90.0, 100.0, -165.0, 45.0
pw_, ph_ = (YMAX - YMIN) * sc, (XMAX - XMIN) * sc
M_ = lambda x, y: (px0 + (YMAX - y) * sc, py0 + (XMAX - x) * sc)
dr.rectangle([px0, py0, px0 + pw_, py0 + ph_], outline=LINE, width=1)
for b in D['benchFootprints']:
    lo, hi = b['min'], b['max']
    if hi[0] < XMIN or lo[0] > XMAX or hi[1] < YMIN or lo[1] > YMAX or hi[2] < 5: continue
    a, c = M_(min(hi[0], XMAX), min(hi[1], YMAX)), M_(max(lo[0], XMIN), max(lo[1], YMIN)); dr.rectangle([a, c], outline=(120, 120, 114), width=1)
for z in D['checks']['pickZones']:
    lo, hi = z['authorMin'], z['authorMax']; dr.rectangle([M_(hi[0], hi[1]), M_(lo[0], lo[1])], outline=ORANGE, width=2)
o = P['origin']; lw, ld = L['sizeCm'][1] / 2, L['sizeCm'][0] / 2
dr.rectangle([M_(o[0] + ld, o[1] + lw), M_(o[0] - ld, o[1] - lw)], fill=(60, 72, 80), outline=INK, width=2)
for s in P['slotsAuthor']:
    c = M_(s[0], s[1]); dr.ellipse([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], fill=TEAL)
c = M_(0, 0); r_ = D['robot']['capsuleRadiusCm'] * sc; dr.ellipse([c[0] - r_, c[1] - r_, c[0] + r_, c[1] + r_], outline=BLUE, width=2)
wv = D['robot']['wait']; dr.line([M_(wv[0], wv[1]), M_(0, 0)], fill=BLUE, width=2); dr.text(M_(0, 0), 'RobotRoot_work', fill=BLUE, font=F(16), anchor='mm')
dr.text((M_(wv[0], wv[1])[0] + 6, M_(wv[0], wv[1])[1]), '等候点', fill=BLUE, font=F(16), anchor='lm')
dr.text((px0 + 8, py0 + 6), '俯视（作者系，cm）：上 = +X 朝检修台，右 = 机器人右侧；灰框 = 检修台部件', fill=MUTED, font=F(16))
oe = M_(o[0] - ld - 34, o[1]); dr.line([M_(o[0] - ld, o[1]), oe], fill=TEAL, width=3); dr.text((oe[0], oe[1] + 14), '取件方向', fill=TEAL, font=F(16), anchor='mt')
dr.line([(oe[0] - 9, oe[1] - 14), oe, (oe[0] + 9, oe[1] - 14)], fill=TEAL, width=3)
ue = lambda p: vec(p)
C = D['checks']; s0, s1 = S
lines = [('柜体原点（地面中心）', '作者系 %s cm，偏航 180°；UE 船体系 %s cm，偏航 %s°' % (vec(P['origin'], f2), ue(P['ueOrigin']), f1(P['ueYawDeg']))),
         ('上格原点（箱底中心）', '柜体局部 %s；作者系 %s；UE %s' % (vec(s1['kitOriginLocal']), vec(P['slotsAuthor'][1], f2), ue(P['slotsUe'][1]))),
         ('下格原点（箱底中心）', '柜体局部 %s；作者系 %s；UE %s' % (vec(s0['kitOriginLocal']), vec(P['slotsAuthor'][0], f2), ue(P['slotsUe'][0]))),
         ('箱子朝向', '箱子 +X（提手端）= 柜体 +X；入柜时不转向'),
         ('取件方向', '柜体局部 +X；作者系 %s；UE %s' % (vec(P['pickDirectionAuthor'], lambda v: '%.3f' % v), vec(P['pickDirectionUe'], lambda v: '%.3f' % v))),
         ('取件动作', '先抬 %s cm（越过 1.5 cm 前挡边，余 %s cm），再外拉 %s cm（拉出后箱尾离柜面 2.8 cm）' % (f1(D['locker']['pick']['liftCm']), f1(s0['restGaps']['overLipAfterLiftCm']), f1(D['locker']['pick']['pullCm']))),
         ('取件净空（每格，柜体局部）', '上格 x %s..%s · y %s..%s · z %s..%s；下格 z %s..%s（UE 八角点见 kit.json）' % (
             f1(s1['clearanceLocal']['min'][0]), f1(s1['clearanceLocal']['max'][0]), f1(s1['clearanceLocal']['min'][1]), f1(s1['clearanceLocal']['max'][1]),
             f1(s1['clearanceLocal']['min'][2]), f1(s1['clearanceLocal']['max'][2]), f1(s0['clearanceLocal']['min'][2]), f1(s0['clearanceLocal']['max'][2]))),
         ('存放间隙', '后挡 %s · 前挡边 %s · 导轨 %s · 侧板 %s · 箱顶到上层 %s / %s cm（下 / 上格）' % (
             f1(s0['restGaps']['toBackStopCm']), f1(s0['restGaps']['toLipCm']), f1(s0['restGaps']['toRailsCm']), f1(s0['restGaps']['toWallCm']), f1(s0['restGaps']['aboveKitCm']), f1(s1['restGaps']['aboveKitCm']))),
         ('与检修台', '柜体、两只箱子与参照件三角形相交 0；柜体最近 %s cm（%s），箱子 %s / %s cm；取件净空内无参照件' % (
             f1(C['lockerMinDistCm'][0]), C['lockerMinDistCm'][1].split('__')[0], f1(C['kitMinDistCm']['P_Kit0'][0]), f1(C['kitMinDistCm']['P_Kit1'][0]))),
         ('与四轮机器人', '工位胶囊（r 32）到柜体 %s cm、到取件净空 %s cm；等候点 → 工位路径到柜体 %s cm、到取件净空 %s cm' % (
             f1(C['robotRootToLockerCm']), f1(C['robotRootToPickZonesCm']), f1(C['robotPathToLockerCm']), f1(C['robotPathToPickZonesCm'])))]
y = 96 + 2 * th + 100
for a, b in lines:
    dr.text((pad, y), a, fill=INK, font=F(18, 'Medium')); dr.text((pad + 270, y), b, fill=MUTED, font=F(18)); y += 31
im = im.crop((0, 0, Wd, y + 14)); im.save(os.path.join(W, 'sp-03-摆放与净空.png'))
print('SP_SHEETS ok')
