# ART-GP-010-P0 (Claude, MAIN244): K-01 self-defence turret mechanism greybox - parts, joints and stow kinematics. numpy only, no Blender,
# so the Blender build, the motion study and the checker all use the same geometry.
# Frames: everything here is the right-handed Blender build frame B (cm, +X forward, +Y PORT, +Z up). UE ship / site frames are the mirror
# (+Y starboard): UE = (x, -y, z). Joint angles are given in the UE senses the contract asks for:
#   yaw   about +Z: positive turns +X toward UE +Y (starboard)          = right-hand rotation about B +Z by -yaw
#   arm   about Y : positive turns +X toward +Z (UE pitch / nose-up)   = right-hand rotation about B +Y by -angle
#   pitch about Y : same sense as arm; barrel elevation e = arm + pitch
# Mechanism (one design, two candidate sites):
#   base     stationary site adapter: conformal plinth (bottom follows the current roof + 1 cm, built per site in k01d_site.py) + fixed
#            slewing-ring outer race (r 60-80, z -1..9, embedded 1 cm in the plinth top).
#   yaw      turntable drum (r 72, z 9.5-17, 0.5 cm bearing gap over the race), two hinge brackets, barrel rest.
#   arm      elevating yoke: two side arms (hinge z 30 -> tip, 70 cm), driven in step from the brackets; folds 90 deg aft to stow.
#   carrier  pitch cradle with trunnion stubs at the arm tips (0.5 cm to the arm faces).
#   barrels  twin barrels on the carrier (rigid; collars embedded 4 cm in the carrier front); muzzle markers at x 180.
# Stow S in [0, 1] (0 deployed, 1 stowed): S 0..0.3 blends yaw and elevation from the aim held when S left 0 to (0, 0); S 0.3..1 folds the
# arm 0 -> 90 deg aft while the pitch joint holds the barrels level (pitch = -arm). Smoothstep in both phases: continuous, reversible.
import math
import numpy as np

MAT = ('M_K01Def_Grey', 'M_K01Def_Dark')
SEG = 32                                   # round parts
P = dict(
    raceRin=60.0, raceRout=80.0, raceZ0=-1.0, raceZ1=9.0,
    yawZ=9.5, drumR=72.0, drumSealZ=11.5, drumTop=17.0,
    hingeZ=30.0, armL=70.0, armHalfW=7.0, armY=(23.0, 30.0), bossR=9.0,
    bracketY=(31.0, 38.0), bracketR=10.0, bracketX=10.0,
    restX=(60.0, 72.0), restY=17.0, restTop=24.8,
    carrierY=21.0, stubY=22.5, stubR=6.0, carrierProfile=[(-22.0, -12.0), (38.0, -12.0), (38.0, 6.0), (28.0, 12.0), (-30.0, 12.0), (-30.0, -4.0)],
    barrelY=9.5, barrelProfile=[(34.0, 6.5), (52.0, 6.5), (54.0, 4.2), (166.0, 4.2), (168.0, 5.6), (180.0, 5.6)], boreR=2.2, boreDepth=4.0, muzzleX=180.0,
    plinthR=86.0, plinthRings=4, plinthClear=1.0, plinthMinT=4.0,
)
LIMITS = dict(yaw=(-175.0, 175.0), elevation=(-5.0, 75.0), arm=(0.0, 90.0), pitch=(-90.0, 75.0), stowSplit=0.3)
READY = dict(yaw=0.0, elevation=0.0, arm=0.0, pitch=0.0)
STOWED = dict(yaw=0.0, elevation=0.0, arm=90.0, pitch=-90.0)


class Shell:
    def __init__(self, V, F, M, name):
        self.V = np.asarray(V, float); self.F = [tuple(int(i) for i in f) for f in F]; self.M = list(M); self.name = name


