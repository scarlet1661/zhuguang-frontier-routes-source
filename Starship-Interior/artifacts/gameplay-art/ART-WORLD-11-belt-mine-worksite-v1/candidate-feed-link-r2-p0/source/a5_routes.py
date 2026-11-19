# MAIN659 pre-model readability check (user, mid-task): transfer points chosen on the ORIGINAL berth frame first, then the legs laid both ways.
# Two route families, each a polyline of gallery legs (belt line, 3.2 m wide gallery 2.4 m deep, slope <= 15 deg) joined by transfer towers (6 x 6 m):
#   R1 "over the top": pickup at the face foot -> tower W of the crew module (visible in the berth frame) -> one level-ish high leg over reuse00 into the hopper.
#   R2 "south + reference point": pickup -> tower SW of reuse00 -> along the south side to the engineering reference point (-48, 64) -> north over the
#        link reuse03 -> tower N of the gantry -> high leg into the hopper.
# Each leg / tower is tested (separating axes) against every installed triangle AND conservative solid boxes of the lattice / hollow objects (derrick 003,
# gantry legs + beam + masts, crew module reuse00, link reuse03); min clearance by bisection of the margin. Visibility: samples along every leg and the
# tower tops, ray cast + in frame + outside HUD / player ship, for berth-wide and approach-near. Writes routes.json and the two original frames with the
# projected routes (design sketches, not renders).   Usage: python a5_routes.py <scene dir> <out dir>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SC, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence'
CAMS = json.load(open(os.path.join(EV, 'Rim621', 'comparison.json'), encoding='utf-8-sig'))['cameras']
PHOTO = {k: os.path.join(EV, 'BerthContact641', 'terminal', 'shipping', '720', k + '.png') for k in ('berth-wide', 'approach-near')}
Z = np.load(os.path.join(SC, 'scene.npz'), allow_pickle=True); T = Z['tris']; NM = Z['names']; keep = NM != 'berth'; T, NM = T[keep], NM[keep]
H = np.load(os.path.join(SC, 'heights.npz'), allow_pickle=True); xs, ys, FL, OB = H['xs'], H['ys'], H['floor'], H['obj']; G = float(xs[1] - xs[0])
def box_tris(lo, hi):
    x0, y0, z0 = lo; x1, y1, z1 = hi; V = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]; return V[np.array(F)]
SOLID = {'003 井架（外包络）': ((-41.9, 123.1, 5.6), (-28.1, 136.9, 68.5)), 'reuse00 值班舱（外包络）': ((-96.6, 66.0, -2.15), (-68.0, 130.0, 25.85)), 'reuse03 连廊（外包络）': ((-70.34, 71.12, 1.12), (-46.16, 80.88, 10.88)),
         '000 门架西腿 + reuse04 桅杆（外包络）': ((-45.13, 67.6, -2.15), (-40.87, 82.4, 47.2)), '000 门架东腿 + reuse05 桅杆（外包络）': ((40.87, 67.6, -2.15), (45.13, 82.4, 47.2)), '000 门架横梁（外包络）': ((-45.0, 64.87, 21.5), (45.0, 82.0, 39.0))}
ST = [box_tris(np.array(a), np.array(b)) for a, b in SOLID.values()]; T = np.concatenate([T] + ST); NM = np.concatenate([NM] + [np.array([k] * 12) for k in SOLID])
TLO, THI = T.min(1), T.max(1)
def floor_at(x, y):
    i, j = int((x - xs[0]) / G + 0.5), int((y - ys[0]) / G + 0.5); f = FL[i, j]; o = OB[i, j]; f = float(max(f if f > -1e8 else -4.05, -4.05))
    return float(max(f, o)) if -1e8 < o < -1.0 else f
FLOORISH = ['rock (Rim619)', '009', '008', 'pad577/baseN', 'pad577/baseS']
def obb_hits(c, A, h, margin, sel=None):
    h = np.asarray(h) + margin; ext = np.abs(A) @ h; idx = np.where((THI >= c - ext).all(1) & (TLO <= c + ext).all(1))[0]
    if sel is not None and len(idx): idx = idx[sel(idx)]
    if not len(idx): return []
    v = (T[idx] - c) @ A; out = np.ones(len(idx), bool)
    for k in range(3): out &= ~((v[:, :, k].min(1) > h[k]) | (v[:, :, k].max(1) < -h[k]))
    e = [v[:, 1] - v[:, 0], v[:, 2] - v[:, 1], v[:, 0] - v[:, 2]]; n = np.cross(e[0], e[1]); out &= ~(np.abs(np.einsum('ij,ij->i', n, v[:, 0])) > np.abs(n) @ h + 1e-9)
    for ei in e:
        for ax in np.eye(3):
            a = np.cross(ax, ei); pr = np.einsum('nkj,nj->nk', v, a); rr = np.abs(a) @ h; out &= ~((pr.min(1) > rr + 1e-9) | (pr.max(1) < -rr - 1e-9))
    return sorted(set(NM[idx[out]].tolist()))
