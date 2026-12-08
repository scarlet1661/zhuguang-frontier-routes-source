# ART-WORLD-14 candidate-connections-p0 (Claude, MAIN571 backup): from the measured table (b4_gaps.py) to ONE recommended connection plan - no mesh.
#   1. edge profiles: every 1 m along DeckNorth's north and west edges (top and underside lines) the exact point-to-surface distance to RockMain / RockB / RockC /
#      the cut face; contiguous stretches within 6 m are the only places a short rock-side bearing can close a real gap
#   2. the cut face to mother-rock distances (is the existing bench itself seated on rock?)
#   3. the recommended pieces with endpoint triangles, span, clearance along the path (sampled every 0.5 m against every installed triangle except the two
#      decks it joins, and against the original approach / pad keep-clear boxes), reusable installed structure and the minimum missing set
#   4. a plan + section diagram (author diagram, not a player image)
# Usage: python b4_plan.py <m1 dir> <gaps dir> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import b4_gaps as G
M1, GD, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); SCN, ROWS, GEO = G.load(M1); GAPS = json.load(open(os.path.join(GD, 'gaps.json'), encoding='utf-8'))
ROCKS = {'belt_mine/007': 'RockMain', 'belt_mine/006': 'RockB', 'belt_mine/005': 'RockC', 'belt_mine/004': 'CutFace'}
def surf_dist(P, T):
    best = np.full(len(P), np.inf); bp = np.zeros((len(P), 3)); bt = np.zeros(len(P), int)
    for k in range(len(T)):
        Q = G.pt_tri(P, np.repeat(T[k][None], len(P), 0)); d = np.linalg.norm(Q - P, axis=1); m = d < best; best[m] = d[m]; bp[m] = Q[m]; bt[m] = k
    return best, bp, bt
DN = GEO['belt_mine/009']; lo, hi = DN.reshape(-1, 3).min(0), DN.reshape(-1, 3).max(0)
EDGES = {'north edge (y = %.0f)' % hi[1]: lambda s, z: np.stack([np.full_like(s, 0) + s, np.full_like(s, hi[1]), np.full_like(s, z)], 1),
         'west edge (x = %.0f)' % lo[0]: lambda s, z: np.stack([np.full_like(s, lo[0]), s, np.full_like(s, z)], 1)}
RANGE = {'north': np.arange(lo[0], hi[0] + 1, 100.0), 'west': np.arange(lo[1], hi[1] + 1, 100.0)}
profiles = {}
for en, fn in EDGES.items():
    s = RANGE[en.split()[0]]
    for zn, z in (('top', hi[2]), ('underside', lo[2])):
        P = fn(s, z); rec = {}
        for rid, rn in ROCKS.items():
            d, q, t = surf_dist(P, GEO[rid]); near = d <= 600.0; runs = []; i = 0
            while i < len(s):
                if near[i]:
                    j = i
                    while j + 1 < len(s) and near[j + 1]: j += 1
                    k = i + int(np.argmin(d[i:j + 1])); runs.append({'fromCm': float(s[i]), 'toCm': float(s[j]), 'lengthM': round((s[j] - s[i]) / 100.0 + 1, 1), 'minGapCm': round(float(d[k]), 1), 'atDeckUeCm': P[k].round(1).tolist(), 'onRockUeCm': q[k].round(1).tolist(), 'rockTriangle': int(t[k])}); i = j + 1
                else: i += 1
            rec[rn] = {'minGapCm': round(float(d.min()), 1), 'stretchesWithin6m': runs}
        profiles['%s / %s line (z = %.0f)' % (en, zn, z)] = rec
cut = {}
for rid in ('belt_mine/007', 'belt_mine/006'):
    d, ia, ib, pa, pb = G.mesh_dist(GEO['belt_mine/004'], GEO[rid]); cut[ROCKS[rid]] = {'gapCm': round(d, 2), 'cutFacePointUeCm': np.round(pa, 1).tolist(), 'rockPointUeCm': np.round(pb, 1).tolist()}
