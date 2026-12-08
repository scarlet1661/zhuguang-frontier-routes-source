# ART-GP-006-NPC engineer v1 (Claude): the first engineer character candidate - model, shared skeleton, weights, UVs, three LODs (A bind pose).
# Original design: industrial coverall (slate blue-grey, darker reinforcement, orange high-visibility bands painted later), rubber boots and
# gloves, webbing belt with a small buckle and two flat pouches, knee pads, collar, knit beanie; no backpack, no projecting rigid gear.
# Coordinates: UE cm (x forward, y right, z up), origin on the ground between the feet; Blender = (x, -y, z) / 100 like the DETAIL pipelines
# (same FBX export settings, so UE = file x (100, -100, 100)).
# Construction: ONE low-poly cage (torso / arms / legs / neck hull from a Skin modifier graph, plus separate closed shells: head, nose, ears,
# beanie, boots with soles, mittens with thumbs, belt, pouches, collar, knee pads), UV-unwrapped once and weighted once; LOD0 = cage subdivided
# twice, LOD1 = LOD0 decimated, LOD2 = cage subdivided once and decimated, so all LODs share the UV layout (one texture set) and the skeleton.
# Weights: per shell an allowed bone set; nearest bone segment with smooth blending to the parent / child near the joints (no heat solve
# that can silently fail); after subdivision / decimation every LOD is limited to 4 influences and normalised.
# r3 (MAIN216 E216-01): the coarse torso cage gave its back-side corners 100% upperarm and its waist corners 50% thigh, and subdivision spread
# them over the back; every LOD now gets the torso correction of g006_weights.py (spine / pelvis trunk, harmonic armhole blend) after the
# limit / normalise step. The delivered r3 weights were made by g006_r3.py on the frozen r2 source with the same function (no rebuild).
# Usage: blender -b --factory-startup --python g006_model.py -- <out dir>
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import g006_weights as GW
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]
for d in ("blend", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures): [blk.remove(x) for x in list(blk)]
SC = bpy.context.scene; REP = {"contract": "ART-GP-006-NPC-engineer-v1.json", "parts": {}}
def U(x, y, z): return Vector((x / 100.0, -y / 100.0, z / 100.0))     # UE cm -> Blender m
def UE(v): return np.array([v[0] * 100.0, -v[1] * 100.0, v[2] * 100.0])
# ---------------------------------------------------------------- skeleton (UE cm; left = -y)
ARM_A = math.radians(45)                                    # A pose: arms 45 deg below horizontal
def arm(side):
    s = -1 if side == "l" else 1; sh = np.array([-1.0, 18.0 * s, 142.5]); d =np.array([0.0, math.cos(ARM_A) * s, -math.sin(ARM_A)])
    el = sh + 29.0 * d + np.array([-0.4, 0, 0]); wr = el + 26.0 * d + np.array([-0.2, 0, 0]); he = wr + 17.0 * d
    return {"clavicle": (np.array([1.0, 3.0 * s, 143.5]), sh), "upperarm": (sh, el), "lowerarm": (el, wr), "hand": (wr, he)}
def leg(side):
    s = -1 if side == "l" else 1; hip = np.array([0.0, 9.0 * s, 90.0]); kn = np.array([1.5, 9.5 * s, 49.5]); an = np.array([-1.0, 10.0 * s, 9.0])
    ba = np.array([10.5, 10.5 * s, 2.5]); to = np.array([17.5, 10.5 * s, 2.0])
    return {"thigh": (hip, kn), "calf": (kn, an), "foot": (an, ba), "ball": (ba, to)}
BONES = [("root", None, (0, 0, 0), (0, 0, 12)), ("pelvis", "root", (0, 0, 93), (0.5, 0, 103)), ("spine_01", "pelvis", (0.5, 0, 103), (0.5, 0, 122)),
         ("spine_02", "spine_01", (0.5, 0, 122), (0, 0, 145)), ("neck_01", "spine_02", (0, 0, 145), (0.8, 0, 155.5)), ("head", "neck_01", (0.8, 0, 155.5), (0.8, 0, 172))]
for sd in ("l", "r"):
    A = arm(sd); L = leg(sd)
    BONES += [("clavicle_" + sd, "spine_02") + A["clavicle"], ("upperarm_" + sd, "clavicle_" + sd) + A["upperarm"], ("lowerarm_" + sd, "upperarm_" + sd) + A["lowerarm"],
              ("hand_" + sd, "lowerarm_" + sd) + A["hand"], ("thigh_" + sd, "pelvis") + L["thigh"], ("calf_" + sd, "thigh_" + sd) + L["calf"], ("foot_" + sd, "calf_" + sd) + L["foot"],
              ("ball_" + sd, "foot_" + sd) + L["ball"]]
