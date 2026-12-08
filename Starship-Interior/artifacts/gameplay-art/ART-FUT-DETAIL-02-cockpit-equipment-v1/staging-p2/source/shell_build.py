# ART-FUT-DETAIL-02 cockpit equipment v1 (Claude): display shell builder for P1 (centre, 9 parts) and P2 (left, 9 parts), derived from
# p1_build.py of the delivered staging-p1 (frozen there). The two shells have the same nine-part structure and the same depth layers; only
# the screen frame and five half sizes differ, so every P1 design value is written as an offset from them (housing HA/HU, bezel BA/BU,
# screen face FA/FU, handle half length LH). With BATCH=P1 this reproduces the delivered P1 geometry (checked against staging-p1).
# The screen faces n00088 / n00130, the text planes instrument0/1, ConsoleBridge r3 and everything else stay untouched.
# Design (screen frame: a = N x U (right), u = screen up, n = screen normal toward the pilot; text plane at n = 0, face at n = -0.30):
#   housing   rounded shell with a front chamfer, a larger back chamfer and a parting seam (front carrier / rear cover)
#   bezel     frame with outer chamfers and a glass-retaining seam 0.25 cm outside the screen face; the area under the face is hidden
#   handles   rail on the bezel side + two standoffs + a grip bar with a rubber sleeve
#   clips     bezel retaining clips with one real-size button-head screw each (the old parts were ~2.2 cm spheres)
#   hood      sheet visor: 0.4 cm top plate with a turned-down front lip and two end gussets, hollow below (was a 2.5 cm slab)
# Every part stays inside its own original box (build guard + shell_check.py), keeps its own pivot: vertices relative to the contract
# origin like batch_000.fbx. Three LODs per part, one material slot (MI_K01_EquipA) on the shared 2K atlas A: P1 packs into the left
# half, P2 into the right half. Face attributes "zone" (coat light / coat dark / bare metal / rubber) and "unseen" feed the bake.
# Usage: blender --background --factory-startup --python shell_build.py -- <Starship-Unreal-Lab dir> <fbx_raw dir> <out dir> <P1|P2>
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, FBXRAW, OUT, BATCH = argv[:4]
CFG = {"P1": {"group": "P1_centre_display_shell", "plane": 0, "half": 0, "HA": 71.5, "HU": 39.0, "BA": 67.75, "BU": 35.25, "FA": 65.0, "FU": 32.5, "LH": 17.88, "HR": 3.0, "BR": 1.5},
       "P2": {"group": "P2_left_display_shell", "plane": 1, "half": 1, "HA": 40.0, "HU": 23.5, "BA": 36.25, "BU": 19.75, "FA": 33.5, "FU": 17.0, "LH": 9.35, "HR": 3.12, "BR": 2.45}}[BATCH]
HA, HU, BA, BU, FA, FU, LH = (CFG[k] for k in ("HA", "HU", "BA", "BU", "FA", "FU", "LH")); H0 = 0.5 * CFG["half"]   # H0: left edge of this batch's atlas half
HR, BR = CFG["HR"], CFG["BR"]   # housing / bezel corner radius in a-u: the P2 frame's a axis has a world x part, so there the corner radius sets the
                                # world box (P2 originals: housing 3.12, bezel 1.82 + 0.56 chamfer measured); P1 keeps its delivered 3.0 / 1.5
# P2 corner fits (Codex MAIN203: no pressed-back vertices, keep faces planar): in the tilted P2 frame the world box is reached at 3D corners,
# so the rail ends, clip back corners and gusset ends are cut by design instead of trimming vertices. P1 keeps its delivered values.
FIT = {"P1": {"railEnd": 0.48, "railCh1": 0.0, "railCh2": None, "clipCh": (0.12, 0.0, 0.0), "clipHalfU": 1.0, "gussetOut": 0.75, "plateEnd": 0.35},
       "P2": {"railEnd": 0.9, "railCh1": 0.12, "railCh2": 0.12, "clipCh": (0.3, 0.25, 0.25), "clipHalfU": 0.95, "gussetOut": 0.6, "plateEnd": 0.28}}[BATCH]
sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
for d in ("fbx", "blend", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-02-cockpit-equipment.json"), encoding="utf-8"))
REF = {p["id"]: p for p in CON["referenceParts"] + CON["protectedParts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
PARTS = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}
P1 = CON["groups"][CFG["group"]]                            # this batch's nine parts (name kept from p1_build.py)
T0 = CON["displayTextPlanes"][CFG["plane"]]; S = np.array(T0["position"]); N = np.array(T0["normal"]); U = np.array(T0["up"])
A = np.array([0.0, 1.0, 0.0]) if BATCH == "P1" else np.cross(N, U) / np.linalg.norm(np.cross(N, U))   # P1: exactly +Y as delivered
REP = {"batch": BATCH, "parts": {}, "frame": {"origin": S.tolist(), "a": A.tolist(), "u": U.tolist(), "n": N.tolist()}, "halfSizes": {k: CFG[k] for k in ("HA", "HU", "BA", "BU", "FA", "FU", "LH")}}
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for blk in (bpy.data.meshes, bpy.data.materials): [blk.remove(x) for x in list(blk)]
SC = bpy.context.scene
def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in SC.collection.children: SC.collection.children.link(c)
    return c
def Bv(w): return Vector((w[0] / 100.0, -w[1] / 100.0, w[2] / 100.0))
def W(a, u, n): return S + a * A + u * U + n * N             # screen frame -> Unreal cm
# ---------------------------------------------------------------- context (originals, source FBX, world placed; renders only)
def srgb2lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
MC = {}
def srcmat(mid):
    if mid in MC: return MC[mid]
    m = MATS[mid]; mat = bpy.data.materials.new("SRC_" + mid); mat.use_nodes = True; bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = tuple(srgb2lin(m["color"][k]) for k in "rgb") + (1,); bs.inputs["Metallic"].default_value = m["metallic"]; bs.inputs["Roughness"].default_value = m["roughness"]
    em = [m["emission"][k] for k in "rgb"]
    if max(em) > 0: bs.inputs["Emission Color"].default_value = tuple(srgb2lin(x) for x in em) + (1,); bs.inputs["Emission Strength"].default_value = 1.0
    MC[mid] = mat; return mat
SKIP = ("Kestrel/ExteriorP2", "Kestrel/HullArmor", "Kestrel/Canopy", "Kestrel/CockpitLowerPressureSkin")
ctx = [pid for pid, p in PARTS.items() if p["boundsMax"][0] >= 640 and p["boundsMin"][0] <= 900 and abs(p["boundsMin"][1] + p["boundsMax"][1]) / 2 <= 240
       and p["boundsMax"][2] >= -5 and p["boundsMin"][2] <= 200 and not p["sourcePath"].startswith(SKIP)]
SRC = {}
for pid in sorted(ctx):
    p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid); V = np.array(m["vertices"], float) * [100, -100, 100] + p["origin"]; SRC[pid] = V
    me = bpy.data.meshes.new("SRC_%s_%s" % (pid, p["name"])); me.from_pydata([tuple(Bv(v)) for v in V], [], [tuple(t) for t in m["polygons"]]); me.update()
    me.materials.append(srcmat(p["slots"][0])); o = bpy.data.objects.new(me.name, me)
    coll("SRC_%s_Original" % BATCH if pid in P1 else "SRC_Context").objects.link(o)
for pid in P1:                                              # the frame must reproduce each original's measured extents (sanity, not a fit)
    L = np.stack([(SRC[pid] - S) @ A, (SRC[pid] - S) @ U, (SRC[pid] - S) @ N], 1); REP["parts"][pid] = {"originalScreenFrameMin": np.round(L.min(0), 3).tolist(), "originalScreenFrameMax": np.round(L.max(0), 3).tolist()}
# ---------------------------------------------------------------- geometry kernel (screen-frame cm in, closed by construction)
ZONES = {"coat_light": 0, "coat_dark": 1, "bare_metal": 2, "rubber": 3}
class Mesh:                                                  # a zone name ending in "!" marks a face nobody can see (texel density x0.25)
    def __init__(s): s.V, s.F, s.Z, s.H = [], [], [], []
    def v(s, p): s.V.append(p); return len(s.V) - 1
    def f(s, idx, zone): s.F.append(list(idx)); s.Z.append(ZONES[zone.rstrip("!")]); s.H.append(int(zone.endswith("!")))
def rr(c0, c1, h0, h1, r, seg, k, n0=2, n1=6, plane="au"):  # rounded rectangle loop CCW in (first, second) axes at third = k; straight sides split
    pts, arcs = [], []
    for (s0, s1, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        q0, q1 = c0 + s0 * (h0 - r), c1 + s1 * (h1 - r)
        arcs.append([(q0 + r * math.cos(math.radians(a0 + 90.0 * j / seg)), q1 + r * math.sin(math.radians(a0 + 90.0 * j / seg))) for j in range(seg + 1)])
    for i, arc in enumerate(arcs):
        pts += arc; nxt = arcs[(i + 1) % 4][0]; n = n0 if i % 2 == 0 else n1
        pts += [tuple(x + (y - x) * j / n for x, y in zip(arc[-1], nxt)) for j in range(1, n)]
    if plane == "au": return [(p[0], p[1], k) for p in pts]
    if plane == "nu": return [(k, p[1], p[0]) for p in pts]      # first axis n, second u, constant a
    raise ValueError(plane)
def stitch(m, A_, B_, zone, flip=False):
    n = len(A_)
    for i in range(n):
        q = (A_[i], A_[(i + 1) % n], B_[(i + 1) % n], B_[i]); m.f(q[::-1] if flip else q, zone)
def loops_solid(m, loops, zones, flip=False):               # loops ordered along the extrusion; caps on both ends; zones per band (+2 caps)
    I = [[m.v(p) for p in lp] for lp in loops]
    m.f(I[0][::-1] if not flip else I[0], zones[0])
    for k, (a_, b_) in enumerate(zip(I, I[1:])): stitch(m, a_, b_, zones[k + 1], flip)
    m.f(I[-1] if not flip else I[-1][::-1], zones[-1])
def lathe_n(m, c, prof, seg, zone, rot=0.0):                # solid of revolution about the screen-normal axis through c = (a, u); prof (radius, n)
    rings = [[m.v((c[0] + r * math.cos(rot + 2 * math.pi * k / seg), c[1] + r * math.sin(rot + 2 * math.pi * k / seg), n)) for k in range(seg)] for (r, n) in prof[1:-1]]
    b, t = m.v((c[0], c[1], prof[0][1])), m.v((c[0], c[1], prof[-1][1]))
    for k in range(seg): m.f((b, rings[0][(k + 1) % seg], rings[0][k]), zone)
    for a_, b_ in zip(rings, rings[1:]): stitch(m, a_, b_, zone)
    for k in range(seg): m.f((t, rings[-1][k], rings[-1][(k + 1) % seg]), zone)
def tube_u(m, a, n, u0, u1, r, seg, zone, nseg=1):          # closed cylinder along the screen-up axis
    rings = [[m.v((a + r * math.cos(2 * math.pi * k / seg), u0 + (u1 - u0) * j / nseg, n + r * math.sin(2 * math.pi * k / seg))) for k in range(seg)] for j in range(nseg + 1)]
    b, t = m.v((a, u0, n)), m.v((a, u1, n))
    for k in range(seg): m.f((b, rings[0][k], rings[0][(k + 1) % seg]), zone)
    for a_, b_ in zip(rings, rings[1:]): stitch(m, a_, b_, zone, flip=True)
    for k in range(seg): m.f((t, rings[-1][(k + 1) % seg], rings[-1][k]), zone)
def box_rr(m, a0, a1, u0, u1, n0, n1, r, seg, ch, zone, n_a=1, n_u=2):   # rounded (in a-u) box along n with chamfers on both n ends
    ca, cu, ha, hu = (a0 + a1) / 2, (u0 + u1) / 2, (a1 - a0) / 2, (u1 - u0) / 2
    if ch > 0:
        L = [rr(ca, cu, ha - ch, hu - ch, max(r - ch, 0.02), seg, n0, n_a, n_u), rr(ca, cu, ha, hu, r, seg, n0 + ch, n_a, n_u),
             rr(ca, cu, ha, hu, r, seg, n1 - ch, n_a, n_u), rr(ca, cu, ha - ch, hu - ch, max(r - ch, 0.02), seg, n1, n_a, n_u)]
    else: L = [rr(ca, cu, ha, hu, r, seg, n0, n_a, n_u), rr(ca, cu, ha, hu, r, seg, n1, n_a, n_u)]
    loops_solid(m, L, [zone] * (len(L) + 1))
def box(m, a0, a1, u0, u1, n0, n1, zone):                   # plain box along n
    loops_solid(m, [[(a0, u0, k), (a1, u0, k), (a1, u1, k), (a0, u1, k)] for k in (n0, n1)], [zone] * 3)
def prism_nu(m, poly, a0, a1, zone, nseg=1):                # polygon in (n, u), CCW, extruded along a from a0 to a1 (ends capped); nseg splits the long sides
    L = [[(a0 + (a1 - a0) * j / nseg, u, n) for (n, u) in poly] for j in range(nseg + 1)]; loops_solid(m, L, [zone] * (nseg + 2), flip=True)
# ---------------------------------------------------------------- the nine parts, three LODs each
def housing(lod):                                           # P1 n00079: a +-HA 71.5, u +-HU 39, n -13.15 .. -3.65 (P2 n00121 the same depth)
    m = Mesh(); seg, fc, bc, sa, su = ((6, 0.6, 1.4, 12, 6), (3, 0.6, 1.4, 12, 6), (2, 0.6, 1.4, 4, 2))[lod]; r = HR; nf, nb = -3.65, -13.15
    L = [rr(0, 0, BA - 0.15, BU - 0.15, BR - 0.15, seg, nf, sa, su)]   # front face under the bezel (hidden: the bezel is sunk 1 cm into the housing)
    L += [rr(0, 0, HA - fc, HU - fc, r - fc, seg, nf, sa, su), rr(0, 0, HA, HU, r, seg, nf - fc, sa, su)]   # the original's box corners are chamfered too:
    if lod == 0: L += [rr(0, 0, HA, HU, r, seg, -6.40, 12, 6), rr(0, 0, HA - 0.2, HU - 0.2, r - 0.2, seg, -6.40, 12, 6), rr(0, 0, HA - 0.2, HU - 0.2, r - 0.2, seg, -6.65, 12, 6), rr(0, 0, HA, HU, r, seg, -6.65, 12, 6)]
    else: L += [rr(0, 0, HA, HU, r, seg, -6.40, sa, su), rr(0, 0, HA, HU, r, seg, -6.65, sa, su)]   # flat seam band: LOD faces stay on one LOD0 UV island each
    L += [rr(0, 0, HA, HU, r, seg, nb + bc, sa, su), rr(0, 0, HA - bc, HU - bc, r - bc, seg, nb, sa, su)]   # a square corner would leave its world box
    loops_solid(m, L, ["coat_light!"] + ["coat_light"] * (len(L) - 1) + ["coat_light!"]); return m   # back face: toward the canopy, not seen from the cockpit
def bezel(lod):                                             # P1 n00080: a +-BA 67.75, u +-BU 35.25, n -4.65 .. -1.15; screen face a +-FA, u +-FU at n -0.30
    m = Mesh(); seg, sa, su = ((4, 12, 6), (2, 12, 6), (1, 4, 2))[lod]; nb, nf, c = -4.65, -1.15, 0.6   # 0.6 chamfers front and back (the original's are 0.56)
    L = [rr(0, 0, BA - c, BU - c, BR - c, seg, nb, sa, su), rr(0, 0, BA, BU, BR, seg, nb + c, sa, su), rr(0, 0, BA, BU, BR, seg, nf - c, sa, su),
         rr(0, 0, BA - c, BU - c, BR - c, seg, nf, sa, su)]
    if lod == 0: L += [rr(0, 0, FA + 0.45, FU + 0.45, 0.4, seg, nf, 12, 6), rr(0, 0, FA + 0.45, FU + 0.45, 0.4, seg, nf - 0.25, 12, 6), rr(0, 0, FA + 0.25, FU + 0.25, 0.3, seg, nf - 0.25, 12, 6),
                       rr(0, 0, FA + 0.25, FU + 0.25, 0.3, seg, nf, 12, 6)]
    elif lod == 1: L += [rr(0, 0, FA + 0.45, FU + 0.45, 0.4, seg, nf, sa, su), rr(0, 0, FA + 0.25, FU + 0.25, 0.3, seg, nf, sa, su)]   # flat seam footprint (UV islands, see housing)
    else: L += [rr(0, 0, FA + 0.35, FU + 0.35, 0.35, seg, nf, sa, su)]
    loops_solid(m, L, ["coat_dark!"] + ["coat_dark"] * (len(L) - 1) + ["coat_dark!"]); return m   # back face inside the housing, centre behind the screen face
def handle(lod, side):                                      # P1 n00081 (side -1) / n00084 (+1): a BA+0.05 .. BA+2.85 outward, u +-LH 17.88, n -1.95 .. 0.55
    m = Mesh(); s = side; ur, us, ug, ub = LH - FIT["railEnd"], LH - 2.28, LH - 2.88, LH - 6.38   # rail end, standoff centre, grip end, sleeve end (P1 17.4/15.6/15/11.5)
    def A_(x0, x1): return (min(s * x0, s * x1), max(s * x0, s * x1))
    if lod < 2:
        seg, ch = ((4, 0.12), (2, FIT["railCh1"]))[lod]
        a0, a1 = A_(BA + 0.05, BA + 0.85); box_rr(m, a0, a1, -ur, ur, -1.95, -1.15, 0.35, seg, ch, "bare_metal")       # rail on the bezel side (the original's back corners are cut)
        for uc in (-us, us):
            a0, a1 = A_(BA + 0.75, BA + 2.15); box_rr(m, a0, a1, uc - 1.6, uc + 1.6, -1.75, -0.05, 0.5, seg, ch, "bare_metal")   # standoffs
        bs = (16, 10)[lod]; tube_u(m, s * (BA + 2.05), -0.55, -ug, ug, 0.62, bs, "bare_metal")                            # grip bar Ø1.24
        tube_u(m, s * (BA + 2.05), -0.55, -ub, ub, 0.78, bs, "rubber", nseg=4 if lod == 0 else 1)                          # rubber sleeve Ø1.56
    else:                                                   # plain boxes, one per LOD0 element, so each box face maps onto one LOD0 UV island
        if FIT["railCh2"] is None: box(m, *A_(BA + 0.05, BA + 0.85), -ur, ur, -1.95, -1.15, "bare_metal")
        else: box_rr(m, *A_(BA + 0.05, BA + 0.85), -ur, ur, -1.95, -1.15, 0.35, 1, FIT["railCh2"], "bare_metal")   # P2: chamfered rail
        for uc in (-us, us): box(m, *A_(BA + 0.75, BA + 2.15), uc - 1.6, uc + 1.6, -1.75, -0.05, "bare_metal")
        box(m, *A_(BA + 1.27, BA + 2.83), -ub, ub, -1.33, 0.23, "rubber")
        for u0, u1 in ((-ug, -(ub - 0.2)), (ub - 0.2, ug)): box(m, *A_(BA + 1.43, BA + 2.67), u0, u1, -1.17, 0.07, "bare_metal")   # ends inside the sleeve: no shared end face
    return m
def clip(lod, ca, cu):                                      # P1 n00082/83/85/86: a BA-0.35 .. BA+1.85, u cu +-1.1, n -2.9 .. -1.7
    m = Mesh(); s = 1 if ca > 0 else -1; a0, a1 = min(s * (BA - 0.3), s * (BA + 1.75)), max(s * (BA - 0.3), s * (BA + 1.75))
    seg, hs = ((3, 16), (2, 8), (1, 6))[lod]; ch, hu = FIT["clipCh"][lod], FIT["clipHalfU"]
    box_rr(m, a0, a1, cu - hu, cu + hu, -2.88, -2.02, 0.35, seg, ch, "coat_dark", 1, 1)
    if lod < 2: lathe_n(m, (s * (BA + 0.8), cu), [(0, -2.10), (0.45, -2.10), (0.45, -1.98), (0.40, -1.86), (0.24, -1.76), (0, -1.73)] if lod == 0 else [(0, -2.10), (0.45, -2.10), (0.45, -1.90), (0, -1.76)], hs, "bare_metal")
    return m
def hood(lod):                                              # P1 n00087: a +-(BA+0.75), u BU+0.2 .. BU+2.7, n -6.4 .. 9.6; rear 2.75 cm inside the housing
    m = Mesh(); b = BU                                      # the original's (u, n) box corners are cut by ~0.4, so every outer corner here is cut too
    if lod < 2:
        r, arc, ns = (1.2, 4, 8) if lod == 0 else (0.6, 2, 4)
        poly = [(-6.0, b + 2.7)] + [(9.6 - r + r * math.cos(math.radians(90 - 90 * j / arc)), b + 2.7 - r + r * math.sin(math.radians(90 - 90 * j / arc))) for j in range(arc + 1)]
        poly += [(9.6, b + 0.65), (9.4, b + 0.2), (9.2, b + 0.2), (9.2, b + 2.3), (-6.4, b + 2.3)]
        prism_nu(m, poly, -(BA + FIT["plateEnd"]), BA + FIT["plateEnd"], "coat_light", ns)
    else:
        pe = BA + FIT["plateEnd"]; prism_nu(m, [(-6.0, b + 2.7), (8.4, b + 2.7), (9.6, b + 1.5), (9.6, b + 0.65), (9.4, b + 0.2), (9.2, b + 0.2), (9.2, b + 2.3), (-6.4, b + 2.3)], -pe, pe, "coat_light", 2)   # LOD0 arc -> one facet
    for s in (-1, 1):                                        # end gussets on every LOD, a little inside the plate / lip faces so no face is shared
        g = [(-6.35, b + 0.7), (-5.9, b + 0.25), (9.1, b + 0.25), (9.55, b + 0.7), (9.55, b + 2.2), (9.1, b + 2.65), (-5.9, b + 2.65), (-6.35, b + 2.2)]
        go = BA + FIT["gussetOut"]; prism_nu(m, g, min(s * (BA + 0.2), s * go), max(s * (BA + 0.2), s * go), "coat_light")
    return m
ROLES = [("Housing", lambda l: housing(l)), ("Bezel", lambda l: bezel(l)), ("HandleL", lambda l: handle(l, -1)),   # contract group order, same for P1 and P2
         ("ClipLB", lambda l: clip(l, -(BA + 0.75), -(BU - 2.75))), ("ClipLT", lambda l: clip(l, -(BA + 0.75), BU - 2.75)), ("HandleR", lambda l: handle(l, 1)),
         ("ClipRB", lambda l: clip(l, BA + 0.75, -(BU - 2.75))), ("ClipRT", lambda l: clip(l, BA + 0.75, BU - 2.75)), ("Hood", lambda l: hood(l))]
BUILD = dict(zip(P1, ROLES))
SMOOTH = {"Housing": 35, "Bezel": 35, "HandleL": 50, "HandleR": 50, "ClipLB": 50, "ClipLT": 50, "ClipRB": 50, "ClipRT": 50, "Hood": 35}
MAT = bpy.data.materials.new("MI_K01_EquipA"); MAT.use_nodes = True; MAT.use_fake_user = True
def orient_shells(bm):                                      # every closed shell outward: flip any connected shell whose signed volume is negative
    bm.faces.ensure_lookup_table(); seen, total, flipped = set(), 0.0, 0
    for f0 in bm.faces:
        if f0.index in seen: continue
        comp, stack = [], [f0]; seen.add(f0.index)
        while stack:
            f = stack.pop(); comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); stack.append(g)
        vol = sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i + 1].co)) for f in comp for i in range(1, len(f.verts) - 1)) / 6.0
        if vol < 0:
            for f in comp: f.normal_flip()
            flipped += 1
        total += abs(vol)
    return total, flipped