W_, D_ = 3.2, 2.4
def leg_box(a, b, cut0=0.0, cut1=0.0):
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); u = d / L; a2, b2 = a + u * cut0, b - u * cut1; L2 = np.linalg.norm(b2 - a2)
    s = np.cross(u, [0, 0, 1.0]); s /= np.linalg.norm(s); up = np.cross(s, u); c = (a2 + b2) / 2 - up * (D_ / 2 - 0.4); return c, np.stack([u, s, up], 1), (L2 / 2, W_ / 2, D_ / 2)
def tower_box(t, ztop): f = floor_at(t[0], t[1]); return np.array([t[0], t[1], (f + 0.1 + ztop + 2) / 2]), np.eye(3), (3.0, 3.0, (ztop + 2 - f - 0.1) / 2), f
def clearance(c, A, h, sel=None):
    if obb_hits(c, A, h, 0.0, sel): return 0.0, obb_hits(c, A, h, 0.0, sel)
    lo, hi = 0.0, 6.0
    if not obb_hits(c, A, h, hi, sel): return 6.0, ['(> 6 m)']
    for _ in range(14):
        m = (lo + hi) / 2
        if obb_hits(c, A, h, m, sel): hi = m
        else: lo = m
    return round(lo, 2), obb_hits(c, A, h, hi, sel)
V0 = T[:, 0]; E1 = T[:, 1] - T[:, 0]; E2 = T[:, 2] - T[:, 0]; REAL = ~np.isin(NM, list(SOLID))
HUD = {'berth-wide': [(18, 14, 295, 50), (488, 18, 792, 54), (1040, 14, 1262, 50), (414, 614, 866, 694), (530, 313, 770, 407)], 'approach-near': [(18, 14, 295, 50), (955, 14, 1262, 50), (457, 614, 822, 694)]}
def proj(cam, p):
    c = CAMS[cam]; e = np.array(c['eye']); fw, rt, up = [np.array(x, float) for x in c['basis']]; f = 640 / math.tan(math.radians(c['fov'] / 2)); d = np.asarray(p) - e; z = d @ fw
    return np.array([640 + f * (d @ rt) / z, 360 - f * (d @ up) / z]), z
def seen(cam, p):
    q, z = proj(cam, p)
    if z <= 0 or not (0 <= q[0] < 1280 and 0 <= q[1] < 720) or any(a <= q[0] <= c and b <= q[1] <= d for a, b, c, d in HUD[cam]): return False
    o = np.array(CAMS[cam]['eye']); d = p - o; L = np.linalg.norm(d); d = d / L; pv = np.cross(d, E2[REAL]); det = np.einsum('ij,ij->i', E1[REAL], pv); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - V0[REAL]
    u = np.einsum('ij,ij->i', tv, pv) * inv; q2 = np.cross(tv, E1[REAL]); w = (q2 @ d) * inv; t = np.einsum('ij,ij->i', E2[REAL], q2) * inv
    return not bool((ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 0.3) & (t < L - 1.2)).any())
SL = math.tan(math.radians(15.0))
P = np.array([-160.0, 106.6, floor_at(-160.0, 106.6) + 2.2]); HEAD = np.array([0.0, 126.5, 38.6])
def build(name, pts):
    """pts: list of (x, y, z_in, z_out) along the route; z_in = belt arriving, z_out = belt leaving (tower lifts in between)."""
    legs, towers = [], []
    for k in range(len(pts) - 1):
        a = np.array(pts[k][:2] + (pts[k][3],)); b = np.array(pts[k + 1][:2] + (pts[k + 1][2],)); L = float(np.linalg.norm(b[:2] - a[:2])); sl = abs(b[2] - a[2]) / L
        cut0 = 6.0 if k == 0 else 3.0; cut1 = 8.0 if k == len(pts) - 2 else 3.0
        cl, by = clearance(*leg_box(a, b, cut0, cut1)); legs.append({'from': a.round(2).tolist(), 'to': b.round(2).tolist(), 'planM': round(L, 1), 'slopeDeg': round(math.degrees(math.atan(sl)), 1), 'minClearM': cl, 'limitedBy': by})
    for k in range(1, len(pts) - 1):
        x, y, zi, zo = pts[k]; c, A, h, f = tower_box((x, y), max(zi, zo)); sel = lambda idx, f=f: ~np.isin(NM[idx], FLOORISH) | (TLO[idx, 2] > f + 0.15)
        cl, by = clearance(c, A, h, sel); towers.append({'at': [x, y], 'floorZ': round(f, 2), 'topZ': round(max(zi, zo) + 2, 2), 'heightM': round(max(zi, zo) + 2 - f, 1), 'liftM': round(zo - zi, 1), 'minClearM': cl, 'limitedBy': by})
    vis = {}
    for cam in ('berth-wide', 'approach-near'):
        legv = []
        for lg in legs:
            a, b = np.array(lg['from']), np.array(lg['to']); s = [a + (b - a) * t for t in np.linspace(0.04, 0.96, 13)]; legv.append(sum(seen(cam, p + np.array([0, 0, 0.3])) for p in s))
        tv = [seen(cam, np.array([tw['at'][0], tw['at'][1], tw['topZ'] - 0.5])) for tw in towers]
        vis[cam] = {'legSamplesSeenOf13': legv, 'towerTopSeen': tv, 'pickupSeen': seen(cam, P + np.array([0, 0, 1.0])), 'headSeen': seen(cam, HEAD)}
    return {'name': name, 'points': [list(map(float, p)) for p in pts], 'legs': legs, 'towers': towers, 'visibility': vis}