BH = {n: (np.array(h, float), np.array(t, float)) for n, p, h, t in BONES}; BP = {n: p for n, p, h, t in BONES}
arm_data = bpy.data.armatures.new("SK_Engineer"); arm_obj = bpy.data.objects.new("SK_Engineer", arm_data); SC.collection.objects.link(arm_obj)
bpy.context.view_layer.objects.active = arm_obj; bpy.ops.object.mode_set(mode='EDIT')
for n, p, h, t in BONES:
    eb = arm_data.edit_bones.new(n); eb.head = U(*h); eb.tail = U(*t); eb.roll = 0.0
    if p: eb.parent = arm_data.edit_bones[p]; eb.use_connect = bool(np.allclose(BH[p][1], h))
bpy.ops.object.mode_set(mode='OBJECT'); arm_data.display_type = 'STICK'
# ---------------------------------------------------------------- mesh kernel (UE cm)
class Mesh:
    def __init__(s): s.V, s.F, s.Z, s.S, s.C = [], [], [], [], []   # verts, faces, zone, shell, creased edges
    def v(s, p): s.V.append(tuple(map(float, p))); return len(s.V) - 1
    def f(s, idx, zone, shell): s.F.append(list(idx)); s.Z.append(zone); s.S.append(shell)
ZONES = {"coverall": 0, "coverall_dark": 1, "hivis": 2, "boot": 3, "sole": 4, "glove": 5, "webbing": 6, "metal": 7, "skin": 8, "beanie": 9, "hair": 10, "eye": 11, "lip": 12, "pad": 13}
SHELLS = ["body", "head", "boot_l", "boot_r", "glove_l", "glove_r", "belt", "collar", "pad_l", "pad_r"]
def rr2(hu, hv, r, seg):                                    # rounded rectangle in the local (u, v) plane, 4 * (seg + 1) points
    r = min(max(r, 0.05), hu - 0.02, hv - 0.02); pts = []
    for (s0, s1, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        q0, q1 = s0 * (hu - r), s1 * (hv - r); pts += [(q0 + r * math.cos(math.radians(a0 + 90.0 * j / seg)), q1 + r * math.sin(math.radians(a0 + 90.0 * j / seg))) for j in range(seg + 1)]
    return pts
def ell(a, b, n): return [(a * math.cos(2 * math.pi * k / n), b * math.sin(2 * math.pi * k / n)) for k in range(n)]
def loft(m, secs, zone, shell, caps=True, crease_ends=False):   # secs: [(centre, e1, e2, 2D loop)] -> closed shell
    I = [[m.v(np.array(c) + a * np.array(e1) + b * np.array(e2)) for a, b in lp] for c, e1, e2, lp in secs]; n = len(I[0])
    if caps: m.f(I[0][::-1], zone, shell)
    for a_, b_ in zip(I, I[1:]):
        for i in range(n): m.f((a_[i], a_[(i + 1) % n], b_[(i + 1) % n], b_[i]), zone if not isinstance(zone, list) else zone[0], shell)
    if caps: m.f(I[-1], zone, shell)
    if crease_ends:
        for lp in (I[0], I[-1]): m.C += [(lp[i], lp[(i + 1) % n]) for i in range(n)]
    return I
def ring(m, loops, zone, shell, crease=True):               # closed tube through the loops (last joins the first): belts, collars
    I = [[m.v(p) for p in lp] for lp in loops]; n = len(I[0])
    for k in range(len(I)):
        a_, b_ = I[k], I[(k + 1) % len(I)]
        for i in range(n): m.f((a_[i], a_[(i + 1) % n], b_[(i + 1) % n], b_[i]), zone, shell)
        if crease: m.C += [(a_[i], a_[(i + 1) % n]) for i in range(n)]
    return I
# ---------------------------------------------------------------- body hull from a skin graph (torso, neck, arms to the wrist, legs to the ankle)
NODES = {"pelvis": ((-0.8, 0, 90), (14.0, 18.0)), "waist": ((0.5, 0, 103), (13.5, 16.5)), "chest": ((1.2, 0, 118), (15.5, 17.4)), "upperchest": ((0, 0, 133), (13.5, 16.0)),
         "neckbase": ((-0.5, 0, 145.5), (6.6, 6.8)), "neck": ((0.4, 0, 155), (5.4, 5.4))}
EDGES = [("pelvis", "waist"), ("waist", "chest"), ("chest", "upperchest"), ("upperchest", "neckbase"), ("neckbase", "neck")]
for sd in ("l", "r"):
    s = -1 if sd == "l" else 1; A = arm(sd); L = leg(sd)
    NODES.update({"shoulder_" + sd: (tuple(A["upperarm"][0] + [0, -1.0 * s, -1.0]), (6.0, 6.0)), "elbow_" + sd: (tuple(A["lowerarm"][0]), (4.5, 4.5)),
                  "forearm_" + sd: (tuple((A["lowerarm"][0] + A["lowerarm"][1]) / 2), (4.3, 4.3)), "wrist_" + sd: (tuple(A["hand"][0]), (3.3, 3.3)),
                  "thigh_" + sd: ((0.5, 9.5 * s, 74), (8.4, 8.4)), "knee_" + sd: (tuple(L["calf"][0]), (6.0, 6.0)), "calfmid_" + sd: ((-0.8, 9.8 * s, 32), (6.0, 6.0)),
                  "ankle_" + sd: ((-1.0, 10.0 * s, 15), (4.1, 4.1)), "clav_" + sd: ((-0.5, 10.0 * s, 136.0), (9.0, 9.0))})   # shoulder mass node: clean, symmetric hull
    EDGES += [("upperchest", "clav_" + sd), ("clav_" + sd, "shoulder_" + sd), ("shoulder_" + sd, "elbow_" + sd), ("elbow_" + sd, "forearm_" + sd), ("forearm_" + sd, "wrist_" + sd),
              ("pelvis", "thigh_" + sd),("thigh_" + sd, "knee_" + sd), ("knee_" + sd, "calfmid_" + sd), ("calfmid_" + sd, "ankle_" + sd)]
NAMES = list(NODES); sk_me = bpy.data.meshes.new("skin_graph"); sk_me.from_pydata([tuple(U(*NODES[n][0])) for n in NAMES], [(NAMES.index(a), NAMES.index(b)) for a, b in EDGES], []); sk_me.update()
sk_obj = bpy.data.objects.new("skin_graph", sk_me); SC.collection.objects.link(sk_obj)
mod = sk_obj.modifiers.new("skin", 'SKIN'); mod.branch_smoothing = 0.0; mod.use_smooth_shade = False; sv = sk_me.skin_vertices[0].data
for i, n in enumerate(NAMES): sv[i].radius = (NODES[n][1][1] / 100.0, NODES[n][1][0] / 100.0); sv[i].use_root = (n == "pelvis")   # node (depth, width) -> skin (y, x) on a vertical chain
dg = bpy.context.evaluated_depsgraph_get(); hull = bpy.data.meshes.new_from_object(sk_obj.evaluated_get(dg)); bpy.data.objects.remove(sk_obj, do_unlink=True)
bm = bmesh.new(); bm.from_mesh(hull); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)   # the branch hulls can leave open seams: weld, then close
REP["parts"]["hullBoundaryEdgesRaw"] = sum(1 for e in bm.edges if len(e.link_faces) == 1)
co_ = np.array([v.co[:] for v in bm.verts]); REP["parts"]["hullMirrorErrorCm"] = round(float(max(np.min(np.linalg.norm(co_ - p, axis=1)) for p in co_ * [1, -1, 1])) * 100, 5)
REP["parts"]["hullBoundaryEdgesBeforeFill"] = REP["parts"]["hullBoundaryEdgesRaw"]
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if len(e.link_faces) == 1], sides=12); bm.to_mesh(hull); bm.free()
M = Mesh(); co = np.zeros(len(hull.vertices) * 3); hull.vertices.foreach_get("co", co); base = len(M.V)
for p in co.reshape(-1, 3): M.v(UE(p))
for poly in hull.polygons: M.f([base + i for i in poly.vertices], ZONES["coverall"], "body")
REP["parts"]["bodyHullCageQuads"] = len(hull.polygons); bpy.data.meshes.remove(hull)
# ---------------------------------------------------------------- head (deformed ellipsoid), nose, ears, beanie
HC = np.array([1.0, 0.0, 161.0]); HR = np.array([10.2, 8.0, 11.3])
def head_point(u, v):                                       # u: around (0 = front), v: -1 (chin) .. 1 (crown)
    th = 2 * math.pi * u; z = v; c = math.sqrt(max(0.0, 1 - z * z)); x, y = c * math.cos(th), c * math.sin(th)
    if z < -0.15: k = 1 - 0.32 * (-z - 0.15) / 0.85; y *= k; x = x * (0.92 + 0.08 * k) + 0.06 * (-z - 0.15)   # jaw narrows, chin slightly forward
    if x > 0.3 and z > -0.4: x *= 0.93                       # flatter face plane
    if x < -0.2: x *= 1.05                                   # back of the skull
    return HC + HR * np.array([x, y, z])
