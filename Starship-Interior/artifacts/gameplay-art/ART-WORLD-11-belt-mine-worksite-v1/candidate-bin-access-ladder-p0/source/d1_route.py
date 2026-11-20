# MAIN691 (Claude): route facts from the berth to the MAIN641 bridge over the installed 砾环 rows, ladder checks, and a plan figure.
# Usage: python d1_route.py <site.npz> <bridge.obj> <ladder.obj> <idmap0.npz> <trial.json> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
NPZ, BOBJ, LOBJ, IDM, TJ, OUT = sys.argv[1:7]; S = np.load(NPZ); T = json.load(open(TJ)); M = np.load(IDM)
def objtris(p):
    V = []; F = []; G = []; g = None
    for l in open(p, encoding='ascii'):
        t = l.split()
        if not t: continue
        if t[0] == 'v': V.append([float(x) for x in t[1:4]])
        elif t[0] == 'g': g = t[1]
        elif t[0] == 'f': F.append([int(x) - 1 for x in t[1:4]]); G.append(g)
    return np.array(V)[np.array(F)], G
BR, _ = objtris(BOBJ); LA, LG = objtris(LOBJ)
B11 = S['011'].astype(float)
def surf_at(tri, x, y):
    ab, ac = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]; cr = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]; den = cr(ab, ac); ok = np.abs(den) > 1e-9
    d = np.array([x, y]) - tri[:, 0, :2]; u = np.where(ok, cr(d, ac) / np.where(ok, den, 1), -1); v = np.where(ok, cr(ab, d) / np.where(ok, den, 1), -1)
    use = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9); z = (tri[:, 0, 2] + u * ab[:, 2] + v * ac[:, 2])[use]; return float(z.max()) if len(z) else None
# ---- ladder checks: every 12-triangle box wound outward; which vertices sit inside bin 011 / below deck (intended seats only)
boxes = LA.reshape(-1, 12, 3, 3); bw = []
for b in boxes:
    c = b.reshape(-1, 3).mean(0); bw.append(all(np.dot(np.cross(t[1] - t[0], t[2] - t[0]), t.mean(0) - c) > 0 for t in b))
NK = [np.array([math.cos(math.radians(15 + 30 * k)), math.sin(math.radians(15 + 30 * k))]) for k in range(12)]
def inside_bin(p):
    q = p[:2] - [70, -90]; d = max(float(np.dot(q, n)) for n in NK)
    if 3.05 < p[2] < 25.85: return d < 10 * math.cos(math.radians(15)) - 1e-6
    if 25.85 <= p[2] < 26.05: return d < 10.1 * math.cos(math.radians(15)) - 1e-6
    rz = surf_at(B11, p[0], p[1]); return rz is not None and p[2] < rz - 1e-6 and d < 10 * math.cos(math.radians(15))
P = LA.reshape(-1, 3); ins = np.array([inside_bin(p) for p in P]); below = P[:, 2] < -2.05 - 1e-6
seat_depth_wall = [round(10 * math.cos(math.radians(15)) - max(float(np.dot(p[:2] - [70, -90], n)) for n in NK), 4) for p in P[ins & (P[:, 2] < 25.85)]]
gz = P[ins & (P[:, 2] >= 25.85)]
chk = {'boxesOutward': f'{sum(bw)}/{len(bw)}', 'verticesInsideBin011': int(ins.sum()), 'insideBin011Kind': {'wallBracketEnds': int((ins & (P[:, 2] < 25.85)).sum()), 'goosenecksOnRoof': int(len(gz))},
       'maxWallEmbedM': max(seat_depth_wall) if seat_depth_wall else 0, 'maxRoofEmbedM': round(max(surf_at(B11, p[0], p[1]) - p[2] for p in gz), 4) if len(gz) else 0,
       'verticesBelowDeckTop': int(below.sum()), 'maxDeckEmbedM': round(float(-2.05 - P[below, 2].min()), 4) if below.any() else 0,
       'minGapCageToEaveLipM': None}
