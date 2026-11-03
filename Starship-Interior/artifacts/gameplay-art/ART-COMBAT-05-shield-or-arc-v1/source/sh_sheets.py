# ART-COMBAT-05 (Claude): review sheets for "tail shield or T2 arc" (never player images).
#   sh-01-对照.png   both branches and both views on one grid (aim / muzzle / result), 1080p frames at 0.3, captions above
#   sh-02-工程页.png  parameters, events, assumptions: the two branches top-down in the K-01 frame with the candidate shield (8 m cap, 40 deg
#                    edge, the 60 deg greybox edge dashed) and the first round's real path; the slip sensitivity (entry angle of a round
#                    aimed at the K-01 centre from dead astern vs the slip, and the first round itself); the timeline; the assumptions
#   sh-03-参照.png   the three locatable references (stern, shield-zone edge, armour hit) marked on the third-person result frames, with
#                    their K-01-frame coordinates; the seat instrument widget enlarged (S3 / T3)
# Series colours = validated dark categorical slots 1 / 2 of the dataviz reference palette on #1a1a19.
# Usage: python sh_sheets.py <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import sh_sim as SS
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); HULL = json.load(open(os.path.join(W, 'data', 'hull.json'), encoding='utf-8'))
CMP = json.load(open(os.path.join(W, 'data', 'compose.json'), encoding='utf-8')); KEYS = SIM['keys']; BR = SIM['branches']
PROBE = json.load(open(os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-COMBAT-03-4b-first-fire-v1', 'staging-p0', 'data', 'probe.json'), encoding='utf-8'))
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
F = lambda px, w='Regular': ImageFont.truetype(os.path.join(FONTS, 'HarmonyOS_Sans_SC_%s.ttf' % w), px)
BG, SURF, T1, T2_, MUTED, GRID = (14, 14, 13), (26, 26, 25), (240, 239, 236), (195, 194, 183), (140, 139, 132), (56, 56, 53)
SER = {'S': (57, 135, 229), 'T': (217, 89, 38)}; CYAN = (107, 219, 255)
NAME = {'S': '守尾盾（不许可自卫）', 'T': '开背炮（许可自卫，侧滑 22°）'}
SH = SIM['proposals']['SH']; E = np.array(SH['emitter']); R = SH['radius']; HALF = SH['halfAngleDeg']; DOC = SH['docHalfAngleDeg']
img = lambda n: Image.open(os.path.join(W, 'player', n)).convert('RGB')
ev = lambda b, k: [e for e in BR[b]['events'] if e['kind'] == k]
# ---------------------------------------------------------------- sh-01
cols = [('对准（共同）', 'K1', 'K1'), ('出膛', 'S2', 'T2'), ('结果', 'S3', 'T3')]
WHAT = {'K1': '追兵已对准；卡片上「自卫」未开', 'S2': '船尾对着追兵；GP007 第 1 发出膛', 'T2': '「自卫」打开，导航侧滑 22°，背炮转向追兵；GP007 第 1 发出膛',
        'S3': '同一发在艉后 8 m 撞上尾盾（盾面六角光）；仪表尾盾弧余量下降', 'T3': '同一发越出 40° 盾区，打在右舷艉部装甲；背炮同时开火；仪表右后标受击'}
tw, th = 576, 324; gx, gy = 18, 64; left = 230; top = 96; rows = [('seat', 'S'), ('seat', 'T'), ('third', 'S'), ('third', 'T')]
S_ = Image.new('RGB', (left + 3 * (tw + gx), top + len(rows) * (th + gy) + 10), BG); dr = ImageDraw.Draw(S_)
dr.text((24, 22), '守尾盾还是开背炮 · 同一满载红隼、同一初局、同一发来弹（GP007 第 1 发）· 驾驶座与第三人称（t 为演练起点后秒数）', fill=T1, font=F(27, 'Medium'))
for r_, (view, b) in enumerate(rows):
    y = top + r_ * (th + gy); dr.rectangle([24, y + 30, 32, y + 30 + th], fill=SER[b])
    dr.multiline_text((44, y + 30 + th / 2 - 40), '%s\n%s' % ('驾驶座' if view == 'seat' else '第三人称', NAME[b].replace('（', '\n（')), fill=T1, font=F(20, 'Medium'), spacing=6)
    for c, (cap, ks, kt) in enumerate(cols):
        k = ks if b == 'S' else kt; x = left + c * (tw + gx); v = CMP['images']['%s-%s-1080.png' % (view, k)]
        S_.paste(img('%s-%s-1080.png' % (view, k)).resize((tw, th), Image.LANCZOS), (x, y + 30))
        dr.text((x, y), '%s · %s · t %.2f s' % (k, cap, v['t']), fill=T1, font=F(19, 'Medium')); dr.text((x, y + 32 + th), WHAT[k], fill=T2_, font=F(16))
S_.save(os.path.join(W, 'sh-01-对照.png'))
# ---------------------------------------------------------------- sh-02
S_ = Image.new('RGB', (1800, 1300), BG); dr = ImageDraw.Draw(S_)
dr.text((24, 18), '参数、事件与假设（尾盾为工程候选；侧滑、背炮火控、追兵规避为 MAIN319 现装）', fill=T1, font=F(27, 'Medium'))
prof = PROBE['profile']


def topview(box, b, title):
    x0, y0, x1, y1 = box; dr.rectangle(box, fill=SURF); dr.text((x0 + 12, y0 + 10), title, fill=T2_, font=F(18, 'Medium'))
    sc = 15.0; cx, cy = (x0 + x1) / 2 + 60, (y0 + y1) / 2 + 20
    tp = lambda x, y: (cx + x * sc, cy + y * sc)                              # K-01 frame, metres: x right = bow, y down = starboard
    out = [tp(p['x'] / 100, -p['halfY'] / 100) for p in prof] + [tp(p['x'] / 100, p['halfY'] / 100) for p in prof[::-1]]
    dr.polygon(out, fill=(70, 72, 70), outline=(110, 112, 108))
    ec = tp(E[0], E[1]); dr.ellipse([ec[0] - R * sc, ec[1] - R * sc, ec[0] + R * sc, ec[1] + R * sc], outline=(60, 90, 100), width=1)
    for half, dash in ((HALF, False), (DOC, True)):
        for sgn in (-1, 1):
            a = math.radians(half); e2 = tp(E[0] - R * math.cos(a), E[1] + sgn * R * math.sin(a))
            if dash:
                for k in range(0, 10, 2): f0, f1 = k / 10, (k + 1) / 10; dr.line([(ec[0] + (e2[0] - ec[0]) * f0, ec[1] + (e2[1] - ec[1]) * f0), (ec[0] + (e2[0] - ec[0]) * f1, ec[1] + (e2[1] - ec[1]) * f1)], fill=MUTED, width=1)
            else: dr.line([ec, e2], fill=CYAN, width=2)
    a0 = 180 - HALF; dr.arc([ec[0] - R * sc, ec[1] - R * sc, ec[0] + R * sc, ec[1] + R * sc], a0, 180 + HALF, fill=CYAN, width=3)
    rd = next(r for r in BR[b]['enemy'] if r['i'] == 0); h = next(x for x in HULL['hits'][b] if x['i'] == 0); pts = []
    for s in BR[b]['samples']:
        q = next((x for x in s['enemy'] if x['i'] == 0), None)
        if q is None: continue
        p = SS.rot(s['yaw']).T @ (np.array(q['p']) - s['hp'])
        if p[0] > -60: pts.append(tp(p[0], p[1]))
        if q['stopped'] or (h['hit'] and s['t'] >= h['hit']['t']): break
    end = (np.array(h['shield']['pointShipM']) if h['shieldStops'] else np.array(h['hit']['pointUe']) / 100)
    pts.append(tp(end[0], end[1])); dr.line(pts, fill=SER[b], width=3); c = tp(end[0], end[1]); dr.ellipse([c[0] - 6, c[1] - 6, c[0] + 6, c[1] + 6], outline=T1, width=2)
    refs = HULL['references']
    for name, key in (('舰尾', 'stern'), ('盾区边缘', 'shieldEdge'), ('装甲命中', 'armourHit')):
        p = np.array(refs[key]) / 100; q = tp(p[0], p[1]); dr.rectangle([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], outline=(255, 214, 102), width=2)
        dr.text((q[0] + 7, q[1] - 22 if key != 'stern' else q[1] + 6), name, fill=(255, 214, 102), font=F(14))
    dr.text((x0 + 12, y1 - 54), '第 1 发入盾点偏离盾轴 %.1f°（候选边 %d°、文档灰盒 %d°）→ %s' % (h['shield']['offAxisDeg'], HALF, DOC, '被盾挡下' if h['shieldStops'] else '越出盾区，打在装甲'), fill=T2_, font=F(15))
    dr.text((x0 + 12, y1 - 30), '俯视，红隼坐标（米，右为船头、下为右舷）；青线为 %d° 盾区边、虚线为 %d°；黄框为可定位参照' % (HALF, DOC), fill=MUTED, font=F(14))


topview((24, 70, 892, 560), 'S', NAME['S'] + '：第 1 发的实际航迹（相对红隼）'); topview((908, 70, 1776, 560), 'T', NAME['T'] + '：同一发')
# slip sensitivity
px0, py0, px1, py1 = 24, 584, 892, 960; dr.rectangle([px0, py0, px1, py1], fill=SURF)
dr.text((px0 + 12, py0 + 10), '侧滑角与入盾点偏离盾轴的角度（来弹对准船心、来自正后方）', fill=T2_, font=F(18, 'Medium'))
gx = lambda a: px0 + 70 + a / 50 * (px1 - px0 - 110); gy_ = lambda o: py1 - 50 - o / 90 * (py1 - py0 - 110)
for o in range(0, 91, 15): dr.line([(gx(0), gy_(o)), (gx(50), gy_(o))], fill=GRID); dr.text((px0 + 30, gy_(o) - 9), '%d°' % o, fill=MUTED, font=F(14))
for a in range(0, 51, 10): dr.text((gx(a) - 10, py1 - 42), '%d°' % a, fill=MUTED, font=F(14))
curve = []
for a10 in range(0, 501):
    a = a10 / 10; d = np.array([-math.cos(math.radians(a)), math.sin(math.radians(a))]); E2 = E[:2]; bq = d @ E2; disc = bq * bq - E2 @ E2 + R * R
    if disc < 0: break
    s = bq + math.sqrt(disc); x = s * d - E2; curve.append((gx(a), gy_(math.degrees(math.acos(np.clip(-x[0] / R, -1, 1))))))
dr.line(curve, fill=T1, width=2)
for o, col, lab in ((HALF, CYAN, '候选盾区 %d°' % HALF), (DOC, MUTED, '文档灰盒 %d°' % DOC)):
    dr.line([(gx(0), gy_(o)), (gx(50), gy_(o))], fill=col, width=1); dr.text((gx(36), gy_(o) - 20), lab, fill=col, font=F(14))
slip = SIM['slip']['yawDeg']; dr.line([(gx(slip), gy_(0)), (gx(slip), gy_(90))], fill=SER['T'], width=1); dr.text((gx(slip) + 4, gy_(88)), '现装侧滑 %d°' % slip, fill=SER['T'], font=F(14))
hT0 = next(x for x in HULL['hits']['T'] if x['i'] == 0); q = (gx(slip), gy_(hT0['shield']['offAxisDeg'])); dr.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], fill=SER['T'])
dr.text((q[0] + 8, q[1] - 4), '第 1 发实际 %.1f°（散布偏 1.2 m）' % hT0['shield']['offAxisDeg'], fill=T1, font=F(14))
dr.text((px0 + 70, py1 - 22), '侧滑角（船首偏离来弹方向）', fill=MUTED, font=F(14))
# timeline
tx0, ty0, tx1, ty1 = 908, 584, 1776, 960; dr.rectangle([tx0, ty0, tx1, ty1], fill=SURF)
dr.text((tx0 + 12, ty0 + 10), '时间（演练起点后秒数）', fill=T2_, font=F(18, 'Medium'))
T0, TE = 37.0, 42.5; tt = lambda t: tx0 + 150 + (t - T0) / (TE - T0) * (tx1 - tx0 - 180)
for t_ in np.arange(37.0, 42.51, 0.5): dr.line([(tt(t_), ty0 + 46), (tt(t_), ty1 - 52)], fill=GRID); dr.text((tt(t_) - 14, ty1 - 46), '%.1f' % t_, fill=MUTED, font=F(13))
rowsT = [('追兵对准', SER['S'], [(BR['S']['solutionT'], BR['S']['fireT'])]), ('GP007 出膛', (255, 180, 106), [(e['t'], e['t'] + 0.04) for e in ev('S', 'RaiderRoundFired')]),
         ('S 尾盾拦截', SER['S'], [(e['t'], e['t'] + 0.04) for e in ev('S', 'ShieldIntercept')]),
         ('T 许可·侧滑', SER['T'], [(ev('T', 'FirePermitOn')[0]['t'], ev('T', 'FirePermitOn')[0]['t'] + SIM['slip']['yawDeg'] / SIM['slip']['rateDegS'])]),
         ('T 背炮出膛', (191, 232, 255), [(e['t'], e['t'] + 0.04) for e in BR['T']['ownFired'] if e['t'] <= TE]),
         ('T 装甲受击', SER['T'], [(h['hit']['t'], h['hit']['t'] + 0.04) for h in HULL['hits']['T'] if h['hit']]),
         ('T 追兵侧闪', MUTED, [(e['t'], min(TE, e['t'] + 12)) for e in ev('T', 'RaiderBreak')])]