# ---------------------------------------------------------------- primitives (outward normals; polygons convex or triangles)
def lathe(profile, axis_origin, axis, n=SEG, mats=None, cap0=None, cap1=None, closed=False, name='lathe'):
    """Revolve (s, r) profile points about an axis (unit 'x' / 'y' / 'z' through axis_origin). Bands between consecutive points are quads;
    cap0 / cap1 give the material of the n-gon caps at the first / last point (None: no cap, the profile must close itself)."""
    o = np.asarray(axis_origin, float); ax = {'x': 0, 'y': 1, 'z': 2}[axis]; u, w = [(1, 2), (2, 0), (0, 1)][ax]
    V, F, M = [], [], []
    for s, r in profile:
        for k in range(n):
            t = 2 * math.pi * (k + 0.5) / n; p = o.copy(); p[ax] += s; p[u] += r * math.cos(t); p[w] += r * math.sin(t); V.append(p)
    m = len(profile); seg = m if closed else m - 1
    for i in range(seg):
        j = (i + 1) % m
        for k in range(n):
            k2 = (k + 1) % n; F.append((i * n + k, i * n + k2, j * n + k2, j * n + k)); M.append(mats[i] if mats else 0)
    if cap0 is not None:
        F.append(tuple(range(n))[::-1]); M.append(cap0)
    if cap1 is not None:
        F.append(tuple((m - 1) * n + k for k in range(n))); M.append(cap1)
    return orient(Shell(V, F, M, name))


def prism(profile, plane, a0, a1, mats=None, name='prism'):
    """Convex 2D profile (counter-clockwise or not) in plane 'xz' (extruded along y), 'xy' (along z) or 'yz' (along x) between a0 and a1."""
    ia, ib, ic = {'xz': (0, 2, 1), 'xy': (0, 1, 2), 'yz': (1, 2, 0)}[plane]; n = len(profile); V = []
    for c in (a0, a1):
        for a, b in profile:
            p = np.zeros(3); p[ia], p[ib], p[ic] = a, b, c; V.append(p)
    F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    M = mats if mats else [0] * len(F)
    return orient(Shell(V, F, M, name))