PROT = G.PROT; BOX = {k: (np.array(v['min'], float), np.array(v['max'], float)) for k, v in PROT['originalKeepClearCm'].items()}
def clearance(p, q, exclude):
    t = np.linspace(0, 1, max(2, int(np.linalg.norm(q - p) / 50) + 1)); P = p + (q - p) * t[:, None]; best = (np.inf, None)
    for iid, T in GEO.items():
        if iid in exclude: continue
        d, _, _ = surf_dist(P, T); k = int(np.argmin(d))
        if d[k] < best[0]: best = (float(d[k]), iid)
    inbox = [k for k, (a, b) in BOX.items() if np.any(np.all((P >= a) & (P <= b), axis=1))]
    return {'nearestOtherInstalledCm': round(best[0], 1), 'nearestRow': best[1], 'insideKeepClearBoxes': inbox}
def row(dn, tid): return [r for r in GAPS['decks'][dn]['contacts'] if r['target'] == tid][0]
nm, nb = row('DeckNorth', 'belt_mine/007'), row('DeckNorth', 'belt_mine/006'); sn = row('DeckSouth', 'belt_mine/009')
props = []
CUTX = GEO['belt_mine/004'].reshape(-1, 3)[:, 0].min()                                                       # the cut face already bridges deck -> RockMain over its own x span
st = profiles[[k for k in profiles if k.startswith('north edge') and 'underside' in k][0]]['RockMain']['stretchesWithin6m'][0]; sx = np.arange(st['fromCm'], CUTX + 1, 50.0)
best = None
for z in (lo[2], hi[2]):
    P = np.stack([sx, np.full_like(sx, hi[1]), np.full_like(sx, z)], 1); dd, qq, tt = surf_dist(P, GEO['belt_mine/007']); k = int(np.argmin(dd))
    if best is None or dd[k] < best[0]: best = (float(dd[k]), P[k], qq[k], int(tt[k]))
dt = [int(i) for i in np.argsort([np.linalg.norm(G.pt_tri(best[1][None], DN[i][None])[0] - best[1]) for i in range(len(DN))])[:1]][0]
props.append({'id': 'N1', 'what': 'DeckNorth north edge west of the cut face -> RockMain: one short rock-side bearing; over the cut face span (x >= %.0f) the deck already sits on the bench, which touches RockMain' % CUTX,
              'endpoints': {'deck': best[1].round(1).tolist(), 'rock': best[2].round(1).tolist()}, 'triangles': {'deck': {'index': dt, 'verticesUeCm': np.round(DN[dt], 2).tolist()}, 'rock': {'index': best[3], 'verticesUeCm': np.round(GEO['belt_mine/007'][best[3]], 2).tolist()}},
              'spanCm': round(best[0], 1), 'stretchXcm': [st['fromCm'], float(CUTX)], 'clearance': clearance(best[1], best[2], {'belt_mine/009', 'belt_mine/007'})})
props.append({'id': 'N2', 'what': 'DeckNorth north-west corner -> RockB: one corner bearing (AABB said 0 cm, the surfaces are 4.2 m apart)', 'endpoints': {'deck': nb['deckPointUeCm'], 'rock': nb['targetPointUeCm']},
              'triangles': {'deck': nb['deckTriangle'], 'rock': nb['targetTriangle']}, 'spanCm': nb['gapCm'], 'clearance': clearance(np.array(nb['deckPointUeCm']), np.array(nb['targetPointUeCm']), {'belt_mine/009', 'belt_mine/006'})})