TA = (-134.0, 99.0); dA = math.hypot(TA[0] - P[0], TA[1] - P[1]); zA = P[2] + SL * dA
R1 = build('R1 越顶：采面脚 → 值班舱西侧转接塔 → 高位廊道越过值班舱进顶斗', [(P[0], P[1], P[2], P[2]), (TA[0], TA[1], zA, 40.2), (HEAD[0], HEAD[1], HEAD[2], HEAD[2])])
TB0 = (-106.0, 62.5); TB1 = (-49.5, 63.0); TB2 = (-49.5, 96.0)
d0 = math.hypot(TB0[0] - P[0], TB0[1] - P[1]); z0 = P[2] + SL * d0 * 0.5
R2 = build('R2 绕南：采面脚 → 值班舱西南转接 → 南侧到参考点 (−49.5, 63) → 越连廊向北 → 门架北侧转接塔 → 高位廊道进顶斗',
           [(P[0], P[1], P[2], P[2]), (TB0[0], TB0[1], z0, z0), (TB1[0], TB1[1], z0, 14.5), (TB2[0], TB2[1], 14.5 + SL * 33 * 0.6, 40.2), (HEAD[0], HEAD[1], HEAD[2], HEAD[2])])
RES = {'pickup': P.tolist(), 'head': HEAD.tolist(), 'gallery': {'widthM': W_, 'depthBelowBeltM': D_ - 0.4, 'maxSlopeDeg': 15}, 'conservativeSolids': {k: [list(a), list(b)] for k, (a, b) in SOLID.items()}, 'routes': [R1, R2]}
json.dump(RES, open(os.path.join(OUT, 'routes.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for R in (R1, R2): print(json.dumps({'name': R['name'], 'legs': [(l['planM'], l['slopeDeg'], l['minClearM'], l['limitedBy']) for l in R['legs']], 'towers': [(t['at'], t['heightM'], t['minClearM'], t['limitedBy']) for t in R['towers']], 'vis': R['visibility']}, ensure_ascii=False))
# ---------------------------------------------------------------- sketches on the originals
F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
for cam in ('berth-wide', 'approach-near'):
    im = Image.open(PHOTO[cam]).convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
    for R, col in ((R1, (255, 160, 40)), (R2, (90, 200, 255))):
        pts = R['points']
        for lg in R['legs']:
            a, b = np.array(lg['from']), np.array(lg['to']); S = [a + (b - a) * t for t in np.linspace(0, 1, 40)]; Q = [proj(cam, p)[0] for p in S]; vv = [seen(cam, p + np.array([0, 0, 0.3])) for p in S]
            for k in range(len(Q) - 1): d.line([tuple(Q[k]), tuple(Q[k + 1])], fill=col + ((255,) if vv[k] else (90,)), width=4 if vv[k] else 2)
        for tw in R['towers']:
            q0 = proj(cam, np.array([tw['at'][0], tw['at'][1], tw['floorZ']]))[0]; q1 = proj(cam, np.array([tw['at'][0], tw['at'][1], tw['topZ']]))[0]; d.line([tuple(q0), tuple(q1)], fill=col + (255,), width=7)
    q = proj(cam, P)[0]; d.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], outline=(255, 255, 255), width=2); q = proj(cam, HEAD)[0]; d.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], outline=(255, 60, 60), width=3)
    sh = Image.new('RGB', (1280, 720 + 70), (18, 22, 26)); sh.paste(im, (0, 70)); g = ImageDraw.Draw(sh)
    g.text((10, 6), '%s 原图（BerthContact641 720p）+ 路线投影（设计草图，非渲染）：橙 = R1 越顶，蓝 = R2 绕南；粗线 = 看得见，细线 = 被挡/HUD；竖粗线 = 转接塔；白圈 = 取料端，红圈 = 顶斗' % cam, font=F(15), fill=(240, 240, 240))
    g.text((10, 36), 'R1 可见样点（每段 13）：%s · R2：%s' % (R1['visibility'][cam]['legSamplesSeenOf13'], R2['visibility'][cam]['legSamplesSeenOf13']), font=F(15), fill=(255, 220, 140))
    sh.save(os.path.join(OUT, 'sketch_%s.png' % cam))
print('sketches done')
