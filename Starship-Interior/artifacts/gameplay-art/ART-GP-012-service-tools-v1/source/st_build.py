# ART-GP-012 (Claude, MAIN398): 随船维修工具套件第一批 - the ship's permanent service tool kit, kept apart from the GP-011 consumable 抢修包.
#   case_base       flat clamshell case base (pivot = bottom-face centre): moulded tub, two rubber skids, piano-hinge knuckles along the back
#                   long edge, two draw-latch plates and a fold-flat handle on the front long face, dark foam insert with one pocket per tool
#   case_lid        lid (pivot = hinge centre, axis = UE local X): moulded shell with four raised ribs, the alternate knuckles, latch catches
#   diagnostic      handheld diagnostic unit (pivot = grip centre, sensing end +X, display up +Z): rubber grip boot, hard housing, bezel,
#                   display window (its own UV rect in the Detail slot, no readout baked), keys, yellow sensing nose, lens
#   insulated_tool  insulated pliers (pivot = grip centre, jaws +X): steel head with a riveted joint, orange insulated handles, yellow guards
# Three LODs per part from one parameter table: same pivots, same packing and pockets envelope, same hinge axis. Geometry is written in UE
# local cm (+X forward, +Y right, +Z up); the Blender build frame is UE with y negated and exports like GP-011 / K-01 (axis_forward -Y,
# axis_up Z: node Lcl Rotation (0,0,180), UnitScaleFactor 1), so UE = (file x, -file y, file z) = these design coordinates.
# Usage: blender -b --python st_build.py -- <source dir> <work dir>
import bpy, bmesh, sys, os, json, math, hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon, delaunay_2d_cdt
argv = sys.argv[sys.argv.index('--') + 1:]; SRC, WORK = argv[:2]
S = json.load(open(os.path.join(SRC, 'st_spec.json'), encoding='utf-8'))
TJ = json.load(open(os.path.join(WORK, 'textures', 'textures.json'), encoding='utf-8'))
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for me_ in list(bpy.data.meshes): bpy.data.meshes.remove(me_)
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'


# ------------------------------------------------------------------ geometry core (UE local cm, right-handed numerics; every shell closed)
class M:
    def __init__(s): s.V, s.F, s.Z = [], [], []
    def add(s, pts):
        i0 = len(s.V); s.V += [(float(p[0]), float(p[1]), float(p[2])) for p in pts]; return list(range(i0, i0 + len(pts)))
    def face(s, idx, zone): s.F.append(list(idx)); s.Z.append(zone)
    def orient(s, f0):                                                   # flip the shell built since face f0 if its signed volume is negative
        vol = 0.0
        for f in s.F[f0:]:
            a = Vector(s.V[f[0]])
            for j in range(1, len(f) - 1): vol += a.dot(Vector(s.V[f[j]]).cross(Vector(s.V[f[j + 1]])))
        if vol < 0:
            for k in range(f0, len(s.F)): s.F[k].reverse()
        return vol
    def shift(s, d):
        s.V = [(x - d[0], y - d[1], z - d[2]) for x, y, z in s.V]; return s


def newell(m, f):
    n = Vector((0.0, 0.0, 0.0))
    for i in range(len(f)):
        p, q = m.V[f[i]], m.V[f[(i + 1) % len(f)]]
        n.x += (p[1] - q[1]) * (p[2] + q[2]); n.y += (p[2] - q[2]) * (p[0] + q[0]); n.z += (p[0] - q[0]) * (p[1] + q[1])
    return n


def rrect(w, h, r, k):
    """rounded rectangle, centred, CCW in (u, v); k segments per corner (k 1 = chamfer, 0 = sharp)"""
    if k <= 0 or r <= 0: return [(w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2)]
    r = min(r, w / 2 - 1e-3, h / 2 - 1e-3); pts = []
    for cx, cy, a0 in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)):
        for j in range(k + 1):
            a = math.radians(a0 + 90.0 * j / k); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def loft(m, rings, bands, cap0, cap1):
    f0 = len(m.F); idx = [m.add(r) for r in rings]; n = len(rings[0])
    for i in range(len(rings) - 1):
        a, b = idx[i], idx[i + 1]; z = bands[i] if isinstance(bands, list) else bands
        for j in range(n): m.face((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]), z)
    if cap0: m.face(list(reversed(idx[0])), cap0)
    if cap1: m.face(idx[-1], cap1)
    return m.orient(f0)


def slab(m, cx, cy, z0, z1, w, h, r, k, zone, bev=0.0, top=None, bottom=None):
    P = lambda W, H, R, z: [(cx + u, cy + v, z) for u, v in rrect(W, H, R, k)]
    if bev > 0:
        ri = max(r - bev, 0.3 * r) if r > 0 else 0.0
        rings = [P(w - 2 * bev, h - 2 * bev, ri, z0), P(w, h, r, z0 + bev), P(w, h, r, z1 - bev), P(w - 2 * bev, h - 2 * bev, ri, z1)]
    else:
        rings = [P(w, h, r, z0), P(w, h, r, z1)]
    return loft(m, rings, zone, bottom or zone, top or zone)


