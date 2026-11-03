# ART-COMBAT-04 (Claude): annotated review sheets for GP007's first return fire (never player images).
#   rf-01-对照.png     both branches and both views on one grid (aim / muzzle / result), 1080p frames at 0.3, captions above
#   rf-02-工程对照.png  engineering: K-01-relative round paths (top view) with the hull outline and the actual hits; the crossing points in
#                     the plane of the stern seen from the GP007; the timeline of installed and proposed events; the two chase cameras
#   rf-03-候选格.png    damage as separate candidate cells, kept out of the player images: the H3 crop as rendered, the armour cell
#                     (ART-COMBAT-02 scorch texture at the BVH hit points) and the shield cell (ART-COMBAT-02 hex hit texture where the
#                     same rounds would meet a ±60° tail shield cap, radius 8 m about the stern - only if one is fitted)
# Series colours = validated dark categorical slots 1 / 2 of the dataviz reference palette on #1a1a19 (validate_palette.js: all pass).
# Usage: python rf_sheets.py <游戏 root> <work dir> <C01 source dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, W, C01SRC = sys.argv[1:4]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, C01SRC); sys.dont_write_bytecode = True
import rf_sim as RS
import c01_common as C
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); HULL = json.load(open(os.path.join(W, 'data', 'hull.json'), encoding='utf-8'))
VIEWS = json.load(open(os.path.join(W, 'data', 'views.json'), encoding='utf-8')); CMP = json.load(open(os.path.join(W, 'data', 'compose.json'), encoding='utf-8'))
GA = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art'); KEYS = SIM['keys']
PROBE = json.load(open(os.path.join(GA, 'ART-COMBAT-03-4b-first-fire-v1', 'staging-p0', 'data', 'probe.json'), encoding='utf-8'))   # frozen, read only
TEX = os.path.join(GA, 'ART-COMBAT-02-shield-exchange-v1', 'work', 'textures')
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
F = lambda px, w='Regular': ImageFont.truetype(os.path.join(FONTS, 'HarmonyOS_Sans_SC_%s.ttf' % w), px)
BG, SURF, T1, T2, MUTED, GRID = (14, 14, 13), (26, 26, 25), (240, 239, 236), (195, 194, 183), (140, 139, 132), (56, 56, 53)
SER = {'D': (57, 135, 229), 'H': (217, 89, 38)}                          # #3987e5, #d95926
NAME = {'D': '规避（侧推）', 'H': '未及时机动'}
img = lambda n: Image.open(os.path.join(W, 'player', n)).convert('RGB')
BR = SIM['branches']; ev = lambda b, k: [e['t'] for e in BR[b]['events'] if e['kind'] == k]
# ---------------------------------------------------------------- rf-01
cols = [('对准（共同）', 'K1', 'K1'), ('出膛', 'D2', 'H2'), ('结果', 'D3', 'H3')]
WHAT = {'K1': '追兵取得射击解 0.4 s：敌炮已对准，尚未开火；卡片出现「规避　C」', 'D2': '已向右舷侧推 1.5 s（左舷喷口亮）；GP007 炮口焰，第 1 发出膛',
        'H2': '保持航向；GP007 炮口焰，第 1 发出膛', 'D3': '第 1、2 发从左舷外掠过，窗前可见弹迹（4 发全部近失，2–5 m）',
        'H3': '第 1、2 发打在艉部（第 3、4 发随后从艉下擦过）；座舱只见底边受击光'}
tw, th = 576, 324; gx, gy = 18, 64; left = 210; top = 96; rows = [('seat', 'D'), ('seat', 'H'), ('chase', 'D'), ('chase', 'H')]
S = Image.new('RGB', (left + 3 * (tw + gx), top + len(rows) * (th + gy) + 10), BG); dr = ImageDraw.Draw(S)
dr.text((24, 22), 'GP007 第一轮还击 · 同一满载红隼、同一来袭方向（正后方 2.1 km）· 驾驶座与追尾关键帧（t 为演练起点后秒数）', fill=T1, font=F(28, 'Medium'))
for r_, (view, b) in enumerate(rows):
    y = top + r_ * (th + gy); dr.rectangle([24, y + 30, 32, y + 30 + th], fill=SER[b])
    dr.multiline_text((44, y + 30 + th / 2 - 30), '%s\n%s' % ('驾驶座' if view == 'seat' else '追尾', NAME[b]), fill=T1, font=F(22, 'Medium'), spacing=8)
    for c, (cap, kd, kh) in enumerate(cols):
        k = kd if b == 'D' else kh; x = left + c * (tw + gx); v = CMP['images']['%s-%s-1080.png' % (view, k)]
        S.paste(img('%s-%s-1080.png' % (view, k)).resize((tw, th), Image.LANCZOS), (x, y + 30))
        dr.text((x, y), '%s · %s · t %.2f s · %s　%s' % (k, cap, v['t'], *v['labels']), fill=T1, font=F(19, 'Medium'))
        dr.text((x, y + 32 + th), WHAT[k], fill=T2, font=F(17))