def box(x, y, z, mats=None, name='box'):
    """mats: dict face -> material for faces 'x0','x1','y0','y1','z0','z1'"""
    V = [(x[i], y[j], z[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    idx = lambda i, j, k: i * 4 + j * 2 + k
    F = {'x0': (idx(0, 0, 0), idx(0, 0, 1), idx(0, 1, 1), idx(0, 1, 0)), 'x1': (idx(1, 0, 0), idx(1, 1, 0), idx(1, 1, 1), idx(1, 0, 1)),
         'y0': (idx(0, 0, 0), idx(1, 0, 0), idx(1, 0, 1), idx(0, 0, 1)), 'y1': (idx(0, 1, 0), idx(0, 1, 1), idx(1, 1, 1), idx(1, 1, 0)),
         'z0': (idx(0, 0, 0), idx(0, 1, 0), idx(1, 1, 0), idx(1, 0, 0)), 'z1': (idx(0, 0, 1), idx(1, 0, 1), idx(1, 1, 1), idx(0, 1, 1))}
    return orient(Shell(V, list(F.values()), [(mats or {}).get(k, 0) for k in F], name))


def arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def hull2d(pts):
    P_ = sorted(set((round(a, 9), round(b, 9)) for a, b in pts)); lo, up = [], []
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    for p in P_:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 1e-12:
            lo.pop()
        lo.append(p)
    for p in reversed(P_):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 1e-12:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def tris_of(F):
    T = []
    for f in F:
        T += [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)]
    return np.array(T, int)


def signed_volume(V, F):
    T = tris_of(F); P_ = V[T]
    return float(np.einsum('ij,ij->i', P_[:, 0], np.cross(P_[:, 1], P_[:, 2])).sum() / 6.0)


def orient(sh):
    if signed_volume(sh.V, sh.F) < 0:
        sh.F = [tuple(f[::-1]) for f in sh.F]
    return sh


# ---------------------------------------------------------------- parts (local frames, pivot at the origin)
def part_yaw():
    """pivot: yaw axis at the race top + 0.5 (z 9.5 in the base frame); local z = base z - 9.5"""
    z0 = P['yawZ']; S = []
    S.append(lathe([(0.0, P['drumR']), (P['drumSealZ'] - z0, P['drumR']), (P['drumTop'] - z0, P['drumR'])], (0, 0, 0), 'z', mats=[1, 0], cap0=1, cap1=0, name='drum'))
    prof = hull2d([(-P['bracketX'], 16.0 - z0), (P['bracketX'], 16.0 - z0)] + arc(0.0, P['hingeZ'] - z0, P['bracketR'], 0, 180, 12))
    for sgn in (1, -1):
        y0, y1 = sorted((sgn * P['bracketY'][0], sgn * P['bracketY'][1]))
        S.append(prism(prof, 'xz', y0, y1, name='bracket_%s' % ('port' if sgn > 0 else 'stbd')))
    S.append(box(P['restX'], (-P['restY'], P['restY']), (16.0 - z0, P['restTop'] - z0), mats={'z1': 1}, name='barrel_rest'))
    return S


def part_arm():
    """pivot: hinge axis (z 30 in the base frame); arm direction +Z, tip at z = armL. Two side arms tapering from a hinge boss (r 9) to the
    tip (half-width 7), driven in step by the actuators in the hinge brackets. No cross tube: any member between the arms inside the barrels'
    width is crossed by the level barrels while the arm folds (design iteration 1 hit it at arm ~82 deg)."""
    L, hw = P['armL'], P['armHalfW']
    prof = hull2d(arc(0.0, 0.0, P['bossR'], 0, 360, 20) + arc(0.0, L, hw, 0, 180, 10))
    S = []
    for sgn in (1, -1):
        y0, y1 = sorted((sgn * P['armY'][0], sgn * P['armY'][1]))
        S.append(prism(prof, 'xz', y0, y1, name='arm_%s' % ('port' if sgn > 0 else 'stbd')))
    return S


def part_carrier():
    """pivot: pitch (trunnion) axis at the arm tip"""
    S = [prism(P['carrierProfile'], 'xz', -P['carrierY'], P['carrierY'], name='cradle')]
    for sgn in (1, -1):
        a, b = sorted((sgn * (P['carrierY'] - 1.0), sgn * P['stubY']))
        S.append(lathe([(a, P['stubR']), (b, P['stubR'])], (0, 0, 0), 'y', n=20, mats=[0], cap0=1 if sgn < 0 else 0, cap1=1 if sgn > 0 else 0, name='trunnion_%s' % ('port' if sgn > 0 else 'stbd')))
    return S


def part_barrels():
    """pivot: the carrier pivot (rigid child); muzzles at x 180, y +-9.5 (B frame: + = port)"""
    S = []
    prof = list(P['barrelProfile']) + [(P['muzzleX'], P['boreR']), (P['muzzleX'] - P['boreDepth'], P['boreR'])]
    mats = [0] * (len(P['barrelProfile']) - 1) + [0, 1]
    for sgn in (1, -1):
        S.append(lathe(prof, (0, sgn * P['barrelY'], 0), 'x', n=16, mats=mats, cap0=0, cap1=1, name='barrel_%s' % ('port' if sgn > 0 else 'stbd')))
    return S


def part_base_race():
    return [lathe([(P['raceZ0'], P['raceRin']), (P['raceZ0'], P['raceRout']), (P['raceZ1'], P['raceRout']), (P['raceZ1'], P['raceRin'])], (0, 0, 0), 'z',
                  mats=[0, 0, 0, 1], closed=True, name='race')]


def plinth_grid():
    """polar grid of the conformal plinth bottom: centre + rings; returns (xy (n, 2), triangles (m, 3), perimeter index list)"""
    R, nr = P['plinthR'], P['plinthRings']; xy = [(0.0, 0.0)]
    for i in range(1, nr + 1):
        r = R * i / nr
        for k in range(SEG):
            t = 2 * math.pi * (k + 0.5) / SEG; xy.append((r * math.cos(t), r * math.sin(t)))
    ring = lambda i, k: 1 + (i - 1) * SEG + (k % SEG)
    T = [(0, ring(1, k + 1), ring(1, k)) for k in range(SEG)]
    for i in range(1, nr):
        for k in range(SEG):
            a, b, c, d = ring(i, k), ring(i, k + 1), ring(i + 1, k + 1), ring(i + 1, k)
            T += [(a, b, c), (a, c, d)]
    return np.array(xy), np.array(T, int), [ring(nr, k) for k in range(SEG)]


def plinth_shell(bottom_z):
    """conformal plinth: bottom z per grid vertex (site frame, mounting plane z 0), top n-gon at z 0. Bottom triangles kept as computed."""
    xy, T, per = plinth_grid(); n = len(xy)
    V = [(x, y, z) for (x, y), z in zip(xy, bottom_z)] + [(xy[i][0], xy[i][1], 0.0) for i in per]
    F = [tuple(t) for t in T]                                              # grid triangles already face down
    top = list(range(n, n + SEG)); F.append(tuple(top))
    for k in range(SEG):
        a, b = per[k], per[(k + 1) % SEG]; F.append((a, b, n + (k + 1) % SEG, n + k))
    sh = Shell(V, F, [0] * len(F), 'plinth')
    return orient(sh)


def parts(bottom_z=None):
    """part id -> list of shells (local frame). bottom_z: per-site conformal plinth heights (None: a flat 4 cm plate for the turret-only view)."""
    xy, _, _ = plinth_grid()
    bz = np.full(len(xy), -P['plinthMinT']) if bottom_z is None else np.asarray(bottom_z, float)
    return {'base': [plinth_shell(bz)] + part_base_race(), 'yaw': part_yaw(), 'arm': part_arm(), 'carrier': part_carrier(), 'barrels': part_barrels()}


ORDER = ('base', 'yaw', 'arm', 'carrier', 'barrels')
PARENT = {'base': None, 'yaw': 'base', 'arm': 'yaw', 'carrier': 'arm', 'barrels': 'carrier'}
OFFSET = {'base': (0.0, 0.0, 0.0), 'yaw': (0.0, 0.0, P['yawZ']), 'arm': (0.0, 0.0, P['hingeZ'] - P['yawZ']), 'carrier': (0.0, 0.0, P['armL']), 'barrels': (0.0, 0.0, 0.0)}
RIGID_PAIRS = {('carrier', 'barrels')}                                     # designed embedded joint (collars 4 cm in the cradle)


# ---------------------------------------------------------------- kinematics
def smooth(t):
    t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)


def stow_joints(S, aim=(0.0, 0.0)):
    """joint values (UE senses, degrees) for stow S and the aim (yaw, elevation) held when S left 0"""
    sp = LIMITS['stowSplit']; u = smooth(S / sp); w = smooth((S - sp) / (1 - sp))
    yaw = aim[0] * (1 - u); el = aim[1] * (1 - u); arm = 90.0 * w
    return {'yaw': yaw, 'arm': arm, 'pitch': el - arm, 'elevation': el}


def rz(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def ry(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])


def local_rot(pid, j):
    if pid == 'yaw':
        return rz(-j['yaw'])
    if pid == 'arm':
        return ry(-j['arm'])
    if pid == 'carrier':
        return ry(-j['pitch'])
    return np.eye(3)


def world(j):
    """part id -> (R, t) in the site B frame (mounting plane origin) for joint values j"""
    out = {}
    for pid in ORDER:
        R_l, t_l = local_rot(pid, j), np.array(OFFSET[pid])
        if PARENT[pid] is None:
            out[pid] = (R_l, t_l)
        else:
            Rp, tp = out[PARENT[pid]]; out[pid] = (Rp @ R_l, tp + Rp @ t_l)
    return out


def muzzles():
    """barrel-frame muzzle markers (B frame) -> UE names: B +Y = port = UE -Y"""
    x = P['muzzleX']; y = P['barrelY']
    return {'muzzle_l': np.array([x, y, 0.0]), 'muzzle_r': np.array([x, -y, 0.0])}