def box(m, x0, x1, y0, y1, z0, z1, zone, top=None):
    return slab(m, (x0 + x1) / 2, (y0 + y1) / 2, z0, z1, x1 - x0, y1 - y0, 0.0, 0, zone, top=top)


def _ax(axis, c, t, u, v):
    if axis == 'x': return (t, c[0] + u, c[1] + v)
    if axis == 'y': return (c[0] + u, t, c[1] + v)
    return (c[0] + u, c[1] + v, t)


def cyl(m, axis, c, r, a0, a1, segs, zone, caps=None):
    ring = lambda t: [_ax(axis, c, t, r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    return loft(m, [ring(a0), ring(a1)], zone, caps or zone, caps or zone)


def tub(m, w, h, r, k, zc, b, zr, wall, zf, zone):
    """moulded shell: closed end at zc (edge bevel b), open rim at zr, inner floor zf; walls `wall` thick (lid: zr < zc)"""
    s = 1.0 if zr > zc else -1.0
    P = lambda W, H, R, z: [(u, v, z) for u, v in rrect(W, H, R, k)]
    rings = [P(w - 2 * b, h - 2 * b, max(r - b, 0.3 * r), zc), P(w, h, r, zc + s * b), P(w, h, r, zr),
             P(w - 2 * wall, h - 2 * wall, r - wall, zr), P(w - 2 * wall, h - 2 * wall, r - wall, zf)]
    return loft(m, rings, zone, zone, zone)


def _ofacez(m, f, sz, zone):
    if newell(m, f).z * sz < 0: f = list(reversed(f))
    m.face(f, zone)


def _ofaceout(m, f, ctr, sgn, zone):                                  # sgn +1: away from ctr (outer wall), -1: toward it (pocket wall)
    c = sum((Vector(m.V[i]) for i in f), Vector()) / len(f); d = Vector((c.x - ctr[0], c.y - ctr[1], 0.0))
    if newell(m, f).dot(d) * sgn < 0: f = list(reversed(f))
    m.face(f, zone)


def _in_convex(pt, poly):
    for i in range(len(poly)):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
        if (bx - ax) * (pt[1] - ay) - (by - ay) * (pt[0] - ax) < 0: return False
    return True


def _area(poly): return 0.5 * sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))


def foam(m, outline, z0, z1, pockets, zone):
    """convex outline (CCW 2D) from z0 to z1 with convex pockets [(polygon, floor z)]: one closed shell, each face oriented by rule.
    The holed top is a constrained Delaunay triangulation (scanfill made zero-area triangles from collinear outline / pocket points)."""
    loops2 = [outline] + [p for p, _ in pockets]
    ti = m.add([(x, y, z1) for L in loops2 for x, y in L])
    flat = [Vector((x, y)) for L in loops2 for x, y in L]; faces_in, o = [], 0
    for L in loops2: faces_in.append(list(range(o, o + len(L)))); o += len(L)
    res = delaunay_2d_cdt(flat, [], faces_in, 1, 1e-6, True); vo, fo, ov = res[0], res[2], res[3]
    assert len(vo) == len(flat), 'CDT added or merged vertices'
    idm = [ov[i][0] for i in range(len(vo))]; kept = 0.0
    for f in fo:
        ids = [idm[i] for i in f]; c = (sum(flat[i].x for i in ids) / len(ids), sum(flat[i].y for i in ids) / len(ids))
        if any(_in_convex(c, p) for p, _ in pockets): continue
        kept += abs(_area([flat[i] for i in ids])); _ofacez(m, [ti[i] for i in ids], +1, zone)
    want = _area(outline) - sum(_area(p) for p, _ in pockets)
    assert abs(kept - want) < 1e-6 * want, ('foam top area', kept, want)
    n = len(outline); bot = m.add([(x, y, z0) for x, y in outline])
    for t in tessellate_polygon([[Vector((x, y, z0)) for x, y in outline]]): _ofacez(m, [bot[i] for i in t], -1, zone)
    ctr = (sum(x for x, _ in outline) / n, sum(y for _, y in outline) / n)
    for j in range(n): _ofaceout(m, (ti[j], ti[(j + 1) % n], bot[(j + 1) % n], bot[j]), ctr, +1, zone)
    k = n
    for poly, zf in pockets:
        q = len(poly); hi = ti[k:k + q]; k += q; fl = m.add([(x, y, zf) for x, y in poly])
        pc = (sum(x for x, _ in poly) / q, sum(y for _, y in poly) / q)
        for t in tessellate_polygon([[Vector((x, y, zf)) for x, y in poly]]): _ofacez(m, [fl[i] for i in t], +1, zone)
        for j in range(q): _ofaceout(m, (hi[j], hi[(j + 1) % q], fl[(j + 1) % q], fl[j]), pc, -1, zone)


def support_poly(pts, D, off):
    """the D-direction circumscribing polygon of a point set grown by `off` (contains it; coarser D = larger)"""
    dirs = [(math.cos(2 * math.pi * i / D), math.sin(2 * math.pi * i / D)) for i in range(D)]
    h = [max(p[0] * d[0] + p[1] * d[1] for p in pts) + off for d in dirs]; poly = []
    for i in range(D):
        (a1, b1), c1 = dirs[i], h[i]; (a2, b2), c2 = dirs[(i + 1) % D], h[(i + 1) % D]; det = a1 * b2 - a2 * b1
        poly.append(((c1 * b2 - c2 * b1) / det, (a1 * c2 - a2 * c1) / det))
    return poly


