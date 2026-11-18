# ART-WORLD-14 candidate-cavern-station-p0 (Claude, MAIN613): the rock as an implicit solid, site-local UE axes, METRES (+X = the ordinary
# approach side, +Y = north, origin = berth centre).   rock = hull and not void
#   hull   a faceted body: about 22 large fault planes fitted inside the engineering greybox box (872.8 x 706.95 x 526.8 m), bent by a slow 3D
#          noise, with four terrace steps taken out of it, one extra plane that shortens the north wing of the mouth, a chin fault under the apron
#          and an open groove along the fissure plane across both wings
#   void   the through cavern (arched section from the greybox table: half widths and roof height along X, leaning along the fissure towards
#          the mouth), the mouth alcove in front of the roof lip at x = 197 (the brow leans forward as it rises, the wing faces lean outward),
#          all of it only above the floor
#   floor  exact levels, no noise: flight floor -5.45 (pad base plinths end up 0.16 - 0.57 m in the rock, 0.45 m under the approach keep-clear
#          box), production benches -4.05 under the two decks (0.15 m into the deck undersides), level with the deck top (-2.05) north of the
#          north deck edge at y = 139, plus the low apron ramp of the engineering north drift
# The north drift (engineering cutter, west end of the north deck) is not part of the implicit solid; g1_build.py opens it in the north wall as
# explicit geometry. The earlier central blind adit was superseded by the engineering supplement of 2026-11-17 and is not built.
# Usage as a script: python g1_design.py <out dir>   -> section pictures of the implicit solid (design aid)
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); EV = os.path.join(LAB, 'Automation', 'Evidence'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); W14 = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-rock-station-main613.json'); CON = jl(CONP); gp = lambda rel: os.path.join(GAME, *rel.split('/'))
for s_ in CON['installedGeometry'] + CON['design']['sources'] + [CON['baselineMesh']]: assert sha(gp(s_['path'])) == s_['sha256'], s_['path']
SEED = 613; YC, ZC = 5.0, 40.0                                   # the tunnel axis runs along X through (y, z) = (YC, ZC); it stays in the void end to end
C0 = np.array([2.3, 21.6, -12.7]); SEMI = np.array([429.0, 315.0, 194.0])                         # centre of the greybox box; half sizes tuned so the meshed body comes out at the greybox dimensions
FLOOR = {'flight': -5.45, 'bench': -4.05, 'north': -2.05, 'riserY': 59.35, 'northY': 139.03}             # the north riser stands 1 - 5 cm clear of the deck edge at y = 139 (no shared plane with the deck side)
# the engineering north drift (RockStation613/north-drift-cutter-metres.obj): a sheared prism from the west end of the north deck to its working face
DRIFT = {'y': [138.5, 194.0], 'xWest': [-83.95, -122.8], 'floorZ': [-2.0625, -0.675], 'width': 29.0}
for _f, _h in (('north-drift-cutter-metres.obj', '20240fea8fa15e12126854bdd6acbc54186e9de6f8e783c583a436aaad6bb97a'), ('north-drift-apron-metres.obj', '68252b64b0aabb89bfb02e3aa7ddbaedf90c99f22a7200419e5201cb780cb478')): assert sha(os.path.join(EV, 'RockStation613', _f)) == _h, _f
def drift_frame(y): t = (np.asarray(y, float) - DRIFT['y'][0]) / (DRIFT['y'][1] - DRIFT['y'][0]); return DRIFT['xWest'][0] + t * (DRIFT['xWest'][1] - DRIFT['xWest'][0]), DRIFT['floorZ'][0] + t * (DRIFT['floorZ'][1] - DRIFT['floorZ'][0])
def drift_top(u): u = np.asarray(u, float); return np.minimum(np.minimum(22.0 + u, 28.0 + (u - 6.0) * 2.0 / 17.0), 30.0 - 1.5 * (u - 23.0))          # roof of the cutter section over u = metres from its west wall (walls 22 / 21 m, peak 30 m)
def in_drift(p):
    """inside the engineering cutter (the same six-sided section at every y)"""
    p = np.asarray(p, float); x0, z0 = drift_frame(p[..., 1]); u = p[..., 0] - x0; w = p[..., 2] - z0; return (p[..., 1] > DRIFT['y'][0]) & (p[..., 1] < DRIFT['y'][1]) & (u > 0) & (u < DRIFT['width']) & (w > 0) & (w < drift_top(u))