NU, NV = 10, 7
rows = [[head_point(k / NU, -1 + 2 * j / NV) for k in range(NU)] for j in range(1, NV)]
bot, top = M.v(HC + HR * np.array([0.05, 0, -1])), M.v(HC + HR * np.array([-0.03, 0, 1])); R_ = [[M.v(p) for p in r] for r in rows]
for k in range(NU): M.f((bot, R_[0][(k + 1) % NU], R_[0][k]), ZONES["skin"], "head")
for a_, b_ in zip(R_, R_[1:]):
    for k in range(NU): M.f((a_[k], a_[(k + 1) % NU], b_[(k + 1) % NU], b_[k]), ZONES["skin"], "head")
for k in range(NU): M.f((R_[-1][k], R_[-1][(k + 1) % NU], top), ZONES["skin"], "head")
nose_c = HC + np.array([HR[0] * 0.9 - 0.6, 0, -1.2])
loft(M, [(nose_c + [0, 0, 2.6], [0, 1, 0], [1, 0, 0], rr2(0.9, 0.8, 0.4, 1)), (nose_c + [0.8, 0, 0.2], [0, 1, 0], [1, 0, 0], rr2(1.3, 1.4, 0.6, 1)),
             (nose_c + [0.9, 0, -2.2], [0, 1, 0], [1, 0, 0], rr2(1.6, 1.3, 0.7, 1))], ZONES["skin"], "head")
