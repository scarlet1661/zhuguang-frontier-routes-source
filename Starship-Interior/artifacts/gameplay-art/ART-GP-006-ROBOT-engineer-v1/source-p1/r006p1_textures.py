# ART-GP-006-ROBOT P1 (Claude): the texture set of the P1 robot, generated on the CPU from the LOD0 atlas (numpy + Pillow, no Blender).
#   T_RobotA_BaseColor.png (sRGB), T_RobotA_Normal.png (DirectX, linear), T_RobotA_ORM.png (R AO, G roughness, B metallic; linear), 2048 px
# Paint roles: light coat = body shell, graphite coat = chassis / guards / housings, steel = load paths and fasteners, polished steel = sliding
# mast stages, cast alloy = wheels, rubber = bumpers and grips, amber = what a person may touch or must watch (pulls, bands, lifting points,
# hazard edges), dark glass = sensors. Wear is restrained: chips only on chamfers (more near the floor), grime from the per-bone AO.
# Detail lives in the height field (panel seams, screws, louvres, tread, knurl, graduation marks) turned into the normal map per island.
# The process caps itself at 4 GB (Windows job object) and runs single-threaded BLAS (set OPENBLAS_NUM_THREADS=1 before starting).
# Usage: python r006p1_textures.py <work dir> <out textures dir> <font .ttf>
import sys, os, json, math, ctypes
from ctypes import wintypes
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import p1_tex as TX
import p1_meshcheck as MC

W, OUT, FONT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
CAP_BYTES = 4 << 30


def cap_memory(limit):
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    class IOC(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in ('r', 'w', 'o', 'rb', 'wb', 'ob')]
    class BASIC(ctypes.Structure):
        _fields_ = [('PerProcessUserTimeLimit', ctypes.c_longlong), ('PerJobUserTimeLimit', ctypes.c_longlong), ('LimitFlags', wintypes.DWORD),
                    ('MinimumWorkingSetSize', ctypes.c_size_t), ('MaximumWorkingSetSize', ctypes.c_size_t), ('ActiveProcessLimit', wintypes.DWORD),
                    ('Affinity', ctypes.c_size_t), ('PriorityClass', wintypes.DWORD), ('SchedulingClass', wintypes.DWORD)]
    class EXT(ctypes.Structure):
        _fields_ = [('Basic', BASIC), ('Io', IOC), ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t),
                    ('PeakProcessMemoryUsed', ctypes.c_size_t), ('PeakJobMemoryUsed', ctypes.c_size_t)]
    k32.CreateJobObjectW.restype = wintypes.HANDLE; k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]; k32.GetCurrentProcess.restype = wintypes.HANDLE
    job = k32.CreateJobObjectW(None, None); e = EXT(); e.Basic.LimitFlags = 0x100; e.ProcessMemoryLimit = limit
    ok = k32.SetInformationJobObject(job, 9, ctypes.byref(e), ctypes.sizeof(e)) and k32.AssignProcessToJobObject(job, k32.GetCurrentProcess())
    return bool(ok)


def peak_mb():
    class PMC(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in
                    ('PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
                     'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage', 'PrivateUsage')]
    p = PMC(); p.cb = ctypes.sizeof(p); k32 = ctypes.WinDLL('kernel32'); k32.GetCurrentProcess.restype = wintypes.HANDLE
    ps = ctypes.WinDLL('psapi'); ps.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]   # typed: the pseudo handle overflows an int
    ps.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(p), p.cb)
    return round(p.PeakWorkingSetSize / 2 ** 20, 1), round(p.PeakPagefileUsage / 2 ** 20, 1)


CAPPED = cap_memory(CAP_BYTES)
META = json.load(open(os.path.join(W, 'meta.json'), encoding='utf-8')); GEO = np.load(os.path.join(W, 'geo.npz'))
S = META['textureSize']; PAINTS = META['paints']
ISL = META['islands']; KEY = {e['key']: n for n, e in enumerate(ISL)}
# palette (sRGB base colour, roughness, metallic)
PAL = {'coat_light': ((0.745, 0.735, 0.695), 0.46, 0.0), 'coat_dark': ((0.235, 0.255, 0.265), 0.54, 0.0), 'steel': ((0.72, 0.73, 0.73), 0.32, 1.0),
       'steel_polished': ((0.84, 0.85, 0.85), 0.16, 1.0), 'alloy': ((0.86, 0.86, 0.85), 0.38, 1.0), 'rubber': ((0.15, 0.15, 0.155), 0.88, 0.0),
       'tyre': ((0.13, 0.13, 0.135), 0.84, 0.0), 'amber': ((0.88, 0.56, 0.12), 0.42, 0.0), 'glass': ((0.075, 0.095, 0.105), 0.06, 0.0),
       'lamp': ((0.66, 0.67, 0.62), 0.14, 0.0)}