# ---------------------------------------------------------------- noise
_rng = np.random.default_rng(SEED); _T = _rng.random((4, 32, 32, 32))
def vn(p, period, ch=0):
    """smooth value noise in [0, 1], trilinear on a wrapped 32^3 table"""
    q = np.asarray(p) / period; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f); i0 = i & 31; i1 = (i + 1) & 31; T = _T[ch]
    x0, y0, z0 = i0[..., 0], i0[..., 1], i0[..., 2]; x1, y1, z1 = i1[..., 0], i1[..., 1], i1[..., 2]; fx, fy, fz = f[..., 0], f[..., 1], f[..., 2]
    return (((T[x0, y0, z0] * (1 - fx) + T[x1, y0, z0] * fx) * (1 - fy) + (T[x0, y1, z0] * (1 - fx) + T[x1, y1, z0] * fx) * fy) * (1 - fz) + ((T[x0, y0, z1] * (1 - fx) + T[x1, y0, z1] * fx) * (1 - fy) + (T[x0, y1, z1] * (1 - fx) + T[x1, y1, z1] * fx) * fy) * fz)
sstep = lambda a, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(a, float) - lo) / (hi - lo), 0.0, 1.0))
# ---------------------------------------------------------------- hull
QN = 1.45                                                        # facets are fitted to a boxier body than an ellipsoid: support = q-norm of (n * half size)
def SUP(n): return (np.abs(np.asarray(n) * SEMI) ** QN).sum(-1) ** (1.0 / QN)
def _planes():
    r = np.random.default_rng(SEED + 1); n = 18; k = np.arange(n) + 0.5; phi = np.arccos(1 - 2 * k / n); th = math.pi * (1 + 5 ** 0.5) * k; N = np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)
    N = N + r.normal(0, 0.16, N.shape); N /= np.linalg.norm(N, axis=1)[:, None]; H = SUP(N) * r.uniform(0.90, 1.0, n)
    extra = [((0.80, 0.60, 0.06), 0.80), ((0.93, -0.10, 0.36), 0.90), ((0.86, -0.20, -0.47), 0.86)]                       # shorter north wing; brow top; chin under the apron
    for d, f in extra: d = np.array(d) / np.linalg.norm(d); N = np.vstack([N, d]); H = np.append(H, float(SUP(d)) * f)
    return N, H
PN, PH = _planes()
def _unit(v): v = np.array(v, float); return v / np.linalg.norm(v)
def _sup(d, f): d = _unit(d); return d, float(SUP(d)) * f
# terraces along the body: a point is removed when it lies beyond every plane of a step (n . (p - C0) > h). The step planes are parallel to the
# tunnel axis, so their edges run along the mesh columns; a third plane ends each step part of the way along the body
WEDGES = [[_sup((0.0, 0.50, 0.87), 0.80), _sup((0.0, -0.26, 0.97), 0.42), ((1.0, 0.0, 0.0), -150.0)],      # top north shoulder, from x = -148 forward
          [_sup((0.0, -0.64, 0.77), 0.80), _sup((0.0, 0.34, 0.94), 0.36), ((-1.0, 0.0, 0.0), -170.0)],     # top south shoulder, back of x = 172
          [_sup((0.0, -0.77, -0.64), 0.80), _sup((0.0, -0.10, -0.99), 0.30), ((1.0, 0.0, 0.0), -60.0)],    # belly south
          [_sup((0.0, 0.94, 0.34), 0.83), _sup((0.0, 0.42, -0.91), 0.18), ((-1.0, 0.0, 0.0), -40.0)]]      # north flank, back half