S.save(os.path.join(W, 'rf-01-对照.png'))
# ---------------------------------------------------------------- rf-02 engineering
S = Image.new('RGB', (1800, 1230), BG); dr = ImageDraw.Draw(S)
dr.text((24, 18), '弹道、遮挡、朝向与时间（以红隼为原点的船体坐标；红隼航向不变，规避分支向右舷侧推）', fill=T1, font=F(27, 'Medium'))
for i, b in enumerate(('D', 'H')):
    dr.rectangle([24 + i * 260, 64, 40 + i * 260, 80], fill=SER[b]); dr.text((48 + i * 260, 58), NAME[b], fill=T2, font=F(18))
prof = PROBE['profile']
# panel 1: top view, x right = forward, y down = starboard, metres
bx0, by0, bx1, by1 = 24, 96, 1180, 560; dr.rectangle([bx0, by0, bx1, by1], fill=SURF)
X0, X1, Y0, Y1 = -80.0, 45.0, -20.0, 14.0; sc = min((bx1 - bx0 - 60) / (X1 - X0), (by1 - by0 - 70) / (Y1 - Y0))
tp = lambda x, y: (bx0 + 40 + (x - X0) * sc, by0 + 46 + (y - Y0) * sc)
for gx_ in range(-80, 41, 20):
    dr.line([tp(gx_, Y0), tp(gx_, Y1)], fill=GRID); dr.text((tp(gx_, Y1)[0] - 10, by1 - 22), '%d' % gx_, fill=MUTED, font=F(14))
for gy_ in (-20, -10, 0, 10):
    dr.line([tp(X0, gy_), tp(X1, gy_)], fill=GRID); dr.text((bx0 + 6, tp(X0, gy_)[1] - 9), '%d' % gy_, fill=MUTED, font=F(14))
dr.text((bx0 + 12, by0 + 10), '俯视：每发弹相对红隼的轨迹（米，左为艉、下为右舷）', fill=T2, font=F(18, 'Medium'))
outline = [tp(p['x'] / 100, -p['halfY'] / 100) for p in prof] + [tp(p['x'] / 100, p['halfY'] / 100) for p in prof[::-1]]
dr.polygon(outline, fill=(70, 72, 70), outline=(110, 112, 108))
for b in ('D', 'H'):
    for rd in BR[b]['rounds']:
        h = next(x for x in HULL['hull'][b] if x['i'] == rd['i']); pts = []
        for s in BR[b]['samples']:
            q = next((x for x in s['rounds'] if x['i'] == rd['i']), None)
            if q is None: continue
            p = np.array(q['p']) - s['hp']
            if X0 - 5 < p[0] < X1 + 5: pts.append(tp(p[0], p[1]))
            if h['hit'] and s['t'] >= h['hit']['t']: break
        if len(pts) > 1: dr.line(pts, fill=SER[b], width=2)
        if h['hit']:
            q = np.array(h['hit']['pointUe']) / 100; c = tp(q[0], q[1]); dr.ellipse([c[0] - 6, c[1] - 6, c[0] + 6, c[1] + 6], outline=T1, width=2)
dD = HULL['hull']['D']; dH = HULL['hull']['H']
dr.text((bx0 + 40, by1 - 52), '规避：%d 发全过左舷，离船体最近 %s m；未及时机动：%d 发入艉部（白圈），%d 发从艉下 %s m 擦过' % (
    len(dD), ' / '.join('%.1f' % (h['closestPassCm'] / 100) for h in dD), sum(1 for h in dH if h['hit']), sum(1 for h in dH if not h['hit']),
    ' / '.join('%.1f' % (h['closestPassCm'] / 100) for h in dH if not h['hit'])), fill=T2, font=F(16))