for s in (-1, 1):
    ec = HC + np.array([-0.8, s * (HR[1] - 0.5), 0.0])
    loft(M, [(ec, [1, 0, 0], [0, 0, 1], rr2(1.6, 2.9, 1.0, 1)), (ec + [0, s * 1.4, 0], [1, 0, 0], [0, 0, 1], rr2(1.4, 2.7, 0.9, 1))], ZONES["skin"], "head")
def beanie_loop(z, scale, n=10):
    v = (z - HC[2]) / HR[2]; c = math.sqrt(max(0.0, 1 - v * v)); return [HC + np.array([HR[0] * c * scale * math.cos(2 * math.pi * k / n) * (1.05 if math.cos(2 * math.pi * k / n) < 0 else 0.95),
                                                                                     HR[1] * c * scale * math.sin(2 * math.pi * k / n), z - HC[2]]) for k in range(n)]
def crown_loop(z, f, n=10): return [HC + np.array([HR[0] * f * math.cos(2 * math.pi * k / n) * (1.05 if math.cos(2 * math.pi * k / n) < 0 else 0.95) - 0.3, HR[1] * f * math.sin(2 * math.pi * k / n), z - HC[2]]) for k in range(n)]
loops = [beanie_loop(163.0, 0.93), beanie_loop(163.0, 1.10), beanie_loop(165.2, 1.10), beanie_loop(166.0, 1.07), crown_loop(169.0, 0.86), crown_loop(171.6, 0.66), crown_loop(173.5, 0.36)]   # soft knit dome
I = [[M.v(p) for p in lp] for lp in loops]; nB = len(I[0]); M.f(I[0][::-1], ZONES["beanie"], "head")
for a_, b_ in zip(I, I[1:]):
    for k in range(nB): M.f((a_[k], a_[(k + 1) % nB], b_[(k + 1) % nB], b_[k]), ZONES["beanie"], "head")
