# MAIN640 石脊矿港地面标线样段（Claude）：01 / 03 相邻装卸位 + 8 m 共用车道 + 车道到 +y 护栏的支路，一件独立显示网格。
# Template = installed source SM_AGP005B_PadMarkings.fbx (SourceData/SurfacePorts162/AGP005B/fbx): same FBX header, axes, unit (UnitScaleFactor 100),
# model / material nodes and slot order (0 MI_AGP005B_PaintYellow, 1 MI_AGP005B_PaintWhite, 2 MI_AGP005B_LampAmber); only the geometry arrays and the
# names change. Conventions copied from the template: FBX raw metres = (UE.X, -UE.Y, UE.Z) in the mine_surface root frame; flat polygons CCW seen
# from +z (normal +z), smoothing 0, vertex colour 1 (full paint weight), UV0 = (15 - raw.y / 4, 17.5 + raw.x / 4) (the 4 m slab mapping).
# The existing 02 box, its strip and all existing markings are not touched (separate mesh, nothing drawn over them).
# Usage: python b1_build.py <out dir>
import os, sys, json, math, hashlib, numpy as np
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
OUT = sys.argv[1]; SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\SourceData\SurfacePorts162\AGP005B\fbx\SM_AGP005B_PadMarkings.fbx'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); ar = lambda nd: K.value(nd.props[0])
NAME = 'SM_AGP005B_YardMarkings640'; Z = -1.649                                                  # 1 mm above the existing markings (-1.650)
Y, W, A = 0, 1, 2                                                                                # slots
# ---------------------------------------------------------------- layout, UE metres in the mine_surface root (x = ship nose, y = boarding / cargo side)
BOX02 = (-13.73, 11.98, -7.72, 7.72); CX = (BOX02[0] + BOX02[1]) / 2; HL = (BOX02[1] - BOX02[0]) / 2; PITCH = 42.0
BAYS = {'01': CX - PITCH, '03': CX + PITCH}
LANE = (-57.0, 56.0, 29.6, 37.6); SPUR = (-4.0, 4.0, 37.6, 58.3)
LW = 0.30; BW = 0.40; SW = 0.20                                                                  # lane edge, bay outline, strip border widths (m)
P = {'polys': [], 'mat': [], 'what': []}
def poly(pts_ue, m, what):
    q = [(x, -y) for x, y in pts_ue]                                                             # -> raw (x, -y)
    a = sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))
    if a < 0: q = q[::-1]
    P['polys'].append(q); P['mat'].append(m); P['what'].append(what)
def rect(x0, x1, y0, y1, m, what): poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], m, what)
def frame(x0, x1, y0, y1, w, m, what, gaps_top=()):
    rect(x0, x1, y0, y0 + w, m, what); rect(x0, x0 + w, y0 + w, y1 - w, m, what); rect(x1 - w, x1, y0 + w, y1 - w, m, what)
    xs = [x0] + [g for gp in sorted(gaps_top) for g in gp] + [x1]
    for i in range(0, len(xs), 2): rect(xs[i], xs[i + 1], y1 - w, y1, m, what)
# seven-segment digits, stroke s, height h, width wd, "up" = +y in UE (read from the open -y side looking towards the lane)
SEG = {'0': 'abcdef', '1': 'bc', '3': 'abcdg'}
# NB the glyphs are drawn mirrored in x so that they read correctly from the -y side looking +y in UE (UE is left-handed: +x is on the viewer's left)
def number(txt, cx, cy):
    wd, gap = 2.4, 0.8; tot = 2 * wd + gap
    for i, ch in enumerate(txt):
        x0 = cx + tot / 2 - (i + 1) * wd - i * gap                                               # first digit on the viewer's left = larger x
        segs = SEG[ch]; ymid = cy - 2.0
        # mirror each glyph about its own centre in x
        for k in segs:
            yb, ym, yt, s = ymid, ymid + 2.0, ymid + 4.0, 0.45
            lo = lambda vs: s if any(v in segs for v in vs) else 0.0; hi = lambda vs: wd - s if any(v in segs for v in vs) else wd     # horizontals stop at the verticals (no overlap)
            r = {'a': (lo('b'), hi('f'), yt - s, yt), 'g': (lo('bc'), hi('fe'), ym - s / 2, ym + s / 2), 'd': (lo('c'), hi('e'), yb, yb + s), 'f': (wd - s, wd, ym, yt), 'b': (0, s, ym, yt), 'e': (wd - s, wd, yb, ym), 'c': (0, s, yb, ym)}[k]
            rect(x0 + r[0], x0 + r[1], r[2], r[3], W, 'bay number %s' % txt)