GRAPHITE, AMBER, WORN = np.array(PAL['coat_dark'][0]), np.array(PAL['amber'][0]), np.array((0.68, 0.685, 0.68))

# ---------------------------------------------------------------- rasterise LOD0 into the atlas (Y up)
V = GEO['lod0_V']; FL = GEO['lod0_facelen']; T = MC.tris(FL, GEO['lod0_faceidx']); CT = MC.corner_tris(FL)
UV = GEO['lod0_uv'][CT] * S; TISL = np.repeat(GEO['lod0_island'], FL - 2); TPA = np.repeat(GEO['lod0_paint'], FL - 2)
ID = np.full((S, S), -1, np.int32); PNT = np.full((S, S), -1, np.int8); POS = np.zeros((S, S, 3), np.float32); NRM = np.zeros((S, S, 3), np.float32)
P3 = V[T]; FN = np.cross(P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0]); FN /= np.maximum(np.linalg.norm(FN, axis=1)[:, None], 1e-12)
for k in range(len(T)):
    q = UV[k]; xa, xb = int(max(np.floor(q[:, 0].min()) - 1, 0)), int(min(np.ceil(q[:, 0].max()) + 1, S))
    ya, yb = int(max(np.floor(q[:, 1].min()) - 1, 0)), int(min(np.ceil(q[:, 1].max()) + 1, S))
    if xb <= xa or yb <= ya:
        continue
    X, Y = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
    (ax, ay), (bx, by), (cx, cy) = q; den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(den) < 1e-12:
        continue
    l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den; l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den; l3 = 1 - l1 - l2
    m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
    if not m.any():
        continue
    sl = (slice(ya, yb), slice(xa, xb))
    ID[sl][m] = TISL[k]; PNT[sl][m] = TPA[k]
    pp = l1[..., None] * P3[k, 0] + l2[..., None] * P3[k, 1] + l3[..., None] * P3[k, 2]
    POS[sl][m] = pp[m]; NRM[sl][m] = FN[k]
FILLED = ID >= 0
print('raster', int(FILLED.sum()), 'texels', peak_mb(), flush=True)

# ---------------------------------------------------------------- island-local coordinates (raw = the island's own (s, t) in cm)
SR = np.zeros((S, S), np.float32); TR = np.zeros((S, S), np.float32); KPX = np.zeros((S, S), np.float32)
AXN = {}
for n, e in enumerate(ISL):
    x0, y0, pw, ph, rot = e['rect']; sl = (slice(y0, y0 + ph), slice(x0, x0 + pw))
    Xc, Yc = np.meshgrid(np.arange(x0, x0 + pw) + 0.5, np.arange(y0, y0 + ph) + 0.5)
    if rot:
        t_ = (Xc - x0) * e['h'] / pw; s_ = e['w'] - (Yc - y0) * e['w'] / ph; kp = pw / max(e['h'], 1e-9)
    else:
        s_ = (Xc - x0) * e['w'] / pw; t_ = (Yc - y0) * e['h'] / ph; kp = pw / max(e['w'], 1e-9)
    m = ID[sl] == n
    SR[sl][m] = (s_ + e['smin'])[m]; TR[sl][m] = (t_ + e['tmin'])[m]; KPX[sl][m] = kp
    sub = e['sub']
    if sub[:1] in 'pn' and sub[1:2] in 'xyz':
        a = 'xyz'.index(sub[1]); vec = np.zeros(3); vec[a] = 1.0 if sub[0] == 'p' else -1.0; AXN[n] = vec