OBJ = {}
for pid in P1:
    role, fn = BUILD[pid]; ref = REF[pid]; O = np.array(ref["origin"])
    for lod in range(3):
        m = fn(lod); name = "SM_K01_%s_%s_LOD%d" % (ref["name"], role, lod)
        Wv = np.array([W(*p) for p in m.V]); lo_b, hi_b = np.array(ref["boundsMin"]), np.array(ref["boundsMax"])
        # corner trim: in a tilted frame (P2) the world box is reached at 3D corners the frame offsets cannot see; vertices past a box face
        # are pressed back onto it along that world axis (the cut the original's own corners show). > 0.35 cm would be a design error.
        Wc = np.clip(Wv, lo_b, hi_b); mv = np.abs(Wc - Wv).max(1); moved = mv > 1e-9
        if mv.max() > 0.35: raise RuntimeError("%s needs a %.3f cm corner trim at frame %s: fix the design" % (name, mv.max(), np.round(m.V[int(mv.argmax())], 2)))
        Wv = np.where(moved[:, None], Wc, Wv); REP["parts"][pid].setdefault("cornerTrim", {})["LOD%d" % lod] = {"vertices": int(moved.sum()), "maxCm": round(float(mv.max()), 4),
            "worstFrameAUN": np.round(m.V[int(mv.argmax())], 3).tolist() if mv.max() > 1e-4 else None}
        npl = max([float(np.abs((Wv[f] - Wv[f].mean(0)) @ np.linalg.svd(Wv[f] - Wv[f].mean(0))[2][2]).max()) for f in m.F if len(f) > 3] or [0.0])
        REP["parts"][pid].setdefault("maxPolygonNonPlanarityCm", {})["LOD%d" % lod] = round(npl, 6)   # before triangulation: 0 = every quad / cap flat
        exc = max(float((lo_b - Wv).max()), float((Wv - hi_b).max()))
        if exc > 0.001: raise RuntimeError("%s leaves its own original box by %.4f cm" % (name, exc))
        verts = [tuple(Bv(w) - Bv(O)) for w in Wv]              # relative to the part pivot, as in batch_000.fbx
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], m.F); me.update(); me.materials.append(MAT)
        zl = me.attributes.new("zone", 'INT', 'FACE'); zl.data.foreach_set("value", m.Z); me.attributes.new("unseen", 'INT', 'FACE').data.foreach_set("value", m.H)
        bm = bmesh.new(); bm.from_mesh(me); vol, flipped = orient_shells(bm)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.normal_update()
        _, reflip = orient_shells(bm)                       # per-shell signed volume again on the triangles (trimmed quads may be non-planar)
        if reflip: raise RuntimeError("%s: %d shells still inward after triangulation" % (name, reflip))
        bad = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        for e in bm.edges: a = e.calc_face_angle(); e.smooth = a is not None and a < math.radians(SMOOTH[role])
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me); bm.free(); me.update()
        if bad: raise RuntimeError("%s: %d non-manifold edges" % (name, bad))
        o = bpy.data.objects.new(name, me); o.location = Bv(O); coll("%s_LOD%d" % (BATCH, lod)).objects.link(o); OBJ[name] = o
        REP["parts"][pid].setdefault("lods", {})["LOD%d" % lod] = {"name": name, "triangles": len(me.polygons), "volumeCm3": round(vol * 1e6, 3)}
        print("BUILT", name, len(me.polygons), flush=True)