GZ = -700.0; XS = (-8000.0, 8000.0); s_lo = GAPS['decks']['DeckSouth']['boundsUeCm']; n_lo = GAPS['decks']['DeckNorth']['boundsUeCm']
for i, x in enumerate(XS):
    p = np.array([x, s_lo[1][1], GZ]); q = np.array([x, n_lo[0][1], GZ])
    props.append({'id': 'S1%s' % 'ab'[i], 'what': 'DeckSouth north edge -> DeckNorth south edge: under-slung girder line below the original approach box (z max %.0f < approach min %.0f), hung from both deck undersides' % (GZ, BOX['approach'][0][2]),
                  'endpoints': {'deckSouthUnderside': [x, s_lo[1][1], s_lo[0][2]], 'deckNorthUnderside': [x, n_lo[0][1], n_lo[0][2]], 'girderLine': [p.tolist(), q.tolist()]}, 'spanCm': float(np.linalg.norm(q - p)), 'hangerCm': float(s_lo[0][2] - GZ),
                  'clearance': clearance(p, q, {'belt_mine/008', 'belt_mine/009'})})
reuse = []
for iid in ('belt_mine/reuse01', 'belt_mine/001'):
    b = np.array([GEO[iid].reshape(-1, 3).min(0), GEO[iid].reshape(-1, 3).max(0)]); reuse.append({'row': iid, 'asset': ROWS[iid]['asset'], 'extentM': ((b[1] - b[0]) / 100).round(1).tolist(), 'triangles': len(GEO[iid])})
plan = {'schema': 'b4-plan/1', 'gapsSource': 'gaps.json (exact triangle pairs)', 'edgeProfiles': profiles, 'cutFaceToMotherRock': cut, 'proposals': props,
        'reusableInstalledStructure': {'candidates': reuse, 'note': 'ServiceTrusses (installed WORLD-02 reuse unit) is the only installed long truss: two instances could stand in for the two S1 girder lines (107 m vs 120 m span) if its look fits under the pad - engineering / art decision; the conveyor gallery is a sloped 29 m section with machinery, not a clean girder'},
        'minimumMissing': {'pieces': [{'piece': 'S1 girder line', 'count': 2, 'size': '120 m span, depth <= 3 m, top <= z %.0f cm' % (GZ + 150), 'reuseOption': 'belt_mine/reuse01 ServiceTrusses x 2 (107 m) + 2 x ~7 m end pieces'},
                                      {'piece': 'S1 hanger bracket', 'count': 4, 'size': '%.1f m drop from each deck underside to the girder' % ((s_lo[0][2] - GZ) / 100.0)},
                                      {'piece': 'N1 rock-side bearing', 'count': 1, 'size': '%.2f m, on the %.0f m of north edge west of the cut face' % (props[0]['spanCm'] / 100.0, (props[0]['stretchXcm'][1] - props[0]['stretchXcm'][0]) / 100.0)},
                                      {'piece': 'N2 corner bearing', 'count': 1, 'size': '%.2f m' % (nb['gapCm'] / 100.0)}]},
        'notes': ['DeckSouth touches no rock: its only contacts are the three ore bins and the storage-yard unit standing on it; the nearest rock is RockB at %.1f m, so a rock anchor of its own is not a short piece' % (row('DeckSouth', 'belt_mine/006')['gapCm'] / 100.0),
                  'DeckNorth is already seated: the cut face pierces the deck (0 cm) and touches RockMain (0 cm) over x %.0f..%.0f m; the residual gaps are west of the bench - RockMain %.1f m (N1) and RockB %.1f m at the north-west corner (N2)' % (CUTX / 100, GEO['belt_mine/004'].reshape(-1, 3)[:, 0].max() / 100, props[0]['spanCm'] / 100, nb['gapCm'] / 100),
                  'the installed boulder belt_mine/015 pierces DeckNorth (found by the exact test) - an existing intersection, reported, not moved',
                  'clearances are against installed triangles and the original keep-clear boxes only; the vessel / rover sweep and collision policy are engineering-owned']}