for k, c in BAYS.items():
    x0, x1 = c - HL, c + HL
    frame(x0, x1, BOX02[2], BOX02[3], BW, W, 'bay %s outline' % k)
    number(k, c, 0.0)
    sx = c + (0.0 - CX)                                                                          # strip centre: same offset from the box centre as the 02 strip (x 0)
    rect(sx - 1.6, sx - 1.6 + SW, BOX02[3], LANE[2] - 0.1, W, 'bay %s strip' % k); rect(sx + 1.6 - SW, sx + 1.6, BOX02[3], LANE[2] - 0.1, W, 'bay %s strip' % k)
# lane: near edge (y 29.7) with openings at the three strips, far edge with the spur opening, yellow dashed centre line, direction arrows
mouths = sorted([(sx - 1.6, sx + 1.6) for sx in (BAYS['01'] - CX, 0.0, BAYS['03'] - CX)])
xs = [LANE[0]] + [v for m_ in mouths for v in m_] + [LANE[1]]
for i in range(0, len(xs), 2): rect(xs[i], xs[i + 1], LANE[2] + 0.1, LANE[2] + 0.1 + LW, W, 'lane edge')
rect(LANE[0], SPUR[0], LANE[3] - LW, LANE[3], W, 'lane edge'); rect(SPUR[1], LANE[1], LANE[3] - LW, LANE[3], W, 'lane edge')
rect(LANE[0], LANE[0] + LW, LANE[2] + 0.1 + LW, LANE[3] - LW, W, 'lane end'); rect(LANE[1] - LW, LANE[1], LANE[2] + 0.1 + LW, LANE[3] - LW, W, 'lane end')
yc = (LANE[2] + LANE[3]) / 2
x = LANE[0] + 1.0
while x + 2.0 <= LANE[1] - 1.0:
    if not (SPUR[0] - 0.5 < x + 1.0 < SPUR[1] + 0.5): rect(x, x + 2.0, yc - 0.075, yc + 0.075, Y, 'lane centre dash')
    x += 4.0
# spur to the +y fence (ends 0.2 m short of the existing yellow perimeter line at y 58.5)
rect(SPUR[0], SPUR[0] + LW, LANE[3], SPUR[3], W, 'spur edge'); rect(SPUR[1] - LW, SPUR[1], LANE[3], SPUR[3], W, 'spur edge')
y = LANE[3] + 1.0
while y + 2.0 <= SPUR[3] - 0.5: rect(-0.075, 0.075, y, y + 2.0, Y, 'spur centre dash'); y += 4.0
def arrow(cx, cy, dirx, diry, what, L=3.0, sh=0.35, hw=1.4, hl=1.2):
    ux, uy = dirx, diry; vx, vy = -uy, ux; tail = (cx - ux * L / 2, cy - uy * L / 2); neck = (cx + ux * (L / 2 - hl), cy + uy * (L / 2 - hl)); tip = (cx + ux * L / 2, cy + uy * L / 2)
    poly([(tail[0] + vx * sh / 2, tail[1] + vy * sh / 2), (neck[0] + vx * sh / 2, neck[1] + vy * sh / 2), (neck[0] - vx * sh / 2, neck[1] - vy * sh / 2), (tail[0] - vx * sh / 2, tail[1] - vy * sh / 2)], W, what)
    poly([(neck[0] + vx * hw / 2, neck[1] + vy * hw / 2), (tip[0], tip[1]), (neck[0] - vx * hw / 2, neck[1] - vy * hw / 2)], W, what)
# traffic: vehicles come in from the fence by the spur's -x half and go out by its +x half; in the lane the far (+y) half runs towards the spur
# (out) and the near half runs away from it (in, towards the bays)
for ax in (-48.0, -30.0, -12.0, 14.0, 30.0, 48.0):
    toward = 1.0 if ax < 0 else -1.0
    arrow(ax, yc + 2.0, toward, 0.0, 'lane arrow out'); arrow(ax, yc - 2.0, -toward, 0.0, 'lane arrow in')
for ay in (44.0, 52.0): arrow(-2.0, ay, 0.0, -1.0, 'spur arrow in'); arrow(2.0, ay, 0.0, 1.0, 'spur arrow out')
# amber lamp studs on the lane edges every 8 m (12-gon r 0.12 m like the installed box studs)
def stud(cx, cy, r=0.12): poly([(cx + r * math.cos(2 * math.pi * i / 12), cy + r * math.sin(2 * math.pi * i / 12)) for i in range(12)], A, 'lane lamp stud')
for sx_ in np.arange(LANE[0] + 4.0, LANE[1] - 3.0, 8.0):
    if not any(m_[0] - 0.5 < sx_ < m_[1] + 0.5 for m_ in mouths): stud(sx_, LANE[2] - 0.25)
    if not (SPUR[0] - 0.5 < sx_ < SPUR[1] + 0.5): stud(sx_, LANE[3] + 0.25)