# ---------------------------------------------------------------- UVs: LOD0 smart projection, all nine packed together into u 0..0.5; LOD1/2 transferred from LOD0
def edit_uv(objs, ops):
    for x in list(SC.objects): x.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    with bpy.context.temp_override(active_object=objs[0], selected_objects=objs, selected_editable_objects=objs, object=objs[0]):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); ops(); bpy.ops.object.mode_set(mode='OBJECT')
L0 = [OBJ[n] for n in OBJ if n.endswith("LOD0")]
for o in L0: o.data.uv_layers.new(name="UVMap")
for o in L0: edit_uv([o], lambda: bpy.ops.uv.smart_project(angle_limit=math.radians(46), island_margin=0.003, area_weight=0.0, correct_aspect=True, scale_to_bounds=False))   # 46: 45-degree chamfers join a face
edit_uv(L0, lambda: bpy.ops.uv.average_islands_scale())
def tri_data(o):                                            # all faces are triangles here; per-loop UVs, triangle loop indices, local corners
    me = o.data; nt = len(me.polygons); ls = np.zeros(nt, int); me.polygons.foreach_get("loop_start", ls); LI = ls[:, None] + np.arange(3)[None]
    vi = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", vi); co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)[vi[LI]] * 100.0, LI, vi
def get_uv(o): uv = np.zeros(len(o.data.loops) * 2); o.data.uv_layers["UVMap"].data.foreach_get("uv", uv); return uv.reshape(-1, 2)
def islands(o):                                             # triangles joined across an edge when both corner UVs agree
    TR, LI, vi = tri_data(o); uv = get_uv(o); par = list(range(len(LI))); seen = {}
    def root(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for t, li in enumerate(LI):
        for k in range(3):
            a, b = li[k], li[(k + 1) % 3]; key = (min(vi[a], vi[b]), max(vi[a], vi[b])); here = {vi[a]: uv[a], vi[b]: uv[b]}
            if key in seen:
                t2, there = seen[key]
                if all(np.abs(here[v] - there[v]).max() < 1e-6 for v in key): par[root(t)] = root(t2)
            else: seen[key] = (t, here)
    return np.array([root(t) for t in range(len(LI))])
def set_uv(o, uv): o.data.uv_layers["UVMap"].data.foreach_set("uv", uv.ravel())
def tri_area2(P): return np.abs((P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 1, 1] - P[:, 0, 1]) * (P[:, 2, 0] - P[:, 0, 0])) / 2
REP["uvLayout"] = {"unseenScale": 0.25, "unseenPatches": {}, "ringIslandsSplit": {}}
for o in L0:
    TRo, LI, _ = tri_data(o); uv = get_uv(o); isl = islands(o); hid = np.zeros(len(LI), int); o.data.attributes["unseen"].data.foreach_get("value", hid); n = 0
    for k in np.unique(isl):                                # unseen faces of each island: own loops scaled x0.25 about their centre (splits them off)
        tt = np.where((isl == k) & (hid == 1))[0]
        if len(tt): lp = np.unique(LI[tt]); c = uv[lp].mean(0); uv[lp] = c + 0.25 * (uv[lp] - c); n += 1
    set_uv(o, uv); REP["uvLayout"]["unseenPatches"][o.name] = n
    isl = islands(o); uv = get_uv(o); m = 0; Fw = (TRo.mean(1) / 100.0 + np.array(o.location)) * 100.0 * [1, -1, 1] - S   # face centres, screen frame
    fa, fu = Fw @ A, Fw @ U
    for k in np.unique(isl):                                # ring islands (a frame face around an opening: <25 % of their UV box is used) are cut
        tt = np.where(isl == k)[0]; P = uv[LI[tt]]; bb = P.reshape(-1, 2).max(0) - P.reshape(-1, 2).min(0)   # into four straight strips at the corners
        if tri_area2(P).sum() >= 0.25 * bb[0] * bb[1] or len(tt) < 8: continue
        ca, cu = (fa[tt].max() + fa[tt].min()) / 2, (fu[tt].max() + fu[tt].min()) / 2; ha, hu = (fa[tt].max() - fa[tt].min()) / 2, (fu[tt].max() - fu[tt].min()) / 2
        side = np.where(np.abs(fa[tt] - ca) / max(ha, 1e-6) >= np.abs(fu[tt] - cu) / max(hu, 1e-6), np.where(fa[tt] > ca, 0, 1), np.where(fu[tt] > cu, 2, 3))
        for sd in range(4):
            lp = np.unique(LI[tt[side == sd]]); uv[lp] += ((sd + 1) * 1.2 * bb.max(), 0.0)
        m += 1
    set_uv(o, uv); REP["uvLayout"]["ringIslandsSplit"][o.name] = m