# ------------------------------------------------------------------ design (UE local cm)
XH, YH, RC, WALL = 17.5, 11.4, 1.8, 0.45                                 # case plan 35 x 22.8, corner radius, wall
HY, HZ, HR = -11.70, 6.65, 0.28                                          # hinge axis (outside both back walls) and knuckle radius
BASE_KN = [(-15.0, -9.2), (-2.8, 2.8), (9.2, 15.0)]; LID_KN = [(-9.0, -3.0), (3.0, 9.0)]; LATCH_X = (-11.0, 11.0)
FOAM_Z = (0.75, 5.6); POCKET_OFF = 0.3                                   # foam sole sunk 0.05 into the tub floor (0.8)
DISP = dict(x0=9.3, x1=16.1, y=2.5, z0=4.0, z1=4.36)                     # display window 6.8 x 5.0, 0.4 mm proud of the bezel (4.32)
DIAG_ST = [(0.00, 6.2, 3.0, 1.2), (0.45, 7.0, 3.6, 1.4), (6.00, 7.0, 3.6, 1.4), (7.40, 8.6, 4.2, 1.6), (17.00, 8.6, 4.2, 1.6), (18.60, 6.4, 3.4, 1.4),
           (20.20, 3.6, 2.6, 1.0), (21.00, 3.0, 2.2, 0.9)]
DIAG_BANDS = ['rubber', 'rubber', 'rubber', 'housing', 'housing', 'yellow', 'yellow']; DIAG_PIVOT = (3.225, 0.0, 2.1)
PL_H = [(-9.80, 2.45, 1.10, 1.00, 0.45), (-9.30, 2.45, 1.55, 1.35, 0.60), (-5.00, 2.10, 1.55, 1.35, 0.60), (-1.20, 1.45, 1.45, 1.30, 0.60), (1.00, 0.85, 1.30, 1.20, 0.55)]
PL_N = [(0.60, 2.6, 1.10, 0.35), (2.20, 2.9, 1.15, 0.40), (4.60, 2.9, 1.15, 0.40), (6.40, 2.1, 1.05, 0.35), (9.80, 1.25, 0.95, 0.30), (12.00, 0.60, 0.70, 0.20)]
PL_PIVOT = (-4.40, 0.0, 0.0)
PACK = {'diagnostic': (-7.0, 4.85, 4.15), 'insulated_tool': (-5.0, -5.6, 5.25)}; FLOOR = {'diagnostic': 2.0, 'insulated_tool': 4.2}; LIFT = 12.0
OPEN_SAFE, SWEEP_MAX, REMOVE_AT = 105.0, 130.0, 100.0
LODS = {0: dict(kc=6, kr=4, rib=4, cyl=20, kd=6, lens=24, bezel=True, btn=16, kp=4, cyl2=28, pin=16, D=40),
        1: dict(kc=3, kr=2, rib=2, cyl=12, kd=3, lens=12, bezel=True, btn=0, kp=2, cyl2=14, pin=0, D=20),
        2: dict(kc=1, kr=0, rib=0, cyl=6, kd=1, lens=6, bezel=False, btn=-1, kp=1, cyl2=8, pin=0, D=8)}


def diagnostic(P):
    m = M(); k = P['kd']
    loft(m, [[(x, u, 2.1 + v) for u, v in rrect(w, h, r, k)] for x, w, h, r in DIAG_ST], DIAG_BANDS, 'rubber', 'dark')
    cyl(m, 'x', (0.0, 2.1), 0.75, 20.85, 21.15, P['lens'], 'lens')
    if P['bezel']: box(m, 9.0, 16.4, -2.65, 2.65, 3.95, 4.32, 'dark')
    box(m, DISP['x0'], DISP['x1'], -DISP['y'], DISP['y'], DISP['z0'], DISP['z1'], 'dark', top='display')   # top face = the display surface
    if P['btn'] > 0:
        for yb in (-1.6, 0.0, 1.6): cyl(m, 'z', (8.3, yb), 0.42, 4.05, 4.42, P['btn'], 'dark')
    elif P['btn'] == 0: box(m, 7.85, 8.75, -2.2, 2.2, 4.05, 4.35, 'dark')
    return m.shift(DIAG_PIVOT)


def pliers(P):
    m = M(); k = P['kp']
    for sy in (1, -1):
        pts = [(x, sy * y) for x, y, *_ in PL_H]; rings = []
        for i, (x, y, w, h, r) in enumerate(PL_H):
            a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]; t = Vector((b[0] - a[0], b[1] - a[1])).normalized(); n = Vector((-t.y, t.x))
            rings.append([(x + u * n.x, sy * y + u * n.y, v) for u, v in rrect(w, h, r, k)])
        loft(m, rings, 'orange', 'orange', 'orange')
        slab(m, 1.15, sy * 1.19, -1.0, 1.0, 0.7, 2.22, 0.3, k, 'yellow')    # insulation guard, 0.16 cm apart at the centre line
    loft(m, [[(x, u, v) for u, v in rrect(w, h, r, k)] for x, w, h, r in PL_N], 'steel', 'steel', 'steel')
    cyl(m, 'z', (3.4, 0.0), 1.25, -0.72, 0.72, P['cyl2'], 'steel')
    if P['pin']: cyl(m, 'z', (3.4, 0.0), 0.35, -0.80, 0.80, P['pin'], 'metal')
    return m.shift(PL_PIVOT)


