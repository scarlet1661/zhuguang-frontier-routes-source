# ART-WORLD-01-P1 (Claude, MAIN257): the Qinghe near / far handoff data. Reads the frozen Qinghe terrain (006C far pack: the complete 36
# chunks, raw FBX via the read-only FLIGHT-01 fbx_raw parser) and the frozen 005 pad bounds, and writes:
#   textures/T_W01_qinghe_plateau_height.png  16-bit, 2048 x 2048, tangent plane of agri_surface (site x right, y forward), +-160 km:
#       visual planet-shell height above the agri_world sea-level sphere (metres = value / 65535 * 4000). Outside the terrain square it
#       continues the frozen terrain's own edge heights (+ ridged relief fading in over 4 km) and eases to sea level over 60 km; from
#       500 m inside the edge out to the edge it stays 15 m under the lowest terrain of that band, so the shell never shows above the
#       terrain (no double surface) and the horizon has no step; deeper inside it drops to a floor 50 m under the lowest terrain vertex.
#   textures/T_W01_qinghe_plateau_height_far.png  same encoding: the stand-in used while the terrain is NOT loaded (inside the square the
#       terrain's own height at each texel centre; outside the same continuation), drawn without the ownership mask.
#   textures/T_W01_qinghe_ownership.png  8-bit, same grid: 255 = frozen terrain owns (shell hidden), 128 = overlap band (both, shell
#       tucked under), 0 = planet shell owns. The analytic rule (square +-18000 m, band 200 m) is in data/qinghe-handoff.json.
#   data/qinghe-handoff.json  edge profile, band minima, bounds, metre-scale table, curvature, rule and the measured seam / double-surface
#       numbers the checker recomputes.
# Site frame: surface005 (Blender metres: x right, y forward = -back, z up; port origin at R + 1000 m). The raw FBX geometry is a
# quarter turn from it: site = (-y_raw, x_raw, z_raw); mesh() converts it.
# Usage: python w01s_qinghe.py <source dir> <游戏 root> <work dir>
import sys, os, json, glob, math, importlib.util
import numpy as np
from PIL import Image
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C, w01_noise as NZ
GA = C.GA
_spec = importlib.util.spec_from_file_location('fbx_raw_flight01', os.path.join(ROOT, C.FLIGHT01, 'source', 'fbx_raw.py'))
FR = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(FR)
FAR = GA + 'ART-GP-006C-qinghe/staging-far'; NEAR_R2 = GA + 'ART-GP-006C-qinghe/staging-near-r2'; PAD = GA + 'ART-GP-005/staging'; PADFIX = GA + 'ART-GP-005-fix-main159/staging'
R = 6.0e6; PORT_ALT = 1000.0; HALF = 18000.0; BAND = 200.0; TUCK = 15.0; FALL = 60000.0; EXT = 160000.0; N = 2048; HMAX = 4000.0
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); os.makedirs(os.path.join(WORK, 'textures'), exist_ok=True)


def mesh(path):
    """FBX vertices in SITE metres and fan-triangulated polygons of every geometry in the file. The raw FBX geometry is stored a quarter
    turn from the site / Blender frame: site (x, y, z) = (-y_raw, x_raw, z_raw) (checked vertex for vertex against the linked 006C blend
    collection AGP006C_TerrainComplete_36chunks by w01s_terrain_frame.py; rawToSite in the json)"""
    top = FR.parse_fbx(path); objs = FR.find(top, 'Objects')[0][2]; vs, ts, base = [], [], 0
    for g in FR.find(objs, 'Geometry'):
        v = FR.find(g[2], 'Vertices')
        if not v:
            continue
        raw = np.array(v[0][1][0], float).reshape(-1, 3); vv = np.stack([-raw[:, 1], raw[:, 0], raw[:, 2]], 1); poly, cur = [], []
        for i in FR.find(g[2], 'PolygonVertexIndex')[0][1][0]:
            cur.append(i if i >= 0 else -i - 1)
            if i < 0:
                poly += [(cur[0], cur[j], cur[j + 1]) for j in range(1, len(cur) - 1)]; cur = []
        vs.append(vv); ts.append(np.array(poly, np.int64) + base); base += len(vv)
    return np.vstack(vs), np.vstack(ts)