json.dump(plan, open(os.path.join(OUT, 'connections.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for p in props: print(p['id'], round(p['spanCm']), p['clearance'])
print('cut', cut)
for k, v in profiles.items(): print(k, {r: (x['minGapCm'], [(s['fromCm'], s['toCm'], s['minGapCm']) for s in x['stretchesWithin6m']]) for r, x in v.items()})
# ------------------------------------------------------------------ diagram (each panel on its own canvas, so nothing spills over)
F = lambda n: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', n); BG = (18, 22, 28); img = Image.new('RGB', (2420, 1330), BG); D = ImageDraw.Draw(img)
D.text((40, 20), 'MAIN571 备用 · 平台与母岩 / 承托的实测接点与推荐连接（俯视 + 剖面，单位 m）', font=F(30), fill=(225, 230, 238))
def canvas(w, h, xr, yr):
    im = Image.new('RGB', (w, h), BG); d = ImageDraw.Draw(im); s = min(w / (xr[1] - xr[0]), h / (yr[1] - yr[0])); P = lambda a, b: ((a - xr[0]) * s, h - (b - yr[0]) * s); return im, d, P, s
ROCKC, DECKC, OTHC = (200, 185, 165), (140, 190, 255), (150, 152, 158)
im1, d1, P1, s1 = canvas(1200, 1120, (-200, 200), (-170, 310))
for k, (a, b) in BOX.items(): d1.rectangle([P1(a[0] / 100, b[1] / 100), P1(b[0] / 100, a[1] / 100)], outline=(230, 190, 90), width=2)
for iid, T in GEO.items():
    col = (95, 88, 80) if iid in ROCKS else ((60, 82, 110) if iid in ('belt_mine/008', 'belt_mine/009') else (120, 122, 128))
    if iid == 'belt_mine/004': col = (150, 130, 105)
    if iid == 'belt_mine/015': col = (200, 90, 90)
    for t in T: d1.polygon([P1(p[0] / 100, p[1] / 100) for p in t], fill=col)
for nmk in ('DeckSouth', 'DeckNorth'):
    b = GAPS['decks'][nmk]['boundsUeCm']; d1.rectangle([P1(b[0][0] / 100, b[1][1] / 100), P1(b[1][0] / 100, b[0][1] / 100)], outline=DECKC, width=3)
OFF = {'N1': (10, -64), 'N2': (-120, -64), 'S1a': (10, -10), 'S1b': (10, -10)}
for p in props:
    if p['id'].startswith('S1'): a, b = p['endpoints']['girderLine']; col = (120, 230, 160)
    else: a, b = p['endpoints']['deck'], p['endpoints']['rock']; col = (255, 120, 220)
    pa, pb = P1(a[0] / 100, a[1] / 100), P1(b[0] / 100, b[1] / 100); d1.line([pa, pb], fill=col, width=6)
    for q in (pa, pb): d1.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], fill=col)
    m = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2); o = OFF[p['id']]; d1.text((m[0] + o[0], m[1] + o[1]), '%s %.2f m' % (p['id'], p['spanCm'] / 100), font=F(24), fill=col)
for txt, pos, col in (('DeckSouth 008', (-20, -72), DECKC), ('DeckNorth 009', (10, 72), DECKC), ('RockMain 007', (-60, 235), ROCKC), ('RockB 006', (-195, 205), ROCKC),
                      ('切岩面 004', (30, 150), (230, 205, 160)), ('浮石 015 穿入 DeckNorth（现状）', (40, 112), (235, 130, 130)), ('黄框 = 原进近 / 泊位保留盒', (-195, 40), (230, 190, 90))):
    d1.text(P1(*pos), txt, font=F(22), fill=col)
d1.line([(30, 1090), (30 + 50 * s1, 1090)], fill=(230, 230, 230), width=4); d1.text((40 + 50 * s1, 1074), '50 m', font=F(22), fill=(230, 230, 230))
XC = props[0]['endpoints']['deck'][0]; im2, d2, P2, s2 = canvas(1120, 520, (-170, 300), (-60, 52))
for iid, T in GEO.items():
    for t in T:                                                                                               # slice x = XC: triangle / plane intersection segments
        sd = t[:, 0] - XC; pts = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]; da, db = sd[i], sd[(i + 1) % 3]
            if (da <= 0 < db) or (db <= 0 < da): u = da / (da - db); pts.append(a + (b - a) * u)
        if len(pts) == 2: d2.line([P2(pts[0][1] / 100, pts[0][2] / 100), P2(pts[1][1] / 100, pts[1][2] / 100)], fill=ROCKC if iid in ROCKS else (DECKC if iid in ('belt_mine/008', 'belt_mine/009') else OTHC), width=2)