def case_lid(P):
    m = M(); k = P['kc']
    tub(m, 2 * XH, 2 * YH, RC, k, 9.65, 0.5, 6.7, WALL, 9.2, 'shell')
    for yc in (-7.6, -2.6, 2.6, 7.6): slab(m, 0.0, yc, 9.6, 9.92, 27.0, 1.1, 0.5, P['rib'], 'shell')
    for x0, x1 in LID_KN:
        cyl(m, 'x', (HY, HZ), HR, x0, x1, P['cyl'], 'metal'); box(m, x0 + 0.3, x1 - 0.3, HY + 0.08, -11.30, 6.68, 7.35, 'metal')
    for xc in LATCH_X: box(m, xc - 1.1, xc + 1.1, 11.30, 11.62, 6.95, 7.45, 'metal')
    return m.shift((0.0, HY, HZ))


def case_base(P, pockets):
    m = M(); k = P['kc']
    tub(m, 2 * XH, 2 * YH, RC, k, 0.35, 0.6, 6.6, WALL, 0.8, 'shell')
    for sy in (-1, 1): slab(m, 0.0, sy * 8.5, 0.0, 0.42, 31.0, 1.4, 0.6, P['kr'], 'rubber')
    for x0, x1 in BASE_KN:
        cyl(m, 'x', (HY, HZ), HR, x0, x1, P['cyl'], 'metal'); box(m, x0 + 0.3, x1 - 0.3, HY + 0.08, -11.30, 5.95, 6.62, 'metal')
    for xc in LATCH_X:
        box(m, xc - 1.4, xc + 1.4, 11.30, 11.75, 4.7, 5.6, 'metal'); box(m, xc - 1.3, xc + 1.3, 11.66, 11.92, 4.9, 7.6, 'metal')
    for x0, x1 in ((5.65, 6.75), (-6.75, -5.65)): box(m, x0, x1, 11.30, 11.85, 2.3, 3.5, 'metal')
    prof = rrect(0.5, 1.1, 0.22, P['kr']); loft(m, [[(x, 11.67 + u, 2.9 + v) for u, v in prof] for x in (-6.2, 6.2)], 'rubber', 'rubber', 'rubber')
    ol = rrect(2 * (XH - WALL - 0.1), 2 * (YH - WALL - 0.1), RC - WALL - 0.1, k)
    foam(m, ol, FOAM_Z[0], FOAM_Z[1], pockets, 'foam')
    return m


# ------------------------------------------------------------------ build the three LODs
PARTS = ['case_base', 'case_lid', 'diagnostic', 'insulated_tool']
NAMES = {'case_base': 'SM_ServiceTools_CaseBase', 'case_lid': 'SM_ServiceTools_CaseLid', 'diagnostic': 'SM_ServiceTools_Diagnostic', 'insulated_tool': 'SM_ServiceTools_InsulatedTool'}
TOOLS0 = {'diagnostic': diagnostic(LODS[0]), 'insulated_tool': pliers(LODS[0])}
FOOT = {t: [(x + PACK[t][0], y + PACK[t][1]) for x, y, _ in TOOLS0[t].V] for t in TOOLS0}      # LOD0 footprints in the case (largest)
GEO, POCKETS = {}, {}
for L, P in LODS.items():
    POCKETS[L] = {t: support_poly(FOOT[t], P['D'], POCKET_OFF) for t in FOOT}
    GEO[L] = {'case_base': case_base(P, [(POCKETS[L][t], FLOOR[t]) for t in ('diagnostic', 'insulated_tool')]), 'case_lid': case_lid(P),
              'diagnostic': TOOLS0['diagnostic'] if L == 0 else diagnostic(P), 'insulated_tool': TOOLS0['insulated_tool'] if L == 0 else pliers(P)}


# ------------------------------------------------------------------ materials (one shared 1K set for both slots)
TEXD = os.path.join(WORK, 'textures')
def img(key, colorspace):
    im = bpy.data.images.load(os.path.join(TEXD, TJ['files'][key]), check_existing=True); im.colorspace_settings.name = colorspace; return im
def make_mat(name):                          # plain slot material at FBX export (no texture objects in the FBX); textures wired after export
    mt = bpy.data.materials.new(name); mt.use_nodes = True; return mt