WEDGES = [[(np.array(n, float) / np.linalg.norm(n), float(h)) for n, h in wd] for wd in WEDGES]
def hull(p):
    p = np.asarray(p, float); w = 4.0 * (np.stack([vn(p, 130.0, 0), vn(p, 130.0, 1), vn(p, 130.0, 2)], -1) - 0.5) * 2.0 + 2.0 * (np.stack([vn(p, 47.0, 1), vn(p, 47.0, 2), vn(p, 47.0, 3)], -1) - 0.5) * 2.0
    q = p + w - C0; ins = np.ones(p.shape[:-1], bool)
    for n, h in zip(PN, PH): ins &= (q @ n) <= h
    for wd in WEDGES:
        cut = np.ones(p.shape[:-1], bool)
        for n, h in wd: cut &= (q @ n) > h
        ins &= ~cut
    # the chin under the mouth is broken up (engineering note of 2026-11-17: no single flat slope at the front edge): the fault face that leans
    # back under the apron lip stands in three offset parts (south 22 m back, north 14 m back), and between the wings its upper part is broken
    # off 30 m further down to a ledge that lies lower on the south side than on the north side
    y, z = p[..., 1], p[..., 2]; d = (q @ CHIN_N) - (CHIN_H - 22.0 * sstep(-y, 38.0, 46.0) - 14.0 * sstep(y, 34.0, 42.0)); ins &= d <= 0.0
    ledge = -62.0 + 16.0 * sstep(y, -14.0, -4.0); ins &= ~((d > -30.0) & (z > ledge) & (np.abs(y - YC) < 92.0 + 16.0 * vn(p * np.array([0.0, 1.0, 1.0]), 70.0, 0)))
    return ins