CHAMFER = np.zeros((S, S), bool)
for n, vec in AXN.items():
    x0, y0, pw, ph, rot = ISL[n]['rect']; sl = (slice(y0, y0 + ph), slice(x0, x0 + pw)); m = ID[sl] == n
    CHAMFER[sl] |= m & (np.abs(NRM[sl] @ vec) < 0.97)

# ---------------------------------------------------------------- base layers
BC = np.zeros((S, S, 3), np.float32); RO = np.zeros((S, S), np.float32); ME = np.zeros((S, S), np.float32); H = np.zeros((S, S), np.float32)
CAV = np.ones((S, S), np.float32)
for pi, pn in enumerate(PAINTS):
    m = PNT == pi; c, r, mt = PAL[pn]; BC[m] = c; RO[m] = r; ME[m] = mt


def hash2(ix, iy, seed):
    h = (ix.astype(np.int64) * 73856093) ^ (iy.astype(np.int64) * 19349663) ^ (seed * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF).astype(np.float32) / 65535.0


def vnoise(x, y, seed):
    ix, iy = np.floor(x), np.floor(y); fx, fy = x - ix, y - iy; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = hash2(ix, iy, seed), hash2(ix + 1, iy, seed), hash2(ix, iy + 1, seed), hash2(ix + 1, iy + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(x, y, seed, oct=3):
    v, amp, tot = 0.0, 1.0, 0.0
    for o in range(oct):
        v = v + amp * vnoise(x * 2 ** o, y * 2 ** o, seed + 17 * o); tot += amp; amp *= 0.5
    return v / tot


ISEED = ID.astype(np.int64) * 7 + 3
paint = lambda name: PNT == PAINTS.index(name)
coat = paint('coat_light') | paint('coat_dark') | paint('amber')
n1 = fbm(SR / 7.0 + ISEED * 3.1, TR / 7.0, 11); n2 = fbm(SR / 1.6 + ISEED * 1.7, TR / 1.6, 23); n3 = fbm(SR / 0.3, TR / 0.3, 37, 2)
BC[coat] *= (1.0 + 0.05 * (n1[coat] - 0.5))[:, None]; RO[coat] += 0.08 * (n2[coat] - 0.5); H[coat] += 0.0012 * (n3[coat] - 0.5)
metal = paint('steel') | paint('steel_polished') | paint('alloy')
brush = vnoise(SR / 0.04 + ISEED * 0.37, TR / 6.0, 5)
BC[metal] *= (1.0 + 0.06 * (brush[metal] - 0.5))[:, None]; RO[metal] += 0.07 * (brush[metal] - 0.5) + 0.05 * (n1[metal] - 0.5)
rub = paint('rubber') | paint('tyre')
BC[rub] *= (1.0 + 0.08 * (n2[rub] - 0.5))[:, None]; RO[rub] += 0.05 * (n2[rub] - 0.5); H[rub] += 0.002 * (n3[rub] - 0.5)


def isl_view(key):
    n = KEY[key]; x0, y0, pw, ph, rot = ISL[n]['rect']; sl = (slice(y0, y0 + ph), slice(x0, x0 + pw))
    return sl, ID[sl] == n, SR[sl], TR[sl]


def keys_like(prefix, sub=None):
    return [e['key'] for e in ISL if e['part'].startswith(prefix) and (sub is None or e['sub'] == sub or (callable(sub) and sub(e['sub'])))]


def groove_rect(key, s0, s1, t0, t1, w=0.12, d=0.035, dark=0.6):
    """recessed seam along a rectangle outline (raw island coordinates, cm)"""
    sl, m, s, t = isl_view(key)
    inside = (s > s0 - w) & (s < s1 + w) & (t > t0 - w) & (t < t1 + w)
    dist = np.minimum(np.minimum(np.abs(s - s0), np.abs(s - s1)), np.minimum(np.abs(t - t0), np.abs(t - t1)))
    g = m & inside & (dist < w / 2)
    prof = np.clip(1 - dist / (w / 2), 0, 1)
    H[sl][g] -= d * prof[g]; CAV[sl][g] *= 1 - 0.35 * prof[g]; BC[sl][g] *= (1 - (1 - dark) * prof[g])[:, None]


def groove_line(key, s0, t0, s1, t1, w=0.12, d=0.035, dark=0.6):
    sl, m, s, t = isl_view(key)
    vx, vy = s1 - s0, t1 - t0; L = math.hypot(vx, vy); ux, uy = vx / L, vy / L
    a = (s - s0) * ux + (t - t0) * uy; dist = np.abs(-(s - s0) * uy + (t - t0) * ux)
    g = m & (a > 0) & (a < L) & (dist < w / 2); prof = np.clip(1 - dist / (w / 2), 0, 1)
    H[sl][g] -= d * prof[g]; CAV[sl][g] *= 1 - 0.35 * prof[g]; BC[sl][g] *= (1 - (1 - dark) * prof[g])[:, None]


def screw(key, sc, tc, r=0.3, h=0.07, slot=True):
    sl, m, s, t = isl_view(key)
    d2 = ((s - sc) ** 2 + (t - tc) ** 2) / (r * r); g = m & (d2 < 1.0)
    H[sl][g] += (h * (1 - d2) ** 2)[g]; ring = m & (d2 >= 1.0) & (d2 < 1.35); CAV[sl][ring] *= 0.75
    BC[sl][g] = np.array(PAL['steel'][0]) * 0.92; ME[sl][g] = 1.0; RO[sl][g] = 0.38
    if slot:
        sg = g & (np.abs(t - tc) < r * 0.18); H[sl][sg] -= h * 0.8


def screws_rect(key, s0, s1, t0, t1, inset=0.9, r=0.28):
    for sc in (s0 + inset, s1 - inset):
        for tc in (t0 + inset, t1 - inset):
            screw(key, sc, tc, r)


def louvres(key, s0, s1, t0, t1, pitch=0.9, depth=0.09):
    sl, m, s, t = isl_view(key)
    g = m & (s > s0) & (s < s1) & (t > t0) & (t < t1)
    ph = ((t - t0) % pitch) / pitch
    prof = np.where(ph < 0.6, -depth * np.sin(np.pi * ph / 0.6), 0.0)
    H[sl][g] += prof[g]; CAV[sl][g] *= np.where(ph < 0.25, 0.7, 1.0)[g]; BC[sl][g] *= np.where(ph < 0.3, 0.55, 1.0)[g][:, None]
    groove_rect(key, s0 - 0.3, s1 + 0.3, t0 - 0.3, t1 + 0.3, w=0.1, d=0.03)


def hazard(key, s0, s1, t0, t1, period=2.4, colA=AMBER, colB=np.array((0.10, 0.10, 0.11))):
    sl, m, s, t = isl_view(key)
    g = m & (s >= s0) & (s <= s1) & (t >= t0) & (t <= t1)
    band = ((s + t) % period) < period / 2
    BC[sl][g & band] = colA; BC[sl][g & ~band] = colB; ME[sl][g] = 0.0; RO[sl][g] = 0.45


def paint_area(key, mask_fn, col, rough=0.45, metal=0.0):
    sl, m, s, t = isl_view(key); g = m & mask_fn(s, t)
    BC[sl][g] = col; RO[sl][g] = rough; ME[sl][g] = metal


_font_cache = {}


def text_mask(txt, px=160):
    if (txt, px) not in _font_cache:
        f = ImageFont.truetype(FONT, px); bb = f.getbbox(txt); im = Image.new('L', (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), 0)
        ImageDraw.Draw(im).text((4 - bb[0], 4 - bb[1]), txt, fill=255, font=f); _font_cache[(txt, px)] = np.asarray(im, np.float32) / 255.0
    return _font_cache[(txt, px)]


def stencil(key, txt, sc, tc, h_cm, col, rough=0.5, emboss=0.0):
    """text centred at (sc, tc), cap height ~h_cm, readable from outside (s right, t up)"""
    mk = text_mask(txt); hh, ww = mk.shape; w_cm = h_cm * ww / hh
    sl, m, s, t = isl_view(key)
    u = (s - (sc - w_cm / 2)) / w_cm; v = 1.0 - (t - (tc - h_cm / 2)) / h_cm
    ok = m & (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
    a = np.zeros(m.shape, np.float32); a[ok] = mk[(v[ok] * hh).astype(int).clip(0, hh - 1), (u[ok] * ww).astype(int).clip(0, ww - 1)]
    g = a > 0.02
    BC[sl][g] = BC[sl][g] * (1 - a[g, None]) + np.asarray(col, np.float32) * a[g, None]; RO[sl][g] = RO[sl][g] * (1 - a[g]) + rough * a[g]
    ME[sl][g] *= 1 - a[g]
    if emboss:
        H[sl][g] += emboss * a[g]


# ---------------------------------------------------------------- the trunk: service panels, louvres, identification
u = META['A']['deckTopCm']
TB = 'trunk_body|'
L_SIDE, R_SIDE, BACK, FRONT = TB + 'py+14.500', TB + 'ny-10.500', TB + 'nx-12.000', TB + 'px+12.000'
groove_rect(L_SIDE, -10.2, 10.2, u + 5.5, u + 49.0); screws_rect(L_SIDE, -10.2, 10.2, u + 5.5, u + 49.0)
paint_area(L_SIDE, lambda s, t: (np.abs(s) < 1.4) & (np.abs(t - (u + 46.6)) < 0.45), GRAPHITE, 0.5)     # panel latch
groove_rect(L_SIDE, -10.2, 10.2, u + 54.2, u + 75.6); screws_rect(L_SIDE, -10.2, 10.2, u + 54.2, u + 75.6)
groove_rect(R_SIDE, -10.2, 10.2, u + 5.5, u + 49.0); screws_rect(R_SIDE, -10.2, 10.2, u + 5.5, u + 49.0)
louvres(R_SIDE, -8.2, -2.0, u + 9.0, u + 24.0); louvres(R_SIDE, 6.0, 8.6, u + 9.0, u + 24.0)
stencil(R_SIDE, 'R-06', -6.6, u + 72.0, 2.6, GRAPHITE)
groove_rect(BACK, -14.2, 10.2, u + 5.5, u + 49.0); screws_rect(BACK, -14.2, 10.2, u + 5.5, u + 49.0)
louvres(BACK, -13.6, 9.6, u + 63.5, u + 74.5, pitch=1.0)
stencil(FRONT, 'R-06', 2.0, u + 69.6, 5.2, GRAPHITE, emboss=0.0)
stencil(FRONT, '维修单元', 2.0, u + 62.8, 1.7, GRAPHITE)
for b0, b1 in ((u + 6.8, u + 18.2), (u + 21.8, u + 33.2), (u + 36.8, u + 48.2)):
    groove_rect(FRONT, -8.3, 12.3, b0 - 0.9, b1 + 1.8, w=0.1, d=0.03)
for e in ISL:                                                             # cavities read darker than the shell
    if e['part'] == 'trunk_body' and e['sub'] not in (L_SIDE[len(TB):], R_SIDE[len(TB):], BACK[len(TB):], FRONT[len(TB):], 'pz+111.400', 'nz+35.200'):
        sl, m, s, t = isl_view(e['key']); BC[sl][m] *= 0.62; RO[sl][m] = 0.6
# drawers: numbers left of the pull, a label recess
for i in (1, 2, 3):
    key = 'drawer_front_%d|px+13.400' % i; zc = u + (6.4, 21.4, 36.4)[i - 1] + 6.8
    stencil(key, '0%d' % i, -5.6, zc + 0.1, 2.4, GRAPHITE); stencil(key, '备件', 8.9, zc + 0.05, 1.3, GRAPHITE)
    groove_rect(key, -7.2, 11.2, zc - 5.9, zc + 5.9, w=0.1, d=0.025)
stencil('status_plate|py+15.200', 'R-06', 0.0, u + 67.2, 2.4, (0.12, 0.12, 0.13))
stencil('status_plate|py+15.200', '状态', 0.0, u + 59.9, 1.1, (0.12, 0.12, 0.13))
# sensor head: rear vents, seams, side tag
SB = 'sensor_body|'
louvres(SB + 'pz+151.600', -7.5, 4.0, -3.4, 6.4, pitch=0.8, depth=0.06) if (SB + 'pz+151.600') in KEY else None
for k_ in keys_like('sensor_body', lambda x: x[:2] in ('py', 'ny')):
    groove_line(k_, -10.0, 144.2, 10.0, 144.2, w=0.1, d=0.03)
# chassis: deck band and bolt circle, guards hazard, lift points amber
DK = 'deck|s:s'
if DK in KEY:
    sl, m, s, t = isl_view(DK); e = ISL[KEY[DK]]
    band = m & (t > e['tmin'] + 4.95) & (t < e['tmin'] + 5.75); BC[sl][band] = AMBER; RO[sl][band] = 0.42
    for kk in range(16):
        groove_line(DK, kk * 2 * math.pi * 27.0 / 16, e['tmin'] + 2.95, kk * 2 * math.pi * 27.0 / 16, e['tmin'] + 4.7, w=0.1, d=0.03)
if 'deck|d:d1' in KEY:
    for kk in range(24):
        a = 2 * math.pi * (kk + 0.5) / 24; screw('deck|d:d1', 24.6 * math.cos(a), 24.6 * math.sin(a), r=0.36)
for k in range(4):
    sub = ('px+26.400', 'nx-26.400', 'py+26.400', 'ny-26.400')[k]; key = 'guard_%d|%s' % (k, sub)
    if key in KEY:
        e = ISL[KEY[key]]; hazard(key, e['smin'], e['smin'] + e['w'], e['tmin'] + 9.5, e['tmin'] + e['h'])
for key in keys_like('lift_point', 'd:d1'):
    paint_area(key, lambda s, t: (s * s + t * t > 1.0) & (s * s + t * t < 1.55 ** 2), AMBER, 0.42)
for key in keys_like('collar', 'pz+37.400'):
    e = ISL[KEY[key]]
    for kk in range(10):
        screw(key, e['smin'] + 1.3 + kk * (e['w'] - 2.6) / 9, e['tmin'] + 1.2, r=0.32); screw(key, e['smin'] + 1.3 + kk * (e['w'] - 2.6) / 9, e['tmin'] + e['h'] - 1.2, r=0.32)
# pocket rim: hazard on the top face (pinch point when the head descends)
for key in keys_like('pocket_rim', lambda x: x.startswith('pz')):
    e = ISL[KEY[key]]; hazard(key, e['smin'], e['smin'] + e['w'], e['tmin'], e['tmin'] + e['h'], period=1.6)
# mast stage 1: graduation marks (short every 2 cm, long every 10 cm) on the front quarter
for key in keys_like('mast_stage1', 's:s'):
    sl, m, s, t = isl_view(key); e = ISL[KEY[key]]; rr = 4.4
    z = t - e['tmin']; ph = np.abs(((z + 1.0) % 2.0) - 1.0); longm = np.abs(((z + 5.0) % 10.0) - 5.0) < 0.06
    front = np.abs(((s / rr) + math.pi) % (2 * math.pi) - math.pi) < np.where(longm, 0.55, 0.3)
    g = m & front & ((ph < 0.05) | longm); BC[sl][g] = (0.15, 0.15, 0.16); ME[sl][g] = 0.0; RO[sl][g] = 0.5
# wheels: dished disc with five recessed windows, one amber spoke on the outer face; tyre chevron tread
for nm, sx, sy in (('fl', 1, 1), ('fr', 1, -1), ('bl', -1, 1), ('br', -1, -1)):
    for side in ('discA', 'discB'):
        key = 'wheel_disc_%s|d:%s' % (nm, side)
        if key not in KEY:
            continue
        sl, m, s, t = isl_view(key); r = np.hypot(s, t); a = np.arctan2(t, s)
        win = m & (r > 5.2) & (r < 6.9) & (np.abs(((a * 5 / (2 * math.pi)) % 1.0) - 0.5) < 0.28)
        H[sl][win] -= 0.12; CAV[sl][win] *= 0.6; BC[sl][win] *= 0.55
        outer = (side == 'discA') == (sy > 0)
        if outer:
            mk = m & (r > 4.9) & (r < 7.05) & (np.abs(np.angle(np.exp(1j * (a - 0.0)))) < 0.11); BC[sl][mk] = AMBER; ME[sl][mk] = 0.0; RO[sl][mk] = 0.45
for key in keys_like('tyre', 's:tread'):
    sl, m, s, t = isl_view(key); e = ISL[KEY[key]]; tc = e['tmin'] + e['h'] / 2
    ph = (s - 0.42 * np.abs(t - tc)) % 1.9
    g = m & (ph < 0.32) & (np.abs(t - tc) < e['h'] * 0.42)
    H[sl][g] -= 0.1 * np.sin(np.pi * ph[g] / 0.32); CAV[sl][g] *= 0.7
for key in keys_like('tyre', lambda x: x in ('s:swa', 's:swb')):
    sl, m, s, t = isl_view(key); H[sl][m] += 0.01 * np.sin(2 * np.pi * t[m] / 0.6)
# grips and holsters: knurl / ribs
for key in keys_like('handle_bar', 's:s') + keys_like('tool_grip', 's:s'):
    sl, m, s, t = isl_view(key); H[sl][m] += 0.025 * (np.sin(2 * np.pi * (s[m] + t[m]) / 0.45) * np.sin(2 * np.pi * (s[m] - t[m]) / 0.45))
for key in keys_like('holster', 's:s'):
    sl, m, s, t = isl_view(key); H[sl][m] += 0.02 * np.sin(2 * np.pi * s[m] / 0.8)
# arm links: seams near the ends and a pair of screws
for key in keys_like('upper_link', lambda x: x[:2] in ('px', 'nx', 'py', 'ny')) + keys_like('fore_link', lambda x: x[:2] in ('px', 'nx', 'py', 'ny')):
    e = ISL[KEY[key]]
    for tt in (e['tmin'] + 3.0, e['tmin'] + e['h'] - 3.0):
        groove_line(key, e['smin'] + 0.4, tt, e['smin'] + e['w'] - 0.4, tt, w=0.09, d=0.025)
    if e['w'] > 3.5:
        screw(key, e['smin'] + e['w'] / 2, e['tmin'] + 1.6, r=0.3); screw(key, e['smin'] + e['w'] / 2, e['tmin'] + e['h'] - 1.6, r=0.3)
# hubs: bolt circles on the outer discs
for key in keys_like('shoulder_hub', 'd:d1') + keys_like('elbow_hub', 'd:d1') + keys_like('arm_boss', 'd:d1') + keys_like('wrist_hub', 'd:d1'):
    e = ISL[KEY[key]]; rr = (e['w'] / 2) * 0.68
    for kk in range(6):
        a = 2 * math.pi * kk / 6; screw(key, rr * math.cos(a), rr * math.sin(a), r=0.3, slot=False)
# glass: smooth lenses with a darker iris and a faint coating tint toward the rim
for key in keys_like('thermal_lens', 'd:d1') + keys_like('range_lens', 'd:d1'):
    sl, m, s, t = isl_view(key); r = np.hypot(s, t); rr = r / max(float(r[m].max()), 1e-6)
    BC[sl][m] = (np.array(PAL['glass'][0]) * (0.55 + 0.45 * np.clip(rr[m], 0, 1))[:, None] + np.array((0.0, 0.012, 0.02)) * rr[m][:, None]).astype(np.float32)

# ---------------------------------------------------------------- wear and grime (restrained)
AO = np.load(os.path.join(W, 'ao.npy')).astype(np.float32)
Z = POS[:, :, 2]; low = np.clip((45.0 - Z) / 35.0, 0.0, 1.0)
wearable = coat & CHAMFER
chip = fbm(SR / 1.2 + ISEED * 0.7, TR / 1.2, 59)
wear = wearable & (chip > 0.76 - 0.14 * low)
BC[wear] = WORN; ME[wear] = 1.0; RO[wear] = 0.36; H[wear] -= 0.004
BC[FILLED] *= (0.9 + 0.1 * AO[FILLED])[:, None]
dirt = (0.10 * (1.0 - AO) * low + 0.05 * low * fbm(SR / 3.0, TR / 3.0, 71)) * FILLED
BC = BC * (1 - dirt[..., None]) + np.array((0.25, 0.23, 0.2), np.float32) * dirt[..., None]
up = FILLED & coat & (NRM[:, :, 2] > 0.85)
BC[up] = BC[up] * 0.96 + np.array((0.62, 0.6, 0.56), np.float32) * 0.04
RO = np.clip(RO + 0.06 * dirt, 0.04, 0.95)
print('layers', peak_mb(), flush=True)

# ---------------------------------------------------------------- normal map, AO channel, gutters, save
KPXm = np.where(KPX > 0, KPX, 1.0)
NM = TX.height_to_normal_dx(H.astype(np.float64), 1.0, same=ID)            # gradient per texel, scaled below by the island's px / cm
gx = -NM[:, :, 0] / NM[:, :, 2]; gy = NM[:, :, 1] / NM[:, :, 2]            # dH per texel (DX: +dH/dv in green)
gx, gy = gx * KPXm, gy * KPXm
NM = np.stack([-gx, gy, np.ones_like(gx)], -1); NM /= np.linalg.norm(NM, axis=-1, keepdims=True)
AOC = np.clip(AO * CAV, 0.0, 1.0)


def dilate(arr, mask, it=18):
    a = arr.copy(); m = mask.copy()
    for _ in range(it):
        acc = np.zeros_like(a, dtype=np.float32); cnt = np.zeros(m.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            mm = np.roll(np.roll(m, dy, 0), dx, 1); aa = np.roll(np.roll(a, dy, 0), dx, 1)
            acc += aa * (mm[..., None] if a.ndim == 3 else mm); cnt += mm
        new = (~m) & (cnt > 0)
        if a.ndim == 3:
            a[new] = acc[new] / cnt[new][:, None]
        else:
            a[new] = acc[new] / cnt[new]
        m = m | new
    return a, m


BCd, mm = dilate(BC, FILLED); BCd[~mm] = (0.5, 0.5, 0.5)
NMd, mm = dilate(NM.astype(np.float32), FILLED); NMd[~mm] = (0.0, 0.0, 1.0); NMd /= np.linalg.norm(NMd, axis=-1, keepdims=True)
ORM = np.stack([AOC, np.clip(RO, 0.0, 1.0), np.clip(ME, 0.0, 1.0)], -1).astype(np.float32)
ORMd, mm = dilate(ORM, FILLED); ORMd[~mm] = (1.0, 0.5, 0.0)
flip = lambda a: np.ascontiguousarray(a[::-1])                             # Y up -> image rows down
Image.fromarray(flip(np.clip(np.round(BCd * 255), 0, 255).astype(np.uint8)), 'RGB').save(os.path.join(OUT, 'T_RobotA_BaseColor.png'), optimize=True)
Image.fromarray(flip(TX.encode_normal(NMd)), 'RGB').save(os.path.join(OUT, 'T_RobotA_Normal.png'), optimize=True)
Image.fromarray(flip(np.clip(np.round(ORMd * 255), 0, 255).astype(np.uint8)), 'RGB').save(os.path.join(OUT, 'T_RobotA_ORM.png'), optimize=True)
# UV layout preview (island borders) for the boards
edge = FILLED & ((np.roll(ID, 1, 0) != ID) | (np.roll(ID, -1, 0) != ID) | (np.roll(ID, 1, 1) != ID) | (np.roll(ID, -1, 1) != ID))
lay = np.full((S, S, 3), 24, np.uint8); lay[FILLED] = (np.clip(BCd[FILLED] * 255 * 0.55, 0, 255)).astype(np.uint8); lay[edge] = (240, 200, 90)
Image.fromarray(flip(lay), 'RGB').save(os.path.join(W, 'uv-layout.png'))
stats = {'size': S, 'coveredTexels': int(FILLED.sum()), 'chamferTexels': int(CHAMFER.sum()), 'wornTexels': int(wear.sum()),
         'paintMeans': {pn: {'baseColor': [round(float(x), 4) for x in BCd[PNT == pi].mean(0)], 'roughness': round(float(ORMd[PNT == pi][:, 1].mean()), 4),
                             'metallic': round(float(ORMd[PNT == pi][:, 2].mean()), 4)} for pi, pn in enumerate(PAINTS) if (PNT == pi).any()},
         'palette': {k: {'baseColorSRGB': v[0], 'roughness': v[1], 'metallic': v[2]} for k, v in PAL.items()},
         'aoMean': round(float(AO[FILLED].mean()), 4), 'memoryCap': {'bytes': CAP_BYTES, 'applied': CAPPED}, 'peakWorkingSetMB_peakCommitMB': peak_mb()}
json.dump(stats, open(os.path.join(W, 'texture-stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('R006P1_TEXTURES_OK', json.dumps({k: stats[k] for k in ('coveredTexels', 'wornTexels', 'peakWorkingSetMB_peakCommitMB')}), flush=True)