# panel 2: the stern plane seen from the GP007 (y right = starboard seen from behind is left... drawn as seen from astern: starboard on the left)
sx0, sy0, sx1, sy1 = 1200, 96, 1776, 560; dr.rectangle([sx0, sy0, sx1, sy1], fill=SURF)
dr.text((sx0 + 12, sy0 + 10), '从 GP007 看：弹穿过艉面所在平面的位置（米）', fill=T2, font=F(18, 'Medium'))
ssc = 15.0; cxp, cyp = (sx0 + sx1) / 2, sy0 + 250
sp = lambda y, z: (cxp - y * ssc, cyp - z * ssc)                          # seen from astern: starboard (+y) to the left
for p in prof:                                                             # the stern section only (x <= -10 m): the union of the whole hull
    if p['x'] > -1000: continue                                            # would cover rounds that pass between the keel skids (BVH: no hit)
    a, b_ = sp(p['halfY'] / 100, p['topZ'] / 100), sp(-p['halfY'] / 100, p['botZ'] / 100)
    dr.rectangle([min(a[0], b_[0]), min(a[1], b_[1]), max(a[0], b_[0]), max(a[1], b_[1])], fill=(70, 72, 70))
for b in ('D', 'H'):
    for rd in BR[b]['rounds']:
        best = None
        for s in BR[b]['samples']:
            q = next((x for x in s['rounds'] if x['i'] == rd['i']), None)
            if q is None: continue
            p = np.array(q['p']) - s['hp']
            if best is not None and best[0] < -12.43 <= p[0]:
                f = (-12.43 - best[0]) / (p[0] - best[0]); cr = best + (p - best) * f; c = sp(cr[1], cr[2])
                dr.ellipse([c[0] - 6, c[1] - 6, c[0] + 6, c[1] + 6], fill=SER[b]); dr.text((c[0] + 8, c[1] - 9), '%d' % (rd['i'] + 1), fill=T1, font=F(14)); break
            best = p
dr.text((sx0 + 16, sy1 - 78), '灰：K-01 艉段（x ≤ −10 m）从正后方看的轮廓，左为右舷', fill=MUTED, font=F(15))
dr.text((sx0 + 16, sy1 - 54), '规避分支落点在左舷外；未及时机动分支 1、2 发', fill=T2, font=F(15))
dr.text((sx0 + 16, sy1 - 32), '在艉面上，3、4 发低于艉底', fill=T2, font=F(15))
# panel 3: timeline
tx0, ty0, tx1, ty1 = 24, 584, 1776, 900; dr.rectangle([tx0, ty0, tx1, ty1], fill=SURF)
dr.text((tx0 + 12, ty0 + 10), '时间（演练起点后秒数）与事件', fill=T2, font=F(18, 'Medium'))
T0, T1_ = 36.5, 43.0; tt = lambda t: tx0 + 170 + (t - T0) / (T1_ - T0) * (tx1 - tx0 - 220)
for t_ in np.arange(37.0, 43.01, 0.5):
    dr.line([(tt(t_), ty0 + 48), (tt(t_), ty1 - 70)], fill=GRID); dr.text((tt(t_) - 14, ty1 - 64), '%.1f' % t_, fill=MUTED, font=F(14))
sol = BR['H']['solutionT']; fire = BR['H']['fireT']
for j, b in enumerate(('D', 'H')):
    y = ty0 + 70 + j * 80; dr.text((tx0 + 16, y + 4), NAME[b], fill=T1, font=F(17, 'Medium'))
    dr.rectangle([tt(sol), y, tt(fire), y + 26], fill=(80, 80, 76)); dr.text((tt(sol) + 6, y + 3), '追兵射击解保持 2 s（现装）', fill=T1, font=F(14))
    if b == 'D':
        e0 = ev('D', 'EvadeStarted')[0]; e1 = ev('D', 'EvadeEnded')[0]; dr.rectangle([tt(e0), y + 30, tt(e1), y + 44], fill=SER['D'])
        dr.text((tt(e0) + 4, y + 46), '侧推 2 m/s²（提案 P2，反应 0.5 s）', fill=T2, font=F(14))
    for rd in BR[b]['rounds']:
        h = next(x for x in HULL['hull'][b] if x['i'] == rd['i']); x0 = tt(rd['tFire'])
        x1 = tt(h['hit']['t']) if h['hit'] else tt(h['tClosest'] or rd['tFire'] + 2.3)
        dr.line([(x0, y + 13), (x1, y + 13)], fill=SER[b], width=2); dr.ellipse([x1 - 5, y + 8, x1 + 5, y + 18], fill=(T1 if h['hit'] else SER[b]))