# cage/stile clearance to the eave lip face (apothem 9.756 m) between z 25.85 and 26.05 for non-gooseneck parts
lip = [max(float(np.dot(p[:2] - [70, -90], n)) for n in NK) - 10.1 * math.cos(math.radians(15)) for p in P if 25.8 <= p[2] <= 26.1 and not inside_bin(p)]
chk['minGapCageToEaveLipM'] = round(min(lip), 4) if lip else None
# ---- route
roofTip = [surf_at(B11, 76.15, y) for y in (-87.85, -86.15)]
top = np.mean(T['topAnchors']['goosenecksXY'], axis=0); foot = np.mean(T['bottomAnchors']['footPlatesXY'], axis=0)
path = [('berth south edge (pad z -1.65)', [66.0, -60.0, -1.65]), ('deck 008 after the 0.40 m step', [66.0, -60.6, -2.05]), ('between bins 011 / 012', [85.0, -78.0, -2.05]),
        ('ladder foot (deck 008)', [foot[0] + 0.6 * math.cos(math.radians(-15)), foot[1] + 0.6 * math.sin(math.radians(-15)), -2.05]),
        ('ladder top / eave', [T['wallFacePointXY'][0], T['wallFacePointXY'][1], 26.05]), ('roof inside the goosenecks', [top[0], top[1], T['topAnchors']['roofZUnderGooseneck'][0]]),
        ('bridge ramp tip (roof)', [76.15, -87.0, surf_at(B11, 76.15, -87.0)]), ('bridge deck', [77.0, -87.0, 27.25])]
leg = []
for (a, p), (b, q) in zip(path[:-1], path[1:]):
    leg.append({'from': a, 'to': b, 'planM': round(float(np.hypot(q[0] - p[0], q[1] - p[1])), 2), 'riseM': round(q[2] - p[2], 3)})
# clearance of the walk between the bins from the leg columns (az +-45, +-135, r 9.96..11.54) of 011 / 012
def seg_dist(c, a, b):
    a, b, c = map(np.asarray, (a, b, c)); t = np.clip(np.dot(c - a, b - a) / np.dot(b - a, b - a), 0, 1); return float(np.linalg.norm(a + t * (b - a) - c))
legs = [np.array([cx, -90]) + 11.54 * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) for cx in (70, 100) for a in (45, -45, 135, -135)]
walkClear = round(min(seg_dist(L, path[k][1][:2], path[k + 1][1][:2]) for L in legs for k in (1, 2)), 2)
# visibility in the berth-wide photo (idmap of the installed state + bridge)
ID = M['id']; HP = M['hit']; names = list(M['names']); E = M['eye']; F_, R_, U_, fpx = M['fwd'], M['right'], M['up'], float(M['fpx'])
HUD = np.zeros(ID.shape, bool); HUD[:52, :] = True; HUD[612:695, 412:868] = True
def visible(p, tol=0.35):
    d = np.asarray(p) - E; z = float(np.dot(d, F_))
    if z <= 0: return 'behind'
    x, y = 640 + fpx * np.dot(d, R_) / z, 360 - fpx * np.dot(d, U_) / z
    if not (0 <= x < 1280 and 0 <= y < 720): return 'out of frame'
    xi, yi = int(x), int(y)
    if HUD[yi, xi]: return 'under HUD'
    return 'visible' if np.linalg.norm(HP[yi, xi] - p) < tol else 'hidden by ' + names[ID[yi, xi]]
samp = {}
for k in range(len(path) - 1):
    p, q = np.array(path[k][1]), np.array(path[k + 1][1]); st = [visible(p + (q - p) * t + [0, 0, 0.02]) for t in np.linspace(0, 1, 21)]
    samp[f'{path[k][0]} -> {path[k + 1][0]}'] = {s: st.count(s) for s in sorted(set(st))}
route = {'start': 'berth pad (MAIN665 berth; site z -1.65) -> deck belt_mine/008 (top z -2.05) -> bin belt_mine/011 wall -> roof of 011 -> MAIN641 bridge belt_mine/bridge637',
         'existingBreak': 'no stair, ladder or platform reaches the 011 / 012 roofs from deck 008 in the installed rows: walls rise sheer from z 3.05 to the eave at 26.05 (28.1 m above the deck); the bridge ramps end on the roofs only',
         'pieceIds': {'berth': 'berth pad (site.npz key berth)', 'deck': 'belt_mine/008 SM_W04_Mine_DeckSouth', 'bins': 'belt_mine/011 (x 70) and belt_mine/012 (x 100), y -90, SM_W04_Mine_OreBin (OreBin611 visual)', 'bridge': 'belt_mine/bridge637 SM_OreBinAccessBridgeEnds'},
         'path': [{'label': a, 'siteM': [round(v, 3) for v in p]} for a, p in path], 'legs': leg, 'walkClearOfBinLegsM': walkClear,
         'bridgeBoarding': {'rampTipX': 76.15, 'roofZAtTip': [round(z, 3) for z in roofTip], 'bridgeDeckZ': 27.25, 'riseM': [round(27.25 - z, 3) for z in roofTip], 'rampRunM': 0.85, 'clearWidthM': 1.53, 'railHeightM': 1.10},
         'berthWideVisibility': samp, 'ladderVisibleZ': T['screen']['visibleZ'], 'ladderChecks': chk}