cap = M.v(HC + np.array([-0.3, 0, 174.3 - HC[2]])); [M.f((I[-1][k], I[-1][(k + 1) % nB], cap), ZONES["beanie"], "head") for k in range(nB)]
M.C += [(I[1][k], I[1][(k + 1) % nB]) for k in range(nB)] + [(I[2][k], I[2][(k + 1) % nB]) for k in range(nB)]   # turned-up cuff edges
# ---------------------------------------------------------------- boots (foot loft along x + shaft) with rubber soles
for sd in ("l", "r"):
    s = -1 if sd == "l" else 1; yc = 10.3 * s
    secs = []
    for x, z0, z1, hw in ((-7.6, 1.5, 9.0, 4.3), (-5.8, 1.5, 11.0, 4.9), (0.0, 1.5, 11.5, 5.2), (5.5, 1.5, 9.0, 5.5), (11.0, 1.5, 7.0, 5.6), (15.6, 1.5, 5.6, 5.1), (18.9, 1.8, 4.6, 3.8)):
        secs.append((np.array([x, yc, (z0 + z1) / 2]), [0, 1, 0], [0, 0, 1], rr2(hw, (z1 - z0) / 2, 1.4, 1)))
    loft(M, secs, ZONES["boot"], "boot_" + sd)
    loft(M, [(np.array([-1.5, yc, z]), [1, 0, 0], [0, 1, 0], ell(a_, b_, 8)) for z, a_, b_ in ((6.0, 6.0, 5.4), (12.0, 5.8, 5.2), (18.5, 6.2, 5.6), (25.0, 6.9, 6.3))],
         ZONES["boot"], "boot_" + sd, crease_ends=True)   # rubber shaft, slightly flared top, trousers tucked in
    sole = [(np.array([x, yc, z]), [0, 1, 0], [0, 0, 1], rr2(hw, 1.1, 0.5, 1)) for x, hw, z in ((-8.2, 4.6, 1.1), (-3.0, 5.4, 1.1), (5.5, 5.9, 1.1), (12.8, 5.9, 1.1), (18.4, 4.6, 1.2), (19.7, 3.0, 1.4))]
    loft(M, sole, ZONES["sole"], "boot_" + sd, crease_ends=True)
# ---------------------------------------------------------------- mittens (gloves) with thumbs and cuffs, in the A-pose hand frame
for sd in ("l", "r"):
    s = -1 if sd == "l" else 1; w0, he = BH["hand_" + sd]; d = (he - w0) / np.linalg.norm(he - w0); wdir = np.array([1.0, 0, 0]); wdir -= d * (wdir @ d); wdir /= np.linalg.norm(wdir)
    tdir = np.cross(d, wdir) * s                            # palm thickness axis (towards the body side flips with the side)
    secs = [(w0 + d * u, tdir, wdir, rr2(th, wd, r, 1)) for u, th, wd, r in ((-3.0, 4.0, 4.0, 2.4), (-0.5, 4.1, 4.1, 2.4), (1.0, 1.9, 4.3, 1.0), (7.0, 2.0, 4.5, 1.1),
                                                                              (10.5, 1.8, 4.4, 1.1), (14.5, 1.4, 3.9, 1.0), (16.8, 0.9, 2.6, 0.6))]
    loft(M, secs, ZONES["glove"], "glove_" + sd)
    tb = w0 + d * 3.0 + wdir * 3.6 + tdir * 0.6; td = d * 0.75 + wdir * 0.55; td /= np.linalg.norm(td); te = np.cross(td, tdir); te /= np.linalg.norm(te)
    loft(M, [(tb + td * u, tdir, te, rr2(r_, r_, r_ * 0.6, 1)) for u, r_ in ((-1.0, 1.4), (2.5, 1.3), (5.5, 1.1), (6.8, 0.6))], ZONES["glove"], "glove_" + sd)
# ---------------------------------------------------------------- belt, buckle, pouches, collar, knee pads (sized to the subdivided hull below)
cage = bpy.data.meshes.new("cage_tmp")
def build_cage(me, m):
    me.clear_geometry(); me.from_pydata([tuple(U(*p)) for p in m.V], [], m.F); me.update(); return me
tmp_obj = bpy.data.objects.new("cage_tmp", build_cage(cage, M)); SC.collection.objects.link(tmp_obj); ss = tmp_obj.modifiers.new("ss", 'SUBSURF'); ss.levels = 2
ev = bpy.data.meshes.new_from_object(tmp_obj.evaluated_get(bpy.context.evaluated_depsgraph_get())); EV = np.zeros(len(ev.vertices) * 3); ev.vertices.foreach_get("co", EV)
EE = np.zeros(len(ev.edges) * 2, int); ev.edges.foreach_get("vertices", EE); EE = EE.reshape(-1, 2)
EV = np.array([UE(p) for p in EV.reshape(-1, 3)]); bpy.data.meshes.remove(ev); bpy.data.objects.remove(tmp_obj, do_unlink=True)
def section(z, band=None, ymin=-99, ymax=99):               # contour points of the subdivided hull cut by the plane at height z (rest pose)
    a, b = EV[EE[:, 0]], EV[EE[:, 1]]; c = (a[:, 2] - z) * (b[:, 2] - z) <= 0; a, b = a[c], b[c]; dz = b[:, 2] - a[:, 2]
    t = np.where(np.abs(dz) > 1e-9, (z - a[:, 2]) / np.where(np.abs(dz) > 1e-9, dz, 1), 0.5); P = a + t[:, None] * (b - a)
    return P[(P[:, 1] > ymin) & (P[:, 1] < ymax) & (np.abs(P[:, 1]) < 30)]