CHIN_N = np.array([0.92, 0.10, -0.38]) / np.linalg.norm([0.92, 0.10, -0.38]); CHIN_H = float(CHIN_N @ (np.array([350.0, 0.0, -6.0]) - C0))
FISS = math.tan(math.radians(24.0))                              # the fissure plane holds the tunnel axis and rises 24 degrees towards the north
def fissure(p):
    """open groove along the fissure plane across both wings and on to the edge of the front face (the crack the mouth opened on)"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; sy = np.abs(y - YC); d = np.abs((z - ZC) - FISS * (y - YC)) * math.cos(math.atan(FISS)); depth = x - (252.0 + 0.20 * sy)
    hw = 22.0 * np.clip(1.0 - (sy - 100.0) / 330.0, 0.0, 1.0); return (sy > 100.0) & (depth > 0.0) & (d < hw * np.clip(depth / 55.0, 0.0, 1.0))
# ---------------------------------------------------------------- void
_X = np.array([-460.0, -330.0, -285.0, -200.0, -100.0, 0.0, 100.0, 197.0, 300.0, 375.0, 460.0])
_AS = np.array([105.0, 84.0, 91.0, 145.0, 168.0, 182.0, 178.0, 160.0, 112.0, 100.0, 110.0])       # half width to the south wall at floor level (the mouth necks in)
_AN = np.array([120.0, 100.0, 114.0, 149.0, 179.0, 195.0, 193.0, 175.0, 122.0, 108.0, 118.0])     # to the north wall
_H = np.array([78.0, 66.0, 73.0, 107.0, 121.0, 128.0, 119.0, 106.0, 96.0, 96.0, 100.0])           # roof height above z = 0 at the crown
_K = np.array([0.00, 0.00, 0.00, 0.01, 0.02, 0.03, 0.07, 0.14, 0.20, 0.22, 0.22])                 # lean of the section along the fissure (rise per metre north)
_Y0 = np.array([8.0, 10.0, 11.0, 4.0, 2.0, 0.0, 2.0, 6.0, 10.0, 12.0, 12.0]); ZB = -9.0; NEXP = 2.6
def floor_z(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); F = FLOOR; ax = np.abs(x); fl = F['flight'] - 4.0 * sstep(ax, 215.0, 335.0); bench = fl + (F['bench'] - F['flight']) * (1 - sstep(ax, 150.0, 200.0))
    nor = bench + (F['north'] - F['bench']) * (1 - sstep(ax, 150.0, 200.0))                           # north of the deck edge the rock is level with the deck top
    z = np.where(np.abs(y) < F['riserY'], fl, bench); z = np.where(y >= F['northY'], nor, z)
    # the short apron of the drift (engineering operand, capped 5 cm under the cutter floor): a low ramp from the deck edge towards the working face
    xa = -70.3 + (y - 139.0) * (-28.7 / 41.0); _, zc_ = drift_frame(y); ap = (zc_ - 0.05) - 1.61 * np.clip(np.abs(x - xa) - 4.0, 0.0, None); z = np.where((y >= 139.0) & (y <= 180.0), np.maximum(z, ap), z)
    # outside the berth zone the floor is natural: it rises to a sill beside the flight band at both mouths (nothing rises inside |y| <= 45)
    # and it dips unevenly everywhere, so the lip of the apron is not one level line
    sy = np.abs(y - YC); q2 = np.stack([x, y, x * 0.0], -1); nat = sstep(ax, 225.0, 300.0) * (16.0 * sstep(sy, 50.0, 125.0) + 5.0 * (vn(q2, 38.0, 1) - 0.5) * sstep(sy, 47.0, 62.0) - 6.0 * vn(q2, 45.0, 3))
    # the forecourt in front of the mouth falls away in two broken steps (5 m and 8 m) whose lines wander with y; the rear floor keeps its slope
    xe = x + 34.0 * (vn(np.stack([y, y * 0.0, y * 0.0], -1), 46.0, 2) - 0.5); steps = -5.0 * sstep(xe, 252.0, 256.0) - 8.0 * sstep(xe, 288.0, 292.0); return z + nat + steps
def floor_is_cut(x, y): return np.abs(np.asarray(x, float)) < 225.0
def envelope(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; yy = y - np.interp(x, _X, _Y0); butt = 44.0 * sstep(x, 118.0, 134.0) * (1 - sstep(x, 156.0, 172.0))          # a buttress steps out of the south wall between the mouth and the bins: a second layer in front of the depth
    a = np.where(yy > 0, np.interp(x, _X, _AN), np.interp(x, _X, _AS) - butt) * (0.955 + 0.09 * vn(p, 95.0, 3))
    H = np.interp(x, _X, _H) * (0.95 + 0.10 * vn(p, 120.0, 2)) - 7.0 * sstep(vn(p * np.array([1.0, 0.35, 1.0]), 150.0, 0), 0.56, 0.60); zt = z - np.interp(x, _X, _K) * yy
    return (np.abs(yy) / a) ** NEXP + (np.clip(zt - ZB, 0.0, None) / (H - ZB)) ** NEXP < 1.0
def alcove(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; yy = y - np.interp(x, _X, _Y0); step = 34.0 * sstep(yy, 28.0, 36.0) - 20.0 * sstep(-yy, 38.0, 46.0) - 26.0 * sstep(-yy, 96.0, 104.0)            # the brow: heavy and forward on the north side, broken back in two steps on the south side
    xb = 197.0 + step + np.where(z >= 100.0, 0.78 * (z - 100.0), -0.25 * (100.0 - z)) + 9.0 * (vn(p, 60.0, 1) - 0.5)
    lean = 0.12 * np.clip(z, 0.0, None) + 4.0; return (x > xb) & (yy < np.interp(x, _X, _AN) + lean) & (yy > -np.interp(x, _X, _AS) - lean)
def void(p): p = np.asarray(p, float); return ((envelope(p) | alcove(p)) & (p[..., 2] > floor_z(p[..., 0], p[..., 1]))) | fissure(p)
def rock(p): p = np.asarray(p, float); return hull(p) & ~void(p)
# ---------------------------------------------------------------- installed things used for checks and pictures (metres)
ASM = jl(gp(CON['installedGeometry'][0]['path'])); ROWS = {r['id']: r for r in ASM['pieces'] if r['site'] == 'belt_mine'}; PROT = jl(gp(CON['installedGeometry'][2]['path']))
KEEP = {k: (np.array(v['min']) / 100.0, np.array(v['max']) / 100.0) for k, v in PROT['originalKeepClearCm'].items()}; KEEP['approach'] = (np.array(CON['design']['approachKeepClearMetres'][0], float), np.array(CON['design']['approachKeepClearMetres'][1], float))
RTP = jl(gp(CON['installedGeometry'][3]['path'])); KEEP['runtimePad'] = (np.array(RTP['boundsCm'][0]) / 100.0, np.array(RTP['boundsCm'][1]) / 100.0)
BOX = {i: (np.array(r['boundsUeCm'][0]) / 100.0, np.array(r['boundsUeCm'][1]) / 100.0) for i, r in ROWS.items() if r.get('boundsUeCm') and 'foundation574' not in i}
PADREP = jl(gp(CON['installedGeometry'][4]['path'])); BASES = {k.replace('SM_W14_PadBase', 'belt_mine/pad577/base'): (np.array(v['boundsSiteCm'][0]) / 100.0, np.array(v['boundsSiteCm'][1]) / 100.0) for k, v in PADREP['meshes'].items()}
if __name__ == '__main__':
    from PIL import Image, ImageDraw
    OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); S = 1.0                                      # metres per pixel
    def section(name, axes, fixed, lo, hi, boxes=True):
        a, b = axes; c = [k for k in range(3) if k not in axes][0]; ua = np.arange(lo[0], hi[0], S); ub = np.arange(lo[1], hi[1], S); A, Bq = np.meshgrid(ua, ub); P = np.zeros(A.shape + (3,)); P[..., a] = A; P[..., b] = Bq; P[..., c] = fixed
        m = rock(P); img = np.where(m[..., None], np.array([120, 108, 92], np.uint8), np.array([22, 30, 36], np.uint8)); im = Image.fromarray(img[::-1].copy(), 'RGB'); d = ImageDraw.Draw(im)
        def rect(bx, col):
            if not (bx[0][c] <= fixed <= bx[1][c]): return
            d.rectangle([(bx[0][a] - lo[0]) / S, (hi[1] - bx[1][b]) / S, (bx[1][a] - lo[0]) / S, (hi[1] - bx[0][b]) / S], outline=col)
        if boxes:
            for k, bx in BOX.items(): rect(bx, (200, 150, 70))
            for k, bx in KEEP.items(): rect(bx, (90, 220, 210))
            for k, bx in BASES.items(): rect(bx, (240, 240, 120))
        im.save(os.path.join(OUT, name + '.png')); return float(m.mean())
    print('x=0', section('sec_x0', (1, 2), 0.0, (-380, -300), (420, 280))); print('x=150', section('sec_x150', (1, 2), 150.0, (-380, -300), (420, 280))); print('x=270', section('sec_x270', (1, 2), 270.0, (-380, -300), (420, 280))); print('x=-300', section('sec_xm300', (1, 2), -300.0, (-380, -300), (420, 280)))
    print('y=0', section('sec_y0', (0, 2), 0.0, (-480, -300), (480, 280))); print('z=12', section('sec_z12', (0, 1), 12.0, (-480, -380), (480, 420)))
    ims = [Image.open(os.path.join(OUT, n + '.png')) for n in ('sec_x0', 'sec_x150', 'sec_x270', 'sec_y0', 'sec_z12')]; W_ = sum(i.width for i in ims[:3]); sheet = Image.new('RGB', (max(W_, ims[3].width + ims[4].width), ims[0].height + max(ims[3].height, ims[4].height)), (0, 0, 0)); x_ = 0
    for i in ims[:3]: sheet.paste(i, (x_, 0)); x_ += i.width
    sheet.paste(ims[3], (0, ims[0].height)); sheet.paste(ims[4], (ims[3].width, ims[0].height)); sheet.resize((sheet.width // 2, sheet.height // 2), Image.LANCZOS).save(os.path.join(OUT, 'sections_sheet.png')); print('sheet', sheet.size)