for j, (lab, col, spans) in enumerate(rowsT):
    y = ty0 + 54 + j * 34; dr.text((tx0 + 12, y), lab, fill=T1, font=F(15))
    for a, b_ in spans: dr.rectangle([tt(a), y + 2, max(tt(a) + 3, tt(b_)), y + 18], fill=col)
for k in ('K1', 'S2', 'S3'):
    x = tt(KEYS[k]); dr.line([(x, ty0 + 40), (x, ty1 - 56)], fill=T1, width=1); dr.text((x + 3, ty0 + 30), {'K1': 'K1', 'S2': 'S2/T2', 'S3': 'S3/T3'}[k], fill=T1, font=F(13, 'Medium'))
# assumptions
ax0, ay0, ax1, ay1 = 24, 984, 1776, 1280; dr.rectangle([ax0, ay0, ax1, ay1], fill=SURF)
dr.text((ax0 + 12, ay0 + 10), '假设与待定', fill=T2_, font=F(18, 'Medium'))
NOTES = ['尾盾（候选）：发射器在艉面中心 (−12.13, 0, 0.78) m，盾冠半径 8 m，盾区为绕船尾轴 ±%d°；弹的相对航迹先进入球面、且入点在盾区内才拦截。盾面只跟船身。' % HALF,
         '为什么不是 ±%d°：按文档灰盒角，现装 22° 侧滑后第 1 发入点 %.1f° 仍在盾内，许可自卫与尾盾可以同时占优；《舰载武器与防护》要求这种配装重新检查射界与代价。' % (DOC, hT0['shield']['offAxisDeg']),
         '储能沿用文档算例：电容 30，每发冲击 14，第 1、2 发后余 16、2，第 3 发起溢出（本样板关键帧只到第 2 发）。仪表盾弧的亮段 = 余量。',
         '现装部分：许可自卫后导航以 16°/s 侧滑到 22°，背炮 70°/s 转向、0.08° 上靶即发；追兵对 8 m 内将掠过的我方弹侧闪 12 s。GP007 第一轮还击沿用 ART-COMBAT-04 提案 P1，两分支是同一发弹。',
         '驾驶座：受击只标在主仪表（MAIN321），窗内不画盾光或火光；第三人称：盾面光贴实际拦截点，装甲火花贴船体射线交点且朝向入射面，均在事件发生之后出现。']