def add_textures(mt):
    nt = mt.node_tree; bsdf = nt.nodes['Principled BSDF']; L_ = nt.links.new
    tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = img('BaseColor', 'sRGB'); L_(tb.outputs['Color'], bsdf.inputs['Base Color'])
    to = nt.nodes.new('ShaderNodeTexImage'); to.image = img('ORM', 'Non-Color'); so = nt.nodes.new('ShaderNodeSeparateColor'); L_(to.outputs['Color'], so.inputs['Color'])
    L_(so.outputs['Green'], bsdf.inputs['Roughness']); L_(so.outputs['Blue'], bsdf.inputs['Metallic'])
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img('Normal', 'Non-Color'); sn = nt.nodes.new('ShaderNodeSeparateColor'); L_(tn.outputs['Color'], sn.inputs['Color'])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L_(sn.outputs['Green'], inv.inputs[1])   # DirectX -> Blender (OpenGL) green
    cn = nt.nodes.new('ShaderNodeCombineColor'); L_(sn.outputs['Red'], cn.inputs['Red']); L_(inv.outputs['Value'], cn.inputs['Green']); L_(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); L_(cn.outputs['Color'], nm.inputs['Color']); L_(nm.outputs['Normal'], bsdf.inputs['Normal'])
    return mt
MATS = [make_mat(n) for n in S['slots']]
N_TEX = TJ['size']; PAD = S['tilePaddingPx']
DISP_UV = None


def zone_uvs(m):
    """per-polygon loop UVs: zone tiles by dominant-axis box projection (shared per zone); the display face maps exactly to its tile"""
    global DISP_UV
    proj = []
    for f in m.F:
        n = newell(m, f); a = max(range(3), key=lambda i: abs(n[i])); ax = [(1, 2), (0, 2), (0, 1)][a]
        proj.append([(m.V[i][ax[0]], m.V[i][ax[1]]) for i in f])
    ext = {}
    for z, P_ in zip(m.Z, proj):
        e = ext.setdefault(z, [1e9, 1e9, -1e9, -1e9])
        for u, v in P_: e[0] = min(e[0], u); e[1] = min(e[1], v); e[2] = max(e[2], u); e[3] = max(e[3], v)
    out = []
    for f, z, P_ in zip(m.F, m.Z, proj):
        x0, y0, x1, y1 = S['zones'][z]['tile']
        if z == 'display':                                                # screen up = +X, screen right = +Y; exact rect, no padding
            xs = [m.V[i][0] for i in f]; ys = [m.V[i][1] for i in f]
            lo_x, hi_x, lo_y, hi_y = min(xs), max(xs), min(ys), max(ys); uv = []
            for i in f:
                px = x0 + (m.V[i][1] - lo_y) / (hi_y - lo_y) * (x1 - x0); py = y0 + (hi_x - m.V[i][0]) / (hi_x - lo_x) * (y1 - y0)
                uv.append((px / N_TEX, 1.0 - py / N_TEX))
            DISP_UV = {'tilePx': [x0, y0, x1, y1], 'fbxUV_vUp': [x0 / N_TEX, 1 - y1 / N_TEX, x1 / N_TEX, 1 - y0 / N_TEX], 'ueUV_vDown': [x0 / N_TEX, y0 / N_TEX, x1 / N_TEX, y1 / N_TEX]}
            out.append(uv); continue
        e = ext[z]; s = 1.0 / max(e[2] - e[0], e[3] - e[1], 1e-6); W_, H_ = x1 - x0 - 2 * PAD, y1 - y0 - 2 * PAD
        out.append([((x0 + PAD + (u - e[0]) * s * W_) / N_TEX, 1.0 - (y1 - PAD - (v - e[1]) * s * H_) / N_TEX) for u, v in P_])
    return out


COLL = {}
def collection(name):
    if name not in COLL: c = bpy.data.collections.new(name); SC.collection.children.link(c); COLL[name] = c
    return COLL[name]
def to_object(name, m, coll):
    me = bpy.data.meshes.new(name); uvs = zone_uvs(m)
    me.from_pydata([(x, -y, z) for x, y, z in m.V], [], [list(reversed(f)) for f in m.F]); me.update()
    for mt in MATS: me.materials.append(mt)
    lay = me.uv_layers.new(name='UVMap')
    for p, z, uv in zip(me.polygons, m.Z, uvs):
        p.material_index = S['zones'][z]['slot']
        for li, (u, v) in zip(p.loop_indices, reversed(uv)): lay.data[li].uv = (u, v)      # loops follow the reversed vertex order
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35.0)); me.update()
    ob = bpy.data.objects.new(name, me); collection(coll).objects.link(ob); return ob


OBJ = {L: {p: to_object('%s_LOD%d' % (NAMES[p], L), GEO[L][p], 'LOD%d' % L) for p in PARTS} for L in LODS}


# ------------------------------------------------------------------ measure and check (UE local, from the triangulated meshes)
def ue_tris(ob):
    me = ob.data; me.calc_loop_triangles()
    return [(v.co.x, -v.co.y, v.co.z) for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles], [me.polygons[t.polygon_index].material_index for t in me.loop_triangles]