allu = np.concatenate([get_uv(o) for o in L0]); lo, hi = allu.min(0), allu.max(0); s = min(0.48 / (hi[0] - lo[0]), 0.98 / (hi[1] - lo[1]))
for o in L0: set_uv(o, (get_uv(o) - lo) * s + (H0 + 0.01, 0.01))   # everything inside this batch's half first, then two specks pin the box corners
dm = bpy.data.meshes.new("UVBOX"); dm.from_pydata([(0, 0, 0), (0.001, 0, 0), (0, 0.001, 0), (1, 0, 0), (1.001, 0, 0), (1, 0.001, 0)], [], [(0, 1, 2), (3, 4, 5)])
dm.uv_layers.new(name="UVMap").data.foreach_set("uv", [H0, 0, H0 + 0.0004, 0, H0, 0.0004, H0 + 0.5, 1, H0 + 0.4996, 1, H0 + 0.5, 0.9996]); dummy = bpy.data.objects.new("UVBOX", dm); SC.collection.objects.link(dummy)
edit_uv(L0 + [dummy], lambda: bpy.ops.uv.pack_islands(udim_source='ORIGINAL_AABB', rotate=True, rotate_method='CARDINAL', scale=True, margin_method='FRACTION', margin=0.0025))   # 5 px at 2048
bpy.data.objects.remove(dummy, do_unlink=True); bpy.data.meshes.remove(dm)
allu = np.concatenate([get_uv(o) for o in L0]); REP["uvLayout"]["bounds"] = [np.round(allu.min(0), 5).tolist(), np.round(allu.max(0), 5).tolist()]
if allu[:, 0].max() > H0 + 0.5 or allu[:, 0].min() < H0 or allu[:, 1].min() < 0 or allu[:, 1].max() > 1: raise RuntimeError("%s UVs leave their half: %s" % (BATCH, REP["uvLayout"]["bounds"]))
def pt_tri_dist(P, TR):                                     # (len(P), len(TR)) point-to-triangle distances
    A_, Bt, C = TR[None, :, 0], TR[None, :, 1], TR[None, :, 2]; p = P[:, None, :]
    ab, ac, ap = Bt - A_, C - A_, p - A_; d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1); bp = p - Bt; d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1)
    cp = p - C; d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1); va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = va + vb + vc; den = np.where(np.abs(den) < 1e-30, 1e-30, den); q = A_ + ab * (vb / den)[..., None] + ac * (vc / den)[..., None]
    def sd(n, d): return np.where(np.abs(d) < 1e-30, 0, n / np.where(np.abs(d) < 1e-30, 1, d))
    for mask, val in (((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), Bt + (C - Bt) * sd(d4 - d3, (d4 - d3) + (d5 - d6))[..., None]),
                      ((vb <= 0) & (d2 >= 0) & (d6 <= 0), A_ + ac * sd(d2, d2 - d6)[..., None]), ((vc <= 0) & (d1 >= 0) & (d3 <= 0), A_ + ab * sd(d1, d1 - d3)[..., None]),
                      ((d6 >= 0) & (d5 <= d6), np.broadcast_to(C, q.shape)), ((d3 >= 0) & (d4 <= d3), np.broadcast_to(Bt, q.shape)), ((d1 <= 0) & (d2 <= 0), np.broadcast_to(A_, q.shape))):
        q = np.where(mask[..., None], val, q)
    return np.linalg.norm(q - p, axis=2)