for i, n in enumerate(NOTES): dr.text((ax0 + 16, ay0 + 46 + i * 46), n, fill=T2_, font=F(16))
S_.save(os.path.join(W, 'sh-02-工程页.png'))
# ---------------------------------------------------------------- sh-03 references
S_ = Image.new('RGB', (24 + 2 * (936 + 24), 110 + 527 + 300), BG); dr = ImageDraw.Draw(S_)
dr.text((24, 18), '可定位参照（红隼坐标，厘米；在第三人称结果帧上的位置）与驾驶座仪表候选件放大', fill=T1, font=F(24, 'Medium'))
refs = HULL['references']; scr = HULL['referenceScreens']
for c, k in enumerate(('S3', 'T3')):
    x = 24 + c * 960; im_ = img('third-%s-1080.png' % k); sc = 936 / 1920; S_.paste(im_.resize((936, 527), Image.LANCZOS), (x, 96)); dr.text((x, 66), '%s · %s' % (k, NAME['S' if k == 'S3' else 'T']), fill=T1, font=F(18, 'Medium'))
    for j, (name, key) in enumerate((('舰尾', 'stern'), ('盾区边缘', 'shieldEdge'), ('装甲命中点', 'armourHit'), ('盾面拦截点', 'shieldIntercept'))):
        p = scr[k][key]['xy1080']; q = (x + p[0] * sc, 96 + p[1] * sc); vis = scr[k][key]['visible']
        if 0 <= p[0] < 1920 and 0 <= p[1] < 1080:
            dr.rectangle([q[0] - 7, q[1] - 7, q[0] + 7, q[1] + 7], outline=(255, 214, 102) if vis else MUTED, width=2); dr.text((q[0] + 9, q[1] - 9), name, fill=(255, 214, 102) if vis else MUTED, font=F(14))
        dr.text((x, 96 + 527 + 12 + j * 24), '%s：(%s) cm　%s' % (name, ', '.join('%.0f' % v for v in refs[key]), '可见' if vis else '被船体挡住/画外'), fill=T2_, font=F(15))
    w = CMP['images']['seat-%s-1080.png' % k]['widget']; crop = img('seat-%s-1080.png' % k).crop(tuple(w)).resize((150, 150), Image.LANCZOS)
    S_.paste(crop, (x + 936 - 150, 96 + 527 + 12)); dr.text((x + 936 - 150, 96 + 527 + 166), '驾驶座仪表候选件', fill=MUTED, font=F(13))
S_.save(os.path.join(W, 'sh-03-参照.png'))
print('SH_SHEETS ok')