def moved(V, dx=(0.0, 0.0, 0.0), rot=None):
    if rot is None: return [(x + dx[0], y + dx[1], z + dx[2]) for x, y, z in V]
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(x + dx[0], y * c - z * s + dx[1], y * s + z * c + dx[2]) for x, y, z in V]   # lid: about +X through the hinge (positive opens)
def bvh(V, T): return BVHTree.FromPolygons(V, T, epsilon=0.0)
def bounds(V): return [[min(p[i] for p in V) for i in range(3)], [max(p[i] for p in V) for i in range(3)]]
def gap(VA, TA, VB, TB, cap=5.0):
    ta, tb = bvh(VA, TA), bvh(VB, TB); best = cap
    for P_, t in ((VA, tb), (VB, ta)):
        for p in P_:
            r = t.find_nearest(Vector(p), cap)
            if r[3] is not None and r[3] < best: best = r[3]
    return round(best, 4)
LIDP = (0.0, HY, HZ); REP = {'generator': 'st_build.py', 'units': S['units'], 'lods': {}, 'checks': {}}
for L in LODS:
    D = {p: ue_tris(OBJ[L][p]) for p in PARTS}
    pose = {'case_base': (0, 0, 0), 'case_lid': LIDP, 'diagnostic': PACK['diagnostic'], 'insulated_tool': PACK['insulated_tool']}
    W = {p: moved(D[p][0], pose[p]) for p in PARTS}
    parts = {}
    for p in PARTS:
        V, T, Mi = D[p]; lo, hi = bounds(V)
        parts[p] = {'object': OBJ[L][p].name, 'triangles': len(T), 'slotTriangles': [Mi.count(0), Mi.count(1)], 'boundsLocal': [lo, hi],
                    'sizeCm': [round(hi[i] - lo[i], 3) for i in range(3)]}
    allV = [q for p in PARTS for q in W[p]]; lo, hi = bounds(allV)
    pairs = {}
    for i, a in enumerate(PARTS):
        for b in PARTS[i + 1:]:
            pairs['%s|%s' % (a, b)] = {'triangleOverlaps': len(bvh(W[a], D[a][1]).overlap(bvh(W[b], D[b][1]))), 'minGapCm': gap(W[a], D[a][1], W[b], D[b][1])}
    sweep, first = [], None; baseT = bvh(W['case_base'], D['case_base'][1]); toolT = {t: bvh(W[t], D[t][1]) for t in PACK}
    for i in range(int(SWEEP_MAX * 2) + 1):
        ang = i * 0.5; LV = moved(D['case_lid'][0], LIDP, ang); lt = bvh(LV, D['case_lid'][1])
        hit = {'base': len(lt.overlap(baseT)), **{t: len(lt.overlap(toolT[t])) for t in PACK}}
        if any(hit.values()) and first is None: first = {'angleDeg': ang, 'hits': hit}
        if i % 10 == 0: sweep.append({'angleDeg': ang, **hit})
    LV = moved(D['case_lid'][0], LIDP, REMOVE_AT); lidOpen = bvh(LV, D['case_lid'][1]); rem = {}
    for t in PACK:
        worst = 0
        for s_ in range(0, int(LIFT * 5) + 1):
            dz = s_ * 0.2; TV = moved(D[t][0], (PACK[t][0], PACK[t][1], PACK[t][2] + dz)); tt = bvh(TV, D[t][1])
            worst = max(worst, len(tt.overlap(baseT)) + len(tt.overlap(lidOpen)))
        rem[t] = {'liftCm': LIFT, 'lidDeg': REMOVE_AT, 'steps': int(LIFT * 5) + 1, 'maxTriangleOverlaps': worst}
    cav = {}
    for t in PACK:
        tl, th = bounds(W[t])
        cav[t] = {'packedBounds': [[round(c, 3) for c in tl], [round(c, 3) for c in th]], 'insideInnerWalls': max(abs(tl[0]), abs(th[0])) < XH - WALL and max(abs(tl[1]), abs(th[1])) < YH - WALL,
                  'floorClearanceCm': round(tl[2] - FLOOR[t], 4), 'belowBaseRimCm': round(6.6 - th[2], 4), 'belowLidCeilingCm': round(9.2 - th[2], 4)}
    REP['lods']['LOD%d' % L] = {'parts': parts, 'totalTriangles': sum(v['triangles'] for v in parts.values()),
                                'closedEnvelopeCm': [round(hi[i] - lo[i], 3) for i in range(3)], 'closedBounds': [lo, hi]}
    REP['checks']['LOD%d' % L] = {'closedPairs': pairs, 'closedPairsNote': 'triangleOverlaps = BVH triangle-pair intersections; minGapCm = nearest vertex-to-surface distance (upper bound)',
                                  'hingeSweep': {'stepDeg': 0.5, 'maxDeg': SWEEP_MAX, 'firstContact': first, 'samples': sweep}, 'removal': rem, 'storedTools': cav}
# pockets: each LOD's pocket polygon must hold every LOD's tool footprint with margin, and stay inside that LOD's foam outline
def inside_margin(poly, pts):                                            # min signed distance of pts inside a CCW convex polygon
    best = 1e9
    for x, y in pts:
        for i in range(len(poly)):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]; ex, ey = bx - ax, by - ay; l = math.hypot(ex, ey)
            best = min(best, (ex * (y - ay) - ey * (x - ax)) / l)
    return best