def unit_n(TR): n = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
REP["lodUV"] = {}
for name, o in OBJ.items():                                 # LOD1/2 UVs: each LOD triangle takes ONE LOD0 island (nearest same-facing surface to its centre)
    if name.endswith("LOD0"): continue                      # and maps its corners through that island's nearest triangle (affine, extrapolated);
    s = OBJ[name[:-1] + "0"]; TR0, LI0, _ = tri_data(s); uv0 = get_uv(s); isl = islands(s); n0 = unit_n(TR0)   # a corner more than 0.5 cm off the island
    TR, LI, _ = tri_data(o); nn = unit_n(TR); D = pt_tri_dist(TR.mean(1), TR0) + 10.0 * ((nn @ n0.T) < 0.5); pick = D.argmin(1)   # shrinks its triangle to 2 %
    out = np.zeros((len(o.data.loops), 2)); far, far_area = 0, 0.0                                                                   # around the centre UV
    for t in range(len(LI)):
        cand = np.where(isl == isl[pick[t]])[0]; Dc = pt_tri_dist(np.vstack([TR[t], TR[t].mean(0)[None]]), TR0[cand]); uvs = []
        for k in range(4):
            j = cand[Dc[k].argmin()]; a, b, c = TR0[j]; p = TR[t, k] if k < 3 else TR[t].mean(0); v0, v1, v2 = b - a, c - a, p - a
            d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01; w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den
            uvs.append((1 - w1 - w2) * uv0[LI0[j, 0]] + w1 * uv0[LI0[j, 1]] + w2 * uv0[LI0[j, 2]])
        if Dc[:3].min(1).max() > 0.5:
            far += 1; far_area += float(np.linalg.norm(np.cross(TR[t, 1] - TR[t, 0], TR[t, 2] - TR[t, 0])) / 2); uvs = [uvs[3] + 0.02 * (x - uvs[3]) for x in uvs[:3]]
        for k in range(3): out[LI[t, k]] = uvs[k]
    out[:, 0] = np.clip(out[:, 0], H0, H0 + 0.5); out[:, 1] = np.clip(out[:, 1], 0.0, 1.0)   # never sample the other batch's half
    o.data.uv_layers.new(name="UVMap").data.foreach_set("uv", out.ravel())
    REP["lodUV"][name] = {"triangles": len(LI), "shrunkFarTriangles": far, "shrunkAreaCm2": round(far_area, 2)}; print("LODUV", name, REP["lodUV"][name], flush=True)