def sec_ext(z):
    S_ = section(z, 0.8, -24, 24)
    return {"x": [round(float(S_[:, 0].min()), 2), round(float(S_[:, 0].max()), 2)], "y": [round(float(S_[:, 1].min()), 2), round(float(S_[:, 1].max()), 2)]} if len(S_) else None
REP["parts"]["hullSectionsCm"] = {str(z): sec_ext(z) for z in (60, 85, 92, 103, 120, 135, 145)}
print("G006_DEBUG bounds", EV.min(0).round(2).tolist(), EV.max(0).round(2).tolist(), REP["parts"]["hullSectionsCm"], flush=True)
S = section(102.0, ymin=-22, ymax=22); bx0, bx1 = S[:, 0].min(), S[:, 0].max(); by = np.abs(S[:, 1]).max(); bcx = (bx0 + bx1) / 2; bax = (bx1 - bx0) / 2
REP["parts"]["waistSectionCm"] = {"x": [round(bx0, 2), round(bx1, 2)], "halfWidth": round(by, 2)}
def contour_loop(zs, ymin, ymax, off, z, n=16):              # loop following the real hull contour at height zs (sector maxima, one smoothing pass), offset outward
    P = section(zs, ymin=ymin, ymax=ymax); cx = (P[:, 0].min() + P[:, 0].max()) / 2; d = P[:, :2] - [cx, 0]; ang = np.arctan2(d[:, 1], d[:, 0]); r = np.hypot(d[:, 0], d[:, 1])
    th = 2 * np.pi * np.arange(n) / n; dif = [np.abs((ang - t + np.pi) % (2 * np.pi) - np.pi) for t in th]
    rk = np.array([r[dd < 1.5 * np.pi / n].max() if (dd < 1.5 * np.pi / n).any() else r[dd.argmin()] for dd in dif])
    rk = 0.5 * rk + 0.25 * (np.roll(rk, 1) + np.roll(rk, -1))
    return [np.array([cx + (rk[k] + off) * math.cos(th[k]), (rk[k] + off) * math.sin(th[k]), z]) for k in range(n)]
ring(M, [contour_loop(102.0, -22, 22, -1.6, 99.6), contour_loop(102.0, -22, 22, 0.9, 99.6), contour_loop(102.0, -22, 22, 0.9, 104.6), contour_loop(102.0, -22, 22, -1.6, 104.6)],
     ZONES["webbing"], "belt")
loft(M, [(np.array([bx1 + 0.4 + t, 0, 102.1]), [0, 1, 0], [0, 0, 1], rr2(3.2, 2.6, 0.6, 1)) for t in (0.0, 1.2)], ZONES["metal"], "belt", crease_ends=True)
for s in (-1, 1):                                           # two flat tool pouches on the back of the belt, clear of the hanging arms
    pc = np.array([bx0 - 0.4, s * 7.2, 97.8])
    loft(M, [(pc - [t, 0, 0], [0, 1, 0], [0, 0, 1], rr2(5.0, 4.6, 1.0, 1)) for t in (-1.6, 2.4)], ZONES["webbing"], "belt", crease_ends=True)
ring(M, [contour_loop(142.5, -14, 14, -1.2, 142.5, 12), contour_loop(142.5, -14, 14, 1.0, 142.5, 12), contour_loop(147.5, -12, 12, 1.4, 147.5, 12), contour_loop(147.5, -12, 12, -0.6, 147.5, 12)],
     ZONES["coverall_dark"], "collar")
for sd in ("l", "r"):
    s = -1 if sd == "l" else 1; S = section(50.0, band=1.0, ymin=(-18 if s < 0 else 2), ymax=(-2 if s < 0 else 18)); kx = S[:, 0].max(); ky = S[:, 1].mean()
    loft(M, [(np.array([kx + t, ky, 50.5]), [0, 1, 0], [0, 0, 1], rr2(4.6, 6.4, 1.6, 1)) for t in (-1.6, 1.0)], ZONES["pad"], "pad_" + sd, crease_ends=True)