FOOTL = {l: {t: [(x + PACK[t][0], y + PACK[t][1]) for x, y, _ in GEO[l][t].V] for t in PACK} for l in LODS}
REP['pockets'] = {}
for L in LODS:
    ol = rrect(2 * (XH - WALL - 0.1), 2 * (YH - WALL - 0.1), RC - WALL - 0.1, LODS[L]['kc']); e = {}
    for t in PACK:
        pl = POCKETS[L][t]
        e[t] = {'vertices': len(pl), 'floorZ': FLOOR[t], 'minMarginToToolCm': {'tool LOD%d' % l: round(inside_margin(pl, FOOTL[l][t]), 4) for l in LODS},
                'minMarginToFoamEdgeCm': round(inside_margin(ol, pl), 4),
                'bbox': [[round(min(p[0] for p in pl), 3), round(min(p[1] for p in pl), 3)], [round(max(p[0] for p in pl), 3), round(max(p[1] for p in pl), 3)]]}
    e['stripBetweenCm'] = round(e['diagnostic']['bbox'][0][1] - e['insulated_tool']['bbox'][1][1], 4)
    REP['pockets']['LOD%d' % L] = e
# witnesses (UE local) for the axis proof in the raw FBX
def extreme(ob, axis, sign):
    V = ue_tris(ob)[0]; p = max(V, key=lambda q: sign * q[axis]); return [round(c, 4) for c in p]
REP['witness'] = {p: {'+X': extreme(OBJ[0][p], 0, 1), '-X': extreme(OBJ[0][p], 0, -1), '+Y': extreme(OBJ[0][p], 1, 1), '-Y': extreme(OBJ[0][p], 1, -1), '+Z': extreme(OBJ[0][p], 2, 1)} for p in PARTS}
# ------------------------------------------------------------------ export: four parts x three LODs, each at its own pivot
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KWX = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
           use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='FACE', add_leaf_bones=False,
           bake_anim=False, path_mode='STRIP')
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); FILES = {}
for L in LODS:
    for p in PARTS:
        ob = OBJ[L][p]
        for o2 in bpy.data.objects: o2.select_set(False)
        ob.select_set(True); bpy.context.view_layer.objects.active = ob; f = os.path.join(WORK, 'fbx', ob.name + '.fbx')
        bpy.ops.export_scene.fbx(filepath=f, **KWX); FILES[ob.name] = 'fbx/' + ob.name + '.fbx'
for mt in MATS: add_textures(mt)                                          # the editable .blend carries the textured slots
# ------------------------------------------------------------------ data files
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
lid_corner = (0.0, YH - HY, 9.65 - HZ)
def rot_pt(p, a): return [round(v, 3) for v in moved([p], LIDP, a)[0]]
ASM = {'id': 'ART-GP-012', 'units': 'cm', 'frame': 'UE local: +X forward, +Y right, +Z up',
       'conversion': {'buildFrame': 'Blender B = (x, -y, z)', 'fbx': 'axis_forward -Y, axis_up Z: every model node Lcl Rotation (0,0,180), UnitScaleFactor 1',
                      'toUnreal': 'UE = (file x, -file y, file z); import scale 1, no extra rotation (apply once)'},
       'parts': {
           'case_base': {'fbx': [FILES['%s_LOD%d' % (NAMES['case_base'], L)] for L in LODS], 'pivot': 'bottom-face centre (skid soles at z 0)', 'packed': {'translation': [0, 0, 0], 'rotationDeg': 0}},
           'case_lid': {'fbx': [FILES['%s_LOD%d' % (NAMES['case_lid'], L)] for L in LODS], 'pivot': 'hinge centre', 'packed': {'translation': list(LIDP)},
                        'hinge': {'axisPointBase': list(LIDP), 'axisDirection': [1, 0, 0], 'closedDeg': 0.0, 'safeOpenDeg': [0.0, OPEN_SAFE],
                                  'sense': 'positive angle lifts the front (+Y) edge: lid-local p -> (x, y cos a - z sin a, y sin a + z cos a), then + axisPointBase',
                                  'witnessFrontTopEdge': {'0': rot_pt(lid_corner, 0), '45': rot_pt(lid_corner, 45), '95': rot_pt(lid_corner, 95), str(int(OPEN_SAFE)): rot_pt(lid_corner, OPEN_SAFE)},
                                  'sameAxisAllLods': True}},
           'diagnostic': {'fbx': [FILES['%s_LOD%d' % (NAMES['diagnostic'], L)] for L in LODS], 'pivot': 'grip centre; sensing end +X; display +Z',
                          'packed': {'translation': list(PACK['diagnostic']), 'rotationDeg': 0}, 'removed': {'translation': [PACK['diagnostic'][0], PACK['diagnostic'][1], PACK['diagnostic'][2] + LIFT], 'rotationDeg': 0},
                          'pocketFloorZ': FLOOR['diagnostic']},
           'insulated_tool': {'fbx': [FILES['%s_LOD%d' % (NAMES['insulated_tool'], L)] for L in LODS], 'pivot': 'grip centre; jaws +X; lying flat (thickness Z)',
                              'packed': {'translation': list(PACK['insulated_tool']), 'rotationDeg': 0}, 'removed': {'translation': [PACK['insulated_tool'][0], PACK['insulated_tool'][1], PACK['insulated_tool'][2] + LIFT], 'rotationDeg': 0},
                              'pocketFloorZ': FLOOR['insulated_tool']}},
       'removalPath': 'open the lid to %g deg or more, lift each tool straight up +Z by %g cm' % (REMOVE_AT, LIFT),
       'notMounted': 'local assets only: ship mount, hand and robot motion are engineering work'}