for name, o in OBJ.items():                                 # SourceProjection layer by the convert_meshes.py rule (Unity axes), like the source parts
    sp = o.data.uv_layers.new(name="SourceProjection")
    for poly in o.data.polygons:
        n = poly.normal; a = (abs(n.y), abs(n.z), abs(n.x)); pair = (2, 1) if a[0] > a[1] and a[0] > a[2] else ((0, 1) if a[2] > a[1] else (0, 2))
        for li in poly.loop_indices:
            p = o.data.vertices[o.data.loops[li].vertex_index].co + o.location; uu = (-p.y, p.z, p.x); sp.data[li].uv = (uu[pair[0]], uu[pair[1]])
# ---------------------------------------------------------------- export (convert_meshes.py settings, smoothing EDGE, pivot = contract origin) and save
def export(o, path):
    loc = o.location.copy(); o.location = (0, 0, 0)
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='EDGE', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    o.location = loc
for name, o in OBJ.items(): export(o, os.path.join(OUT, "fbx", name + ".fbx"))
for c in ("%s_LOD1" % BATCH, "%s_LOD2" % BATCH): coll(c).hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "K01_CockpitEquipment_%s.blend" % BATCH), compress=True)
REP["totals"] = {"LOD%d" % l: sum(v["lods"]["LOD%d" % l]["triangles"] for v in REP["parts"].values() if "lods" in v) for l in range(3)}
json.dump(REP, open(os.path.join(OUT, "data", "build-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SHELL_BUILD_OK", BATCH, REP["totals"], flush=True)