for k, (a, b) in BOX.items(): d2.rectangle([P2(a[1] / 100, b[2] / 100), P2(b[1] / 100, a[2] / 100)], outline=(230, 190, 90), width=2)
a, b = props[0]['endpoints']['deck'], props[0]['endpoints']['rock']; d2.line([P2(a[1] / 100, a[2] / 100), P2(b[1] / 100, b[2] / 100)], fill=(255, 120, 220), width=6)
gl = props[2]['endpoints']['girderLine']; d2.line([P2(gl[0][1] / 100, gl[0][2] / 100), P2(gl[1][1] / 100, gl[1][2] / 100)], fill=(120, 230, 160), width=6)
for q, txt in ((P2(-100, 2), 'DeckSouth'), (P2(70, 2), 'DeckNorth'), (P2(205, 40), 'RockMain 剖切'), (P2(-40, -10), 'S1 吊挂梁（投影）'), (P2(-60, 38), '原进近盒')): d2.text(q, txt, font=F(20), fill=(205, 210, 220))
d2.line([(20, 495), (20 + 20 * s2, 495)], fill=(230, 230, 230), width=4); d2.text((28 + 20 * s2, 480), '20 m', font=F(20), fill=(230, 230, 230))
img.paste(im1, (40, 90)); img.paste(im2, (1270, 90)); D.rectangle([40, 90, 1240, 1210], outline=(70, 80, 95)); D.rectangle([1270, 90, 2390, 610], outline=(70, 80, 95))
D.text((1280, 620), '剖面 x = %.1f m（Y 向右、Z 向上）：N1 处平台北缘与 RockMain；S1 梁在 x = ±80 m，这里只画投影。' % (XC / 100), font=F(21), fill=(200, 205, 215))
leg = ['实测（gaps.json，逐三角面精确距离）：DeckNorth 已经经切岩面坐在母岩上（平台与切岩面互插 0 cm，切岩面与 RockMain 相接 0 cm）。切岩面以西的残余间隙：RockMain %.2f m、RockB %.2f m；RockB 的包围盒间隙为 0，但实际面距 4 m 多，包围盒接近不等于连接。' % (props[0]['spanCm'] / 100, nb['gapCm'] / 100),
       'DeckSouth 不接触任何岩体，只承托三座矿仓和堆场单元；最近的母岩 RockB 在 %.0f m 外，单独做岩锚不是短件。现装浮石 015 穿入 DeckNorth（现状，未移动，仅报告）。' % (row('DeckSouth', 'belt_mine/006')['gapCm'] / 100.0),
       '推荐：N1 切岩面以西岩侧承托 %.2f m、N2 西北角承托 %.2f m；S1a / S1b 两条吊挂梁各跨 120 m，梁顶低于原进近盒底，把南平台接到已坐岩的北平台。可复用：现装 ServiceTrusses（107 m 桁架单元）两件 + 两段约 7 m 接长。本轮不做精模。' % (props[0]['spanCm'] / 100, nb['gapCm'] / 100),
       '沿途净空只对现装三角面和原保留盒核对（四条均不进保留盒；S1 离最近现装件 10.4 m 与 22.4 m）；船体 / 车辆扫掠与碰撞策略由工程定。']
y = 680; fnt = F(21)
for t in leg:
    line = ''
    for ch in t:
        if fnt.getlength(line + ch) > 1100: D.text((1280, y), line, font=fnt, fill=(195, 202, 214)); y += 30; line = ''
        line += ch
    D.text((1280, y), line, font=fnt, fill=(195, 202, 214)); y += 44
img.save(os.path.join(OUT, 'B4_connections.png')); print('PLAN done')