json.dump(route, open(os.path.join(OUT, 'route.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
T.pop('outwardWindingShare', None); T['checks'] = chk; json.dump(T, open(TJ, 'w'), indent=1)
# ---- plan figure (site metres, +X right, +Y up), window x 40..125, y -110..-50
W, H = 900, 660; sc = 10.0; ox, oy = 40.0, -50.0
pt = lambda x, y: (40 + (x - ox) * sc, 30 + (oy - y) * sc)
im = Image.new('RGB', (W, H), (247, 247, 244)); d = ImageDraw.Draw(im); F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13)
d.rectangle([pt(40, -50), pt(125, -110)], fill=(222, 222, 216)); d.rectangle([pt(40, -50), pt(70, -60)], fill=(196, 206, 214))
d.text(pt(41, -51.2), '泊位坪 berth z −1.65', fill=(40, 60, 80), font=FS); d.text(pt(96, -104), '甲板 belt_mine/008 z −2.05', fill=(60, 60, 60), font=FS)
d.line([pt(40, -60), pt(70, -60)], fill=(40, 60, 80), width=2); d.text(pt(52, -60.4), '0.40 m 台阶', fill=(40, 60, 80), font=FS)
for cx, lab in ((40, '010'), (70, '011'), (100, '012')):
    poly = [pt(cx + 10 * math.cos(math.radians(30 * k)), -90 + 10 * math.sin(math.radians(30 * k))) for k in range(12)]; d.polygon(poly, fill=(228, 196, 110), outline=(150, 120, 50))
    d.text(pt(cx - 4, -88.5), 'belt_mine/' + lab, fill=(80, 60, 20), font=FS)
    for a in (45, -45, 135, -135):
        lc = [cx + 10.75 * math.cos(math.radians(a)), -90 + 10.75 * math.sin(math.radians(a))]; d.rectangle([pt(lc[0] - .8, lc[1] + .8), pt(lc[0] + .8, lc[1] - .8)], fill=(170, 140, 60))
d.rectangle([pt(76.15, -86.0), pt(93.85, -88.0)], fill=(150, 156, 158), outline=(60, 60, 60)); d.text(pt(81, -84.6), '检修桥 bridge637 桥面 z 27.25', fill=(30, 30, 30), font=FS)
for q in LA.reshape(-1, 3)[:, :2]: d.point(pt(*q), fill=(200, 30, 30))
xy = [pt(p[1][0], p[1][1]) for p in path]; d.line(xy[:4], fill=(200, 30, 30), width=3); d.line(xy[4:7], fill=(200, 30, 30), width=3)
for (lab, p), q in zip(path, xy): d.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], fill=(200, 30, 30))
lb = np.array(LA.reshape(-1, 3)[:, :2]); c_ = lb.mean(0); d.ellipse([pt(*c_)[0] - 9, pt(*c_)[1] - 9, pt(*c_)[0] + 9, pt(*c_)[1] + 9], outline=(200, 30, 30), width=2)
d.text((xy[3][0] + 6, xy[3][1] + 62), '爬梯脚 (%.2f, %.2f, −2.05)\n笼梯沿 011 仓壁升 28.1 m' % tuple(path[3][1][:2]), fill=(170, 20, 20), font=F)
d.text((xy[5][0] - 250, xy[5][1] + 34), '梯顶翻檐上仓顶 z 26.05→26.24', fill=(170, 20, 20), font=F)
d.text((xy[6][0] - 255, xy[6][1] - 64), '上桥点 x 76.15：坡道 0.85 m，\n升 %.2f m 到桥面 27.25，净宽 1.53 m' % (27.25 - roofTip[0]), fill=(170, 20, 20), font=F)
for gx in range(40, 126, 10): d.text((pt(gx, -110)[0] - 8, pt(gx, -110)[1] + 4), str(gx), fill=(90, 90, 90), font=FS)
for gy in range(-110, -49, 10): d.text((4, pt(40, gy)[1] - 8), str(gy), fill=(90, 90, 90), font=FS)
d.text((40, 4), '平面（站点 m，+X 向右，+Y 向上；相机在右下方 (109.8, −109.8)）', fill=(20, 20, 20), font=F)
im.save(os.path.join(OUT, 'route-plan.png')); print('ROUTE_OK', json.dumps(chk), walkClear, [l['planM'] for l in leg], json.dumps(samp, ensure_ascii=False))