json.dump(ASM, open(os.path.join(WORK, 'data', 'assembly.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
zone_slots = {z: S['slots'][v['slot']] for z, v in S['zones'].items()}
json.dump({'slots': [{'index': i, 'name': n} for i, n in enumerate(S['slots'])], 'everyFbxListsBothSlots': True,
           'textures': {'BaseColor': {'file': 'textures/' + TJ['files']['BaseColor'], 'colorSpace': 'sRGB'}, 'Normal': {'file': 'textures/' + TJ['files']['Normal'], 'colorSpace': 'linear', 'convention': 'DirectX, no green flip'},
                        'ORM': {'file': 'textures/' + TJ['files']['ORM'], 'colorSpace': 'linear', 'channels': 'R AO (1, not baked), G Roughness, B Metallic'}},
           'zones': {z: {'slot': zone_slots[z], 'tilePx': v['tile'], 'baseSrgb': v['srgb'], 'roughness': v['rough'], 'metallic': v['metal'], 'note': v['note']} for z, v in S['zones'].items()},
           'perPart': {'LOD%d' % L: {p: {'slotTriangles': REP['lods']['LOD%d' % L]['parts'][p]['slotTriangles']} for p in PARTS} for L in LODS}},
          open(os.path.join(WORK, 'data', 'material-bindings.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
dx = DIAG_PIVOT
def display_tris(ob):                                    # the display triangles by geometry: Detail slot, facing +Z, on the window top
    zt = DISP['z1'] - dx[2]; out = []
    for p in ob.data.polygons:
        c, n = p.center, p.normal
        if p.material_index == 1 and n.z > 0.999999 and abs(c.z - zt) < 1e-4 and DISP['x0'] - dx[0] - 1e-4 <= c.x <= DISP['x1'] - dx[0] + 1e-4 and abs(c.y) <= DISP['y'] + 1e-4:
            out.append(p.index)
    return out
FACE_RANGE = {'LOD%d' % L: display_tris(OBJ[L]['diagnostic']) for L in LODS}
assert all(len(v) == 2 for v in FACE_RANGE.values()), FACE_RANGE
json.dump({'part': 'diagnostic', 'slot': S['slots'][1], 'zone': 'display', 'allLods': True,
           'faceRange': {L: {'triangleIndices': v, 'count': len(v)} for L, v in FACE_RANGE.items()},
           'faceRangeNote': 'indices into each SM_ServiceTools_Diagnostic_LODn.fbx polygon list (all polygons are triangles, file order)',
           'surfaceLocal': {'xRange': [round(DISP['x0'] - dx[0], 4), round(DISP['x1'] - dx[0], 4)], 'yRange': [-DISP['y'], DISP['y']], 'z': round(DISP['z1'] - dx[2], 4), 'normal': [0, 0, 1],
                            'sizeCm': [round(DISP['x1'] - DISP['x0'], 3), round(2 * DISP['y'], 3)]},
           'screenAxes': {'up': '+X (toward the sensing end)', 'right': '+Y'}, 'uv': DISP_UV,
           'cornerMap': {'(-X,-Y) back-left': 'ue (u0, v1)', '(-X,+Y) back-right': 'ue (u1, v1)', '(+X,+Y) front-right': 'ue (u1, v0)', '(+X,-Y) front-left': 'ue (u0, v0)'},
           'note': 'plain dark glass in the shared texture; no digits, text or readout are baked; a later widget can project into this UV rect'},
          open(os.path.join(WORK, 'data', 'display-surface.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
REP['files'] = FILES; REP['pack'] = {k: list(v) for k, v in PACK.items()}; REP['lodParams'] = {'LOD%d' % L: P for L, P in LODS.items()}
json.dump(REP, open(os.path.join(WORK, 'data', 'build.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
os.makedirs(os.path.join(WORK, 'source'), exist_ok=True)
for im in [i for i in bpy.data.images if i.source == 'FILE' and i.filepath]: im.filepath = '//' + os.path.relpath(bpy.path.abspath(im.filepath), os.path.join(WORK, 'source')).replace('\\', '/')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'source', 'ServiceTools.blend'), copy=True, relative_remap=False)
summary = {L: (REP['lods'][L]['totalTriangles'], REP['lods'][L]['closedEnvelopeCm']) for L in REP['lods']}
print('ST_BUILD', json.dumps(summary), json.dumps({L: {k: v['triangleOverlaps'] for k, v in c['closedPairs'].items()} for L, c in REP['checks'].items()}),
      json.dumps({L: c['hingeSweep']['firstContact'] for L, c in REP['checks'].items()}), json.dumps({L: {t: v['maxTriangleOverlaps'] for t, v in c['removal'].items()} for L, c in REP['checks'].items()}), flush=True)