for k in ('K1', 'D2', 'D3'):
    x = tt(KEYS[k]); dr.line([(x, ty0 + 40), (x, ty0 + 232)], fill=T2, width=1); dr.text((x + 3, ty0 + 36), {'K1': 'K1', 'D2': 'D2 / H2', 'D3': 'D3 / H3'}[k], fill=T1, font=F(14, 'Medium'))
dr.text((tx0 + 170, ty1 - 34), '出膛 %.2f–%.2f s（提案 P1：射击解稳定即开火，4 发、0.12 s、920 m/s）；白点 = 船体射线判定的真实命中，彩点 = 最近掠过' % (fire, fire + 0.36), fill=T2, font=F(15))
# panel 4: cameras and orientation
cx0, cy0, cx1, cy1 = 24, 924, 1776, 1210; dr.rectangle([cx0, cy0, cx1, cy1], fill=SURF)
dr.text((cx0 + 12, cy0 + 10), '机位、朝向与遮挡', fill=T2, font=F(18, 'Medium'))
tail = VIEWS['cameras']['D3']
NOTES = ['驾驶座：现装座位眼点 (725, 0, 187) cm、FOV 76，看 +X。追兵在正后方，窗内只看得到越过船头的弹；对准与出膛靠目标标记和卡片读出。',
         '追尾（对准、出膛）：现装追逐演练机位，眼点 = −34 m·视线 − 11 m·侧向 + 7.2 m，看向接触点，FOV 64。船体与 GP007 同框；它看不到朝向追兵的艉面。',
         '追尾（结果）：现装外部环绕机位拖到艉后（yaw %.0f°、仰 %.2f rad、%.0f m，FOV 52），用冻结船体射线选出能同时看清艉面命中、左舷掠过和侧推喷口的位置；此时 GP007 在镜头后。' % (
             math.degrees(tail['yawRad']), tail['elRad'], tail['distCm'] / 100),
         'GP007 朝向：射击解期间机首按 60°/s 转向炮口提前量（提案），出膛时机首与弹道夹角 ≤ 0.05°；速度仍按现装追击规则。两条分支的出膛时刻相同，规避不推迟开火。',
         '遮挡：GP007 到红隼的视线全程无遮挡（演练场无掩体）；追尾画面里的弹迹只画冻结船体射线判定为可见的部分。']
for i, n in enumerate(NOTES):
    dr.text((cx0 + 16, cy0 + 46 + i * 44), n, fill=T2, font=F(16))
S.save(os.path.join(W, 'rf-02-工程对照.png'))
# ---------------------------------------------------------------- rf-03 candidate cells
cam = VIEWS['cameras']['H3']; hits = [np.array(h['hit']['pointUe']) for h in HULL['hull']['H'] if h['hit']]
xy, z = C.project(cam, np.array(hits)); cxh, cyh = xy[:, 0].mean(), xy[:, 1].mean(); half = 210
box = (int(cxh - half), int(cyh - half), int(cxh + half), int(cyh + half)); base = Image.open(os.path.join(W, 'renders', 'H3-chase.png')).convert('RGB')
player = img('chase-H3-1080.png').crop(box)
scorch = Image.open(os.path.join(TEX, 'T_SX_scorch.png')).convert('RGBA'); shield = Image.open(os.path.join(TEX, 'T_SX_shield_hit.png')).convert('RGBA')
ar = np.asarray(base.crop(box), float)


def overlay(arr, tex, x, y, w, h, mode):
    t = np.asarray(tex.resize((w, h)), float); a = t[..., 3:] / 255; x0, y0 = int(x - w / 2), int(y - h / 2)
    x0c, y0c = max(0, x0), max(0, y0); x1c, y1c = min(arr.shape[1], x0 + w), min(arr.shape[0], y0 + h)
    if x1c <= x0c or y1c <= y0c: return
    sub = a[y0c - y0:y1c - y0, x0c - x0:x1c - x0]
    if mode == 'dark': arr[y0c:y1c, x0c:x1c] = arr[y0c:y1c, x0c:x1c] * (1 - 0.85 * sub) + np.array([10, 9, 8.0]) * 0.85 * sub
    else: arr[y0c:y1c, x0c:x1c] = 255 - (255 - arr[y0c:y1c, x0c:x1c]) * (255 - np.clip(sub * np.array([107, 219, 255.0]) * 1.6, 0, 255)) / 255