REP["parts"]["cage"] = {"vertices": len(M.V), "faces": len(M.F)}
# ---------------------------------------------------------------- cage object: zones, shells, creases, UVs, weights
CAGE = bpy.data.meshes.new("SM_Engineer_cage"); CAGE.from_pydata([tuple(U(*p)) for p in M.V], [], M.F); CAGE.update()
CAGE.attributes.new("zone", 'INT', 'FACE').data.foreach_set("value", M.Z); CAGE.attributes.new("shell", 'INT', 'FACE').data.foreach_set("value", [SHELLS.index(s) for s in M.S])
cr = CAGE.attributes.new("crease_edge", 'FLOAT', 'EDGE'); ekey = {tuple(sorted(e.vertices)): e.index for e in CAGE.edges}; vals = np.zeros(len(CAGE.edges))
for a, b in M.C:
    k = tuple(sorted((a, b)))
    if k in ekey: vals[ekey[k]] = 0.85
cr.data.foreach_set("value", vals.tolist())
cage_obj = bpy.data.objects.new("SM_Engineer_cage", CAGE); SC.collection.objects.link(cage_obj)
bm = bmesh.new(); bm.from_mesh(CAGE); bm.normal_update()
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(CAGE)
sh_l = bm.faces.layers.int["shell"]; nm = {}
for e in bm.edges:
    if len(e.link_faces) != 2: k_ = SHELLS[e.link_faces[0][sh_l]] if e.link_faces else "loose"; nm[k_] = nm.get(k_, 0) + 1
REP["parts"]["cageNonManifoldEdgesByShell"] = nm; REP["parts"]["cageDegenerateFaces"] = sum(1 for f in bm.faces if f.calc_area() < 1e-8); bm.free(); CAGE.update()
print("G006_DEBUG cage", REP["parts"]["cageNonManifoldEdgesByShell"], REP["parts"]["cageDegenerateFaces"], flush=True)
for x in list(SC.objects): x.select_set(False)
cage_obj.select_set(True); bpy.context.view_layer.objects.active = cage_obj; CAGE.uv_layers.new(name="UVMap")
with bpy.context.temp_override(active_object=cage_obj, selected_objects=[cage_obj], selected_editable_objects=[cage_obj], object=cage_obj):
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.004, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.seams_from_islands(mark_seams=True); bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', fill_holes=True, correct_aspect=True, margin=0.004)   # projected islands fold at the hull branches: relax each island
    bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    bm = bmesh.new(); bm.from_mesh(CAGE); uvl = bm.loops.layers.uv.active; sh_l = bm.faces.layers.int["shell"]   # face / head islands get 1.7x texel density
    HL = [l for f in bm.faces if f[sh_l] == SHELLS.index("head") for l in f.loops]; c_ = sum((l[uvl].uv for l in HL), Vector((0, 0))) / len(HL)
    for l in HL: l[uvl].uv = c_ + (l[uvl].uv - c_) * 1.7
    bm.to_mesh(CAGE); bm.free(); CAGE.update()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin=0.004); bpy.ops.object.mode_set(mode='OBJECT')
# per-vertex weights: allowed bones per shell; nearest bone segment, smooth blend with parent / child near the joints
ALLOW = {"body": ["pelvis", "spine_01", "spine_02", "neck_01", "clavicle_l", "upperarm_l", "lowerarm_l", "clavicle_r", "upperarm_r", "lowerarm_r", "thigh_l", "calf_l", "thigh_r", "calf_r"],
         "head": ["head", "neck_01"], "boot_l": ["foot_l", "ball_l", "calf_l"], "boot_r": ["foot_r", "ball_r", "calf_r"], "glove_l": ["hand_l", "lowerarm_l"], "glove_r": ["hand_r", "lowerarm_r"],
         "belt": ["pelvis", "spine_01"], "collar": ["spine_02", "neck_01"], "pad_l": ["thigh_l", "calf_l"], "pad_r": ["thigh_r", "calf_r"]}
CH = {}
for n, p in BP.items():
    if p: CH.setdefault(p, []).append(n)