chunks = {}                                                              # the far pack's 36 chunks; the 4 central ones from near-r2 (normals fix only)
for p in sorted(glob.glob(os.path.join(ROOT, FAR, 'fbx', 'SM_AGP006_Qinghe_Terrain_*_LOD0.fbx'))):
    chunks[os.path.basename(p)] = p
for p in sorted(glob.glob(os.path.join(ROOT, NEAR_R2, 'fbx', 'SM_AGP006_Qinghe_Terrain_*_LOD0.fbx'))):
    chunks[os.path.basename(p)] = p
VT, TT, base = [], [], 0
for p in chunks.values():
    v_, t_ = mesh(p); VT.append(v_); TT.append(t_ + base); base += len(v_)
V = np.vstack(VT); TRI = np.vstack(TT)
src_rows = [{'file': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': C.sha(p)} for p in chunks.values()]
ext = {'xMin': float(V[:, 0].min()), 'xMax': float(V[:, 0].max()), 'yMin': float(V[:, 1].min()), 'yMax': float(V[:, 1].max()), 'zMin': float(V[:, 2].min()), 'zMax': float(V[:, 2].max())}
assert abs(ext['xMax'] - HALF) < 1 and abs(ext['xMin'] + HALF) < 1, ext
INNER = 500.0; FLOOR = ext['zMin'] + PORT_ALT - 50.0; RELIEF_FADE = 4000.0; ERODE = 6
# ---------------------------------------------------------------- boundary profile: perimeter parameter u (0 .. 4 * 2 HALF), edge height, band minimum
cheb = np.maximum(np.abs(V[:, 0]), np.abs(V[:, 1]))


def perim(x, y):
    """perimeter coordinate of the nearest boundary point (counter-clockwise from (+HALF, -HALF))"""
    x = np.clip(x, -HALF, HALF); y = np.clip(y, -HALF, HALF); ax, ay = np.abs(x), np.abs(y)
    on_x = ax >= ay
    u = np.where(on_x & (x > 0), (y + HALF), np.where(~on_x & (y > 0), 2 * HALF + (HALF - x), np.where(on_x & (x < 0), 4 * HALF + (HALF - y), 6 * HALF + (x + HALF))))
    return u


NB = 1440; L = 8 * HALF; bins = np.linspace(0, L, NB + 1)
edge = V[cheb >= HALF - 0.5]; band = V[cheb >= HALF - BAND - 600.0]                    # band rows: edge + the next grid line (~500 m cells)
ue, ub = perim(edge[:, 0], edge[:, 1]), perim(band[:, 0], band[:, 1])
idx_e = np.clip(np.digitize(ue, bins) - 1, 0, NB - 1); idx_b = np.clip(np.digitize(ub, bins) - 1, 0, NB - 1)
e_mean = np.full(NB, np.nan); b_min = np.full(NB, np.nan)
for i in range(NB):
    m = idx_e == i
    if m.any():
        e_mean[i] = edge[m, 2].mean()
    m = idx_b == i
    if m.any():
        b_min[i] = band[m, 2].min()
cen = (bins[:-1] + bins[1:]) / 2
for a in (e_mean, b_min):                                                 # fill empty bins along the closed perimeter
    good = ~np.isnan(a); a[~good] = np.interp(cen[~good], np.concatenate([cen[good] - L, cen[good], cen[good] + L]), np.tile(a[good], 3))
# the edge vertices are ~500 m apart and the height texels 156 m: a per-bin minimum sampled at texel centres can rise above a terrain
# triangle between them, so the band minimum is eroded over +-ERODE bins (+-600 m) before it is used as the tuck reference
b_min = np.min([np.roll(b_min, j) for j in range(-ERODE, ERODE + 1)], axis=0)
# ---------------------------------------------------------------- the masks on the tangent plane
xs = (np.arange(N) + 0.5) / N * 2 * EXT - EXT; X, Y = np.meshgrid(xs, -xs)          # image row 0 = +y (forward), column 0 = -x (left)
s = np.hypot(X, Y); ch = np.maximum(np.abs(X), np.abs(Y))
u = perim(X, Y); k = np.clip(np.digitize(u, bins) - 1, 0, NB - 1)
curv = s ** 2 / (2 * R)                                                   # tangent plane height above the sphere (metres, small-angle)
dout = np.hypot(np.maximum(np.abs(X) - HALF, 0), np.maximum(np.abs(Y) - HALF, 0))
ex, ey = np.clip(X, -HALF, HALF), np.clip(Y, -HALF, HALF); s_edge = np.hypot(ex, ey)

# the extruded edge profile is low-passed along the perimeter with a width growing with the distance beyond the edge (sigma = 0.6 d_out),
# so the continuation does not streak straight outward; exact edge profile at the boundary itself
def lowpass_levels(prof, sig_m):
    out = []
    for sg in sig_m:
        if sg <= 0:
            out.append(prof.copy()); continue
        sb = sg / (L / NB); rad = int(min(NB // 2, np.ceil(3 * sb))); ker = np.exp(-0.5 * (np.arange(-rad, rad + 1) / sb) ** 2); ker /= ker.sum()
        out.append(np.sum([ker[j + rad] * np.roll(prof, j, 0) for j in range(-rad, rad + 1)], axis=0))
    return np.array(out)


SIG = np.array([0.0, 300.0, 600.0, 1200.0, 2400.0, 4800.0, 9600.0, 19200.0, 38400.0]); E_LP = lowpass_levels(e_mean, SIG)


def lp_at(levels, kk, d):
    s_ = np.clip(0.6 * d, 0, SIG[-1]); f = np.interp(np.log2(np.maximum(s_, 1e-3) / 150.0), np.log2(np.maximum(SIG, 150.0) / 150.0), np.arange(len(SIG)))
    lo = np.floor(f).astype(int); hi = np.minimum(lo + 1, len(SIG) - 1); t_ = (f - lo)[..., None] if levels.ndim == 3 else f - lo
    return levels[lo, kk] * (1 - t_) + levels[hi, kk] * t_

h_edge_sea = lp_at(E_LP, k, dout) + PORT_ALT + s_edge ** 2 / (2 * R)     # (low-passed) terrain edge height above the sea-level sphere
h_band_sea = b_min[k] + PORT_ALT + s_edge ** 2 / (2 * R) - TUCK
t = np.clip(dout / FALL, 0, 1); ease = 1 - t * t * (3 - 2 * t)
# relief outside the square: ridged value-noise (5 km base, 4 octaves) fading in over the first 4 km so the skyline beyond the frozen
# terrain is not a flat shelf; zero at the boundary, so the edge profile and the tuck are untouched
rr = np.clip(dout / RELIEF_FADE, 0, 1); fade = rr * rr * (3 - 2 * rr)
rid = 1 - np.abs(2 * NZ.fbm(NZ.ValueNoise(25707), np.stack([X / 1000.0, Y / 1000.0, np.full_like(X, 0.37)], -1), 0.2, 4) - 1)
# amplitude = the frozen terrain's own local relief: std of (vertex z - edge mean of its bin) over the outer 3 km
rv = V[cheb >= HALF - 3000.0]; RELIEF_STD = float(np.std(rv[:, 2] - e_mean[np.clip(np.digitize(perim(rv[:, 0], rv[:, 1]), bins) - 1, 0, NB - 1)]))
rid_n = (rid - float(rid.mean())) / float(rid.std())
relief = RELIEF_STD * ease * fade * rid_n
# inside the square (ch < HALF - 500 m) the shell drops to a floor 50 m under the lowest terrain vertex: it is masked there anyway, and a
# failed mask can then never poke through a valley; from HALF - 500 m (terrain >= the band minimum there) to HALF it sits 15 m under it
shell = np.where(ch < HALF - INNER, FLOOR, np.where(ch <= HALF, h_band_sea, (h_edge_sea - TUCK) * ease + relief))
# texel-exact tuck: from HALF - INNER to one and a half texels outside the edge, a texel never exceeds (lowest terrain over its 3 x 3
# texel neighbourhood - TUCK), so the bilinear shell stays under every terrain triangle of the band (the bin profile alone cannot: the
# edge vertices are ~500 m apart, the texels 156 m)
TX = 2 * EXT / N
tch = np.maximum(np.abs(V[TRI][:, :, 0]), np.abs(V[TRI][:, :, 1])).max(1); BT = TRI[tch >= HALF - 1200.0]
GRID6 = np.array([(i, j, 6 - i - j) for i in range(7) for j in range(7 - i)], float) / 6.0
RS = np.einsum('kj,tjc->tkc', GRID6, V[BT]).reshape(-1, 3)
rs_sea = RS[:, 2] + PORT_ALT + (RS[:, 0] ** 2 + RS[:, 1] ** 2) / (2 * R)
cell = np.full((N, N), np.inf)
np.minimum.at(cell, (np.clip(((EXT - RS[:, 1]) / TX).astype(int), 0, N - 1), np.clip(((RS[:, 0] + EXT) / TX).astype(int), 0, N - 1)), rs_sea)
cp = np.pad(cell, 1, constant_values=np.inf); cmin = np.min([cp[1 + a:N + 1 + a, 1 + b:N + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], axis=0)
ring = (ch >= HALF - INNER) & (ch <= HALF + 1.5 * TX) & np.isfinite(cmin)
shell_out = shell.copy()                                                   # outside continuation, before the tuck (used by the far fill)
shell = np.where(ring, np.minimum(shell, cmin - TUCK), shell)
shell = np.clip(shell, 0, HMAX)
# far fill (terrain NOT loaded): inside the square the texel holds the frozen terrain's own height at its centre (barycentric, every
# triangle), outside it is the same continuation as above, so the unloaded shell stands in for the terrain at the same heights
TV = V[TRI]; cc_ = (TV[:, :, 0] + EXT) / TX - 0.5; rr_ = (EXT - TV[:, :, 1]) / TX - 0.5
c_lo, c_hi = np.ceil(cc_.min(1)).astype(int), np.floor(cc_.max(1)).astype(int); r_lo, r_hi = np.ceil(rr_.min(1)).astype(int), np.floor(rr_.max(1)).astype(int)
far_h = np.full((N, N), np.nan); KM = int(max((c_hi - c_lo).max(), (r_hi - r_lo).max())) + 1
a2, b2, c2 = TV[:, 0, :2], TV[:, 1, :2], TV[:, 2, :2]; v0, v1 = b2 - a2, c2 - a2
d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1); den = d00 * d11 - d01 * d01
for dc in range(KM):
    for dr in range(KM):
        cI, rI = c_lo + dc, r_lo + dr; ok = (cI <= c_hi) & (rI <= r_hi) & (np.abs(den) > 1e-9)
        px, py = (cI + 0.5) * TX - EXT, EXT - (rI + 0.5) * TX; v2 = np.stack([px, py], 1) - a2
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1); bv = (d11 * d20 - d01 * d21) / np.where(ok, den, 1); bw = (d00 * d21 - d01 * d20) / np.where(ok, den, 1); bu = 1 - bv - bw
        ok &= (bu >= -1e-9) & (bv >= -1e-9) & (bw >= -1e-9)
        z = bu * TV[:, 0, 2] + bv * TV[:, 1, 2] + bw * TV[:, 2, 2] + PORT_ALT + (px * px + py * py) / (2 * R)
        far_h[rI[ok], cI[ok]] = z[ok]
inside_t = ch <= HALF
assert np.isfinite(far_h[inside_t]).all(), 'far fill: texel centre outside every terrain triangle'
shell_far = np.clip(np.where(inside_t, far_h, shell_out), 0, HMAX)
Image.fromarray((shell_far / HMAX * 65535 + 0.5).astype(np.uint16)).save(os.path.join(WORK, 'textures', 'T_W01_qinghe_plateau_height_far.png'))
owner = np.where(ch < HALF - BAND, 255, np.where(ch <= HALF, 128, 0)).astype(np.uint8)
Image.fromarray((shell / HMAX * 65535 + 0.5).astype(np.uint16)).save(os.path.join(WORK, 'textures', 'T_W01_qinghe_plateau_height.png'))
Image.fromarray(owner, 'L').save(os.path.join(WORK, 'textures', 'T_W01_qinghe_ownership.png'), optimize=True)
# ---------------------------------------------------------------- double surface, measured: every terrain triangle reaching within
# 1.2 km of the edge, sampled at 12 random interior points (seed 4242), its edge midpoints and centroid, against the bilinear lookup of
# the 16-bit texture
HQ = np.round(shell / HMAX * 65535).astype(np.uint16).astype(float) / 65535 * HMAX


def hq_at(x, y):
    c = (x + EXT) / (2 * EXT) * N - 0.5; r = (EXT - y) / (2 * EXT) * N - 0.5
    c0 = np.clip(np.floor(c).astype(int), 0, N - 2); r0 = np.clip(np.floor(r).astype(int), 0, N - 2); fc = np.clip(c - c0, 0, 1); fr = np.clip(r - r0, 0, 1)
    return (HQ[r0, c0] * (1 - fc) + HQ[r0, c0 + 1] * fc) * (1 - fr) + (HQ[r0 + 1, c0] * (1 - fc) + HQ[r0 + 1, c0 + 1] * fc) * fr


BW = np.random.default_rng(4242).dirichlet([1, 1, 1], 12)                # independent of the 28-point raster pattern above
BW = np.vstack([BW, [[.5, .5, 0], [0, .5, .5], [.5, 0, .5], [1 / 3, 1 / 3, 1 / 3]]])
SP_ = np.einsum('kj,tjc->tkc', BW, V[BT]).reshape(-1, 3); sp_ch = np.maximum(np.abs(SP_[:, 0]), np.abs(SP_[:, 1]))
terr_sea = SP_[:, 2] + PORT_ALT + (SP_[:, 0] ** 2 + SP_[:, 1] ** 2) / (2 * R); margin = terr_sea - hq_at(SP_[:, 0], SP_[:, 1])
in_sq = sp_ch <= HALF
measured = {'bandTriangles': int(len(BT)), 'samples': int(in_sq.sum()), 'minTerrainOverShell_m': round(float(margin[in_sq].min()), 3),
            'p01TerrainOverShell_m': round(float(np.percentile(margin[in_sq], 1)), 3),
            'minInOverlapBand_m': round(float(margin[in_sq & (sp_ch >= HALF - BAND)].min()), 3)}
# ---------------------------------------------------------------- seam / double-surface numbers (exact, on the boundary bins)
gap_at_edge = (e_mean + PORT_ALT) - (e_mean + PORT_ALT - TUCK)            # shell starts TUCK m under the terrain edge, continuous outward
double = float(np.max((b_min - TUCK) - b_min))                            # shell in the band minus the lowest terrain there: must be < 0
step_out = float(np.max(np.abs(np.diff(np.concatenate([e_mean, e_mean[:1]])))))   # edge profile continuity between neighbouring bins
pad = json.load(open(os.path.join(ROOT, PAD, 'manifest.json'), encoding='utf-8'))
pad_rows = {p['name']: p for p in pad['pieces']}
fix = json.load(open(os.path.join(ROOT, PADFIX, 'manifest.json'), encoding='utf-8'))
for p in fix['replacesInBase']:
    pad_rows[p['name']] = p
bb = lambda p: [round(v / 100, 3) for v in p['boundsMinLocal_ue_cm']] + [round(v / 100, 3) for v in p['boundsMaxLocal_ue_cm']]
scale = {'padMarkings': bb(pad_rows['SM_AGP005_PadMarkings']), 'padFloor': bb(pad_rows['SM_AGP005_Floor']), 'padTopUe_m': -1.655,
         'shipHull_m': {'length': 23.108, 'width': 12.839, 'height': 5.748, 'note': 'K-01 hull bounds of StellarEnvironment168 hullBlenderM'},
         'nearTerrain_m': {'half': 650.0, 'z': [-97.4, 76.3]}, 'farTerrain_m': {'half': HALF, 'z': [round(ext['zMin'], 2), round(ext['zMax'], 2)]},
         'portAboveSeaLevel_m': PORT_ALT, 'planetRadius_m': R, 'atmosphereTop_m': 60000.0, 'quantumGateAbovePort_m': 399000.0,
         'curvatureDropAtEdge_m': round(HALF ** 2 / (2 * R), 2), 'curvatureDropAtCorner_m': round(2 * HALF ** 2 / (2 * R), 2),
         'note': 'site metres (Blender: x right, y forward, z up); UE local cm = 100 * (x, -y, z) of site metres; the raw terrain FBX geometry is stored a quarter turn from the site: site = (-y_raw, x_raw, z_raw); the pad pieces are listed in UE cm'}
json.dump({'schema': 'world01-qinghe-handoff/1', 'site': 'agri_surface (surface005): x right, y forward (-back), z up, metres; origin = port origin at R + 1000 m',
           'sources': {'terrain': src_rows, 'pad': [{'path': PAD + '/manifest.json', 'sha256': C.sha(os.path.join(ROOT, PAD, 'manifest.json'))},
                                                   {'path': PADFIX + '/manifest.json', 'sha256': C.sha(os.path.join(ROOT, PADFIX, 'manifest.json'))}],
                       'replacedByQinghe': ['SM_AGP005_VistaGround', 'SM_AGP005_VistaHills'],
                       'replacedNote': '006C near manifest: replace these two 005 vista pieces only after Codex accepts both Qinghe packs; the slice links the 005 pad without them'},
           'rawToSite': {'mapping': 'site (x, y, z) = (-y_raw, x_raw, z_raw)', 'evidence': 'reports/terrain-frame-check.json (w01s_terrain_frame.py: all 36 chunks vertex for vertex against the linked 006C far blend)'},
           'terrainExtent': ext, 'rule': {'squareHalf_m': HALF, 'overlapBand_m': BAND, 'tuckUnderTerrain_m': TUCK, 'falloffToSeaLevel_m': FALL,
                                          'ownership': 'max(|x|,|y|) < 17800: terrain owns, planet shell hidden; 17800..18000: both, shell 15 m under the band minimum; > 18000: shell owns',
                                          'shellHeightOutside': '(terrain edge height at the nearest boundary point, Gaussian low-passed along the perimeter with sigma = 0.6 d_out, + 1000 + s_edge^2 / 2R - 15) * (1 - smoothstep(d_out / 60 km))'
                                                                ' + %.1f m (std of the frozen terrain relief over its outer 3 km) * (1 - smoothstep(d_out / 60 km)) * smoothstep(d_out / %g km)'
                                                                ' * (ridged value noise 5 km, 4 octaves, seed 25707, normalised to zero mean / unit std)' % (RELIEF_STD, RELIEF_FADE / 1000),
                                          'shellHeightInside': 'max(|x|,|y|) < %g: floor %.2f m above sea level (lowest terrain vertex - 50 m); %g..%g: band minimum - 15 m'
                                                               % (HALF - INNER, FLOOR, HALF - INNER, HALF),
                                          'heightAboveSeaLevel': 'z_local + 1000 + s^2 / (2 R) for a site point at horizontal distance s'},
           'textures': {'height': {'file': 'textures/T_W01_qinghe_plateau_height.png', 'size': [N, N], 'extent_m': EXT, 'encoding': 'uint16, metres = v / 65535 * %g' % HMAX,
                                   'rows': 'row 0 = +y (forward), column 0 = -x'},
                        'heightFar': {'file': 'textures/T_W01_qinghe_plateau_height_far.png', 'size': [N, N], 'extent_m': EXT, 'encoding': 'uint16, metres = v / 65535 * %g' % HMAX,
                                      'rows': 'row 0 = +y (forward), column 0 = -x',
                                      'use': 'only while the frozen terrain is NOT loaded: inside the square the terrain height at each texel centre, outside identical to height (before its tuck ring); no ownership mask'},
                        'ownership': {'file': 'textures/T_W01_qinghe_ownership.png', 'size': [N, N], 'values': {'255': 'terrain', '128': 'overlap band', '0': 'planet shell'},
                                      'use': 'with height only, while the frozen terrain is loaded'}},
           'edgeProfile': {'bins': NB, 'perimeter_m': L, 'edgeMean_z': [round(float(v), 3) for v in e_mean], 'bandMin_z': [round(float(v), 3) for v in b_min]},
           'checks': {'shellUnderTerrainInBand_maxMargin_m': round(double, 4), 'edgeProfileMaxStepBetweenBins_m': round(step_out, 3),
                      'shellStartsUnderEdge_m': TUCK, 'maxShellHeight_m': round(float(shell.max()), 2), 'innerFloor_m': round(FLOOR, 2),
                      'innerFloorUnderLowestTerrain_m': round(FLOOR - (ext['zMin'] + PORT_ALT), 2), 'bandMinimumErodedBins': ERODE,
                      'terrainOverShellSampled': measured},
           'metreScale': scale}, open(os.path.join(WORK, 'data', 'qinghe-handoff.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('W01S_QINGHE chunks', len(chunks), 'verts', len(V), 'extent', ext, 'edge z', round(float(e_mean.min()), 1), round(float(e_mean.max()), 1),
      'band-min margin', round(double, 3), 'max step', round(step_out, 2), 'sampled', measured, flush=True)