fpx = (960 / math.tan(math.radians(cam['fovHDeg']) / 2))
for p, (x, y) in zip(hits, xy):                                             # scorch: darkening decal 1.7 x 0.7 m at the hit, projected size
    d = np.linalg.norm(p - np.array(cam['eyeUe'])); w = max(4, int(170 * fpx / d)); overlay(ar, scorch, x - box[0], y - box[1], w, max(2, int(w * 0.4)), 'dark')
armour = Image.fromarray(np.clip(ar, 0, 255).astype(np.uint8))
E_SH = np.array([-1213.0, 0.0, 78.0]); R_SH = 800.0; shield_pts = []
for rd in BR['H']['rounds']:                                                # where each round would meet the cap (straight relative path)
    s0 = RS.at(BR['H'], rd['t0']); a = (np.array(rd['p0']) - s0['hp']) * 100; v = (np.array(rd['v']) - np.array(s0['hv'])); v /= np.linalg.norm(v)
    oc = a - E_SH; bq = oc @ v; cq = oc @ oc - R_SH ** 2; disc = bq * bq - cq
    if disc > 0:
        tq = -bq - math.sqrt(disc); x = a + v * tq; off = math.degrees(math.acos(np.clip(((x - E_SH) / R_SH) @ np.array([-1.0, 0, 0]), -1, 1)))
        if off <= 60: shield_pts.append(x)
sxy, sz = C.project(cam, np.array(shield_pts)) if shield_pts else (np.zeros((0, 2)), np.zeros(0))
allp = np.vstack([xy, sxy]); half2 = max(210, int(np.abs(allp - allp.mean(0)).max()) + 140); c2 = allp.mean(0)
box2 = (int(c2[0] - half2), int(c2[1] - half2), int(c2[0] + half2), int(c2[1] + half2))
full = np.zeros((box2[3] - box2[1], box2[2] - box2[0], 3)); bw = np.asarray(base, float)          # pad with black beyond the frame
X0, Y0 = max(0, box2[0]), max(0, box2[1]); X1, Y1 = min(1920, box2[2]), min(1080, box2[3])
full[Y0 - box2[1]:Y1 - box2[1], X0 - box2[0]:X1 - box2[0]] = bw[Y0:Y1, X0:X1]
for (x, y), p, zz in zip(sxy, shield_pts, sz):
    d = np.linalg.norm(p - np.array(cam['eyeUe'])); w = max(4, int(220 * fpx / d)); overlay(full, shield, x - box2[0], y - box2[1], w, w, 'light')
shield_img = Image.fromarray(np.clip(full, 0, 255).astype(np.uint8))
tile = 420; S = Image.new('RGB', (24 + 3 * (tile + 24), 110 + tile + 70), BG); dr = ImageDraw.Draw(S)
dr.text((24, 18), '受击后果的独立候选格（同一 H3 机位局部；只用于评审，不进玩家图，不在玩家图里预报损伤）', fill=T1, font=F(24, 'Medium'))
for c, (im_, cap, sub) in enumerate(((player, '玩家图原样：命中火花（GP008 metal_hit）', '只在实际相交后出现'),
                                     (armour.convert('RGB'), '候选 · 装甲受损：焦痕留在命中点', '沿用 ART-COMBAT-02 焦痕贴图'),
                                     (shield_img, '候选 · 若配尾盾：同一轮在盾面受阻', '±60° 尾盾冠、半径 8 m：%d 发在艉后 8 m 触盾，落在此机位画框外（黑底为画框外延）' % len(shield_pts)))):
    x = 24 + c * (tile + 24); S.paste(im_.resize((tile, tile), Image.LANCZOS), (x, 96)); dr.text((x, 66), cap, fill=T1, font=F(18, 'Medium')); dr.text((x, 96 + tile + 10), sub, fill=T2, font=F(16))
S.save(os.path.join(W, 'rf-03-候选格.png'))
print('RF_SHEETS ok', len(shield_pts))