def seg_t(P, h, t): d = t - h; tt = np.clip(((P - h) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - (h + tt[:, None] * d), axis=1), tt
VW = np.array(M.V); vshell = np.zeros(len(VW), int)
for f, s in zip(M.F, M.S):
    for i in f: vshell[i] = SHELLS.index(s)
W = {n: np.zeros(len(VW)) for n in BH}
for si, sname in enumerate(SHELLS):
    idx = np.where(vshell == si)[0]
    if not len(idx): continue
    P = VW[idx]; cand = ALLOW[sname]; D = np.stack([seg_t(P, *BH[b])[0] for b in cand], 1); T = np.stack([seg_t(P, *BH[b])[1] for b in cand], 1)
    if sname == "head":                                     # whole head on the head bone; the lowest rim blends into the neck
        wn = np.clip((156.0 - P[:, 2]) / 6.0, 0, 0.4); W["head"][idx] += 1 - wn; W["neck_01"][idx] += wn; continue
    if sname.startswith("boot_"):                           # rigid sole / foot (no calf share, so planted soles do not creep); only the shaft top follows the shin
        sd = sname[-1]; zc = np.clip((P[:, 2] - 10.0) / 12.0, 0, 1); wc = zc * zc * (3 - 2 * zc); xb = np.clip((P[:, 0] - 8.5) / 4.0, 0, 1); wb = xb * xb * (3 - 2 * xb) * (1 - wc)
        W["calf_" + sd][idx] += wc; W["ball_" + sd][idx] += wb; W["foot_" + sd][idx] += 1 - wc - wb; continue
    k = D.argmin(1)
    for j, vi in enumerate(idx):
        b = cand[k[j]]; t = T[j, k[j]]; w = {b: 1.0}; par = BP[b]; kids = [c for c in CH.get(b, []) if c in cand]
        if t < 0.22 and par in cand: a = 0.5 * (1 - t / 0.22); w = {b: 1 - a, par: a}
        elif t > 0.78 and kids:
            kid = min(kids, key=lambda c: np.linalg.norm(VW[vi] - BH[c][0])); a = 0.5 * (t - 0.78) / 0.22; w = {b: 1 - a, kid: a}
        for bb, ww in w.items(): W[bb][vi] += ww
for n, wv in W.items():
    if wv.max() > 0:
        g = cage_obj.vertex_groups.new(name=n)
        for i in np.where(wv > 0)[0]: g.add([int(i)], float(wv[i]), 'REPLACE')
REP["parts"]["weightedBones"] = sorted(n for n, wv in W.items() if wv.max() > 0)
# ---------------------------------------------------------------- LODs
def make_lod(name, levels, target_tris):
    o = cage_obj.copy(); o.data = CAGE.copy(); o.name = name; o.data.name = name; SC.collection.objects.link(o)
    s_ = o.modifiers.new("ss", 'SUBSURF'); s_.levels = levels; s_.render_levels = levels; s_.uv_smooth = 'PRESERVE_BOUNDARIES'; s_.use_creases = True
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
    o.modifiers.clear(); old = o.data; o.data = me; me.name = name; bpy.data.meshes.remove(old)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.to_mesh(me); bm.free()
    REP.setdefault("subdividedTriangles", {})[name] = len(me.polygons)
    if target_tris and len(me.polygons) > target_tris:
        dm = o.modifiers.new("dec", 'DECIMATE'); dm.ratio = target_tris / len(me.polygons); dm.use_collapse_triangulate = True
        me2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
        o.modifiers.clear(); o.data = me2; bpy.data.meshes.remove(me); me = me2; me.name = name
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    with bpy.context.temp_override(active_object=o, selected_objects=[o], selected_editable_objects=[o], object=o):
        bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4); bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    REP.setdefault("torsoWeightFix", {})[name] = {k: v for k, v in GW.apply_blender(o, [b.name for b in arm_data.bones], {n: BH[n][0] for n in BH}, {n: BH[n][1] for n in BH},
                                                                                     (100.0, -100.0, 100.0))[0].items() if k != "changedIndices"}
    for p in me.polygons: p.use_smooth = True
    am = o.modifiers.new("armature", 'ARMATURE'); am.object = arm_obj; o.parent = arm_obj
    return o
LOD = [make_lod("SK_Engineer_LOD0", 2, 23500),make_lod("SK_Engineer_LOD1", 2, 11000), make_lod("SK_Engineer_LOD2", 1, 4300)]
REP["lods"] = {o.name: {"triangles": len(o.data.polygons), "vertices": len(o.data.vertices)} for o in LOD}
MAT = bpy.data.materials.new("MI_Engineer"); MAT.use_nodes = True; MAT.use_backface_culling = True
for o in LOD + [cage_obj]: o.data.materials.append(MAT)
cage_obj.hide_render = True; cage_obj.hide_viewport = True
for o in LOD[1:]: o.hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "Engineer_model.blend"), compress=True)
json.dump(REP, open(os.path.join(OUT, "data", "model-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("G006_MODEL_OK", REP["lods"], flush=True)