# ---------------------------------------------------------------- arrays
verts = []; vid = {}; PVI = []; UVv = []; PE = []
def vi(p):
    k = (round(p[0], 4), round(p[1], 4))
    if k not in vid: vid[k] = len(verts); verts.append((k[0], k[1], Z))
    return vid[k]
for q in P['polys']:
    ids = [vi(p) for p in q]; PVI += ids[:-1] + [-ids[-1] - 1]; UVv += [(15.0 - verts[i][1] / 4.0, 17.5 + verts[i][0] / 4.0) for i in ids]
V = np.array(verts, float); NPV = len(PVI); NPOLY = len(P['polys'])
# Edges: index (into PolygonVertexIndex) of the first polygon-vertex starting each unique undirected edge
seen = {}; edges = []; o = 0
for q in P['polys']:
    ids = [vid[(round(p[0], 4), round(p[1], 4))] for p in q]
    for i in range(len(ids)):
        e = tuple(sorted((ids[i], ids[(i + 1) % len(ids)])))
        if e not in seen: seen[e] = o + i; edges.append(o + i)
    o += len(ids)
d = K.read(SRC); objs = [t for t in d['top'] if t.name == 'Objects'][0]; g = [x for x in objs.kids if x.name == 'Geometry'][0]; mdl = [x for x in objs.kids if x.name == 'Model'][0]
def setp(node, name, val): node.one(name).props[0] = val
setp(g, 'Vertices', K.array('d', V.ravel())); setp(g, 'PolygonVertexIndex', K.array('i', np.array(PVI))); setp(g, 'Edges', K.array('i', np.array(edges)))
L = g.one('LayerElementSmoothing'); setp(L, 'Smoothing', K.array('i', np.zeros(NPOLY, int)))
L = g.one('LayerElementNormal'); setp(L, 'Normals', K.array('d', np.array([0.0, 0.0, 1.0]))); setp(L, 'NormalsIndex', K.array('i', np.zeros(NPV, int)))
L = g.one('LayerElementColor'); setp(L, 'Colors', K.array('d', np.array([1.0, 1.0, 1.0, 1.0]))); setp(L, 'ColorIndex', K.array('i', np.zeros(NPV, int)))
L = g.one('LayerElementUV'); setp(L, 'UV', K.array('d', np.array(UVv).ravel())); setp(L, 'UVIndex', K.array('i', np.arange(NPV)))
L = g.one('LayerElementMaterial'); setp(L, 'Materials', K.array('i', np.array(P['mat'])))
old = 'SM_AGP005B_PadMarkings'.encode()
g.props[1] = K.string(K.value(g.props[1]).replace(old + b'.001', NAME.encode()).replace(old, NAME.encode())); mdl.props[1] = K.string(K.value(mdl.props[1]).replace(old, NAME.encode()))
os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
FB = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(FB, 'wb').write(K.write_bytes(d))
cnt = {}; [cnt.__setitem__(w.split(' ')[0] + ' ' + w.split(' ')[1] if w.startswith('bay') else w, cnt.get(w.split(' ')[0] + ' ' + w.split(' ')[1] if w.startswith('bay') else w, 0) + 1) for w in P['what']]
tris = sum(len(q) - 2 for q in P['polys'])
REP = {'task': 'MAIN640', 'template': {'path': 'Starship-Unreal-Lab/SourceData/SurfacePorts162/AGP005B/fbx/SM_AGP005B_PadMarkings.fbx', 'sha256': sha(SRC)}, 'fbx': {'name': NAME, 'sha256': sha(FB), 'polygons': NPOLY, 'triangles': tris, 'vertices': len(V)},
       'slots': ['MI_AGP005B_PaintYellow', 'MI_AGP005B_PaintWhite', 'MI_AGP005B_LampAmber'], 'bySlotPolygons': {s: int((np.array(P['mat']) == i).sum()) for i, s in enumerate(['PaintYellow', 'PaintWhite', 'LampAmber'])},
       'frame': 'FBX raw metres = (UE.X, -UE.Y, UE.Z) in the mine_surface root (as every AGP005B piece); UnitScaleFactor 100 from the template', 'zM': Z,
       'layoutUeM': {'box02Measured': BOX02, 'bayCentresX': BAYS, 'bayHalfLength': HL, 'lane': LANE, 'spur': SPUR, 'lineWidths': {'laneEdge': LW, 'bayOutline': BW, 'stripBorder': SW, 'centreDash': 0.15}},
       'elements': cnt, 'polys': [{'what': w, 'mat': int(m), 'rawXY': np.round(q, 4).tolist()} for w, m, q in zip(P['what'], P['mat'], P['polys'])]}
json.dump(REP, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('BUILD', NAME, REP['fbx']['sha256'][:12], 'polys', NPOLY, 'tris', tris, 'verts', len(V), REP['bySlotPolygons'], cnt)
