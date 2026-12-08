# ART-FUT-DETAIL-02 cockpit equipment v1, batch P1 (Claude): the centre display shell, 9 parts of the contract whitelist
# (Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json, group P1_centre_display_shell). The screen face n00088, the runtime text
# plane instrument0, ConsoleBridge r3 and everything else stay untouched; nothing is written into Unreal.
# Design (screen frame: a = right +Y, u = screen up, n = screen normal toward the pilot; text plane at n = 0, screen face at n = -0.30):
#   n00079 housing   rounded shell with a front chamfer, a larger back chamfer and a parting seam (front carrier / rear cover)
#   n00080 bezel     frame with an outer chamfer and a glass-retaining seam 0.25 cm outside the screen face; the area under the face is hidden
#   n00081/84 handles  rail mounted on the bezel side + two standoffs + a grip bar with a rubber sleeve (the old bar floated 1.7 cm
#                    off the housing; it only touches the bezel side, so the new handle is built as a bezel-mounted handle)
#   n00082/83/85/86  bezel retaining clips with one real-size button-head screw each (the old parts were 2 cm spheres)
#   n00087 hood      sheet visor: 0.4 cm top plate with a turned-down front lip and two end gussets, hollow below (was a 2.5 cm slab)
# Every part stays inside its own original box (checked by p1_check.py), keeps its own pivot: vertices are written relative to the
# contract origin exactly like batch_000.fbx (no translation in the FBX, no second transform). Three LODs per part, one material slot
# (MI_K01_EquipA) driven by the shared 2K atlas A (P1 in the left half, the right half kept for P2); per-face material zones
# (coat light / coat dark / bare metal / rubber) are stored as the face attribute "zone" for the texture bake (p1_bake.py).
# Usage: blender --background --factory-startup --python p1_build.py -- <Starship-Unreal-Lab dir> <fbx_raw dir> <out dir>
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, FBXRAW, OUT = argv[:3]
sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
for d in ("fbx", "blend", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-02-cockpit-equipment.json"), encoding="utf-8"))
REF = {p["id"]: p for p in CON["referenceParts"] + CON["protectedParts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
PARTS = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}
P1 = CON["groups"]["P1_centre_display_shell"]
T0 = CON["displayTextPlanes"][0]; S = np.array(T0["position"]); N = np.array(T0["normal"]); U = np.array(T0["up"]); A = np.array([0.0, 1.0, 0.0])
REP = {"batch": "P1", "parts": {}, "frame": {"origin": S.tolist(), "a": A.tolist(), "u": U.tolist(), "n": N.tolist()}}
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
    coll("SRC_P1_Original" if pid in P1 else "SRC_Context").objects.link(o)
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
def housing(lod):                                           # n00079: a +-71.5, u +-39, n -13.15 .. -3.65
    m = Mesh(); seg, fc, bc, sa, su = ((6, 0.6, 1.4, 12, 6), (3, 0.6, 1.4, 12, 6), (2, 0.6, 1.4, 4, 2))[lod]; r = 3.0; nf, nb = -3.65, -13.15
    L = [rr(0, 0, 67.6, 35.1, 1.35, seg, nf, sa, su)]       # front face under the bezel (hidden: the bezel is sunk 1 cm into the housing)
    L += [rr(0, 0, 71.5 - fc, 39 - fc, r - fc, seg, nf, sa, su), rr(0, 0, 71.5, 39, r, seg, nf - fc, sa, su)]   # the original's box corners are chamfered too:
    if lod == 0: L += [rr(0, 0, 71.5, 39, r, seg, -6.40, 12, 6), rr(0, 0, 71.3, 38.8, r - 0.2, seg, -6.40, 12, 6), rr(0, 0, 71.3, 38.8, r - 0.2, seg, -6.65, 12, 6), rr(0, 0, 71.5, 39, r, seg, -6.65, 12, 6)]
    else: L += [rr(0, 0, 71.5, 39, r, seg, -6.40, sa, su), rr(0, 0, 71.5, 39, r, seg, -6.65, sa, su)]   # flat seam band: LOD faces stay on one LOD0 UV island each
    L += [rr(0, 0, 71.5, 39, r, seg, nb + bc, sa, su), rr(0, 0, 71.5 - bc, 39 - bc, r - bc, seg, nb, sa, su)]   # a square corner would leave its world box
    loops_solid(m, L, ["coat_light!"] + ["coat_light"] * (len(L) - 1) + ["coat_light!"]); return m   # back face: toward the canopy, not seen from the cockpit
def bezel(lod):                                             # n00080: a +-67.75, u +-35.25, n -4.65 .. -1.15; screen face a +-65, u +-32.5 at n -0.30
    m = Mesh(); seg, sa, su = ((4, 12, 6), (2, 12, 6), (1, 4, 2))[lod]; nb, nf, c = -4.65, -1.15, 0.6   # 0.6 chamfers front and back (the original's are 0.56)
    L = [rr(0, 0, 67.75 - c, 35.25 - c, 1.5 - c, seg, nb, sa, su), rr(0, 0, 67.75, 35.25, 1.5, seg, nb + c, sa, su), rr(0, 0, 67.75, 35.25, 1.5, seg, nf - c, sa, su),
         rr(0, 0, 67.75 - c, 35.25 - c, 1.5 - c, seg, nf, sa, su)]
    if lod == 0: L += [rr(0, 0, 65.45, 32.95, 0.4, seg, nf, 12, 6), rr(0, 0, 65.45, 32.95, 0.4, seg, nf - 0.25, 12, 6), rr(0, 0, 65.25, 32.75, 0.3, seg, nf - 0.25, 12, 6),
                       rr(0, 0, 65.25, 32.75, 0.3, seg, nf, 12, 6)]
    elif lod == 1: L += [rr(0, 0, 65.45, 32.95, 0.4, seg, nf, sa, su), rr(0, 0, 65.25, 32.75, 0.3, seg, nf, sa, su)]   # flat seam footprint (UV islands, see housing)
    else: L += [rr(0, 0, 65.35, 32.85, 0.35, seg, nf, sa, su)]
    loops_solid(m, L, ["coat_dark!"] + ["coat_dark"] * (len(L) - 1) + ["coat_dark!"]); return m   # back face inside the housing, centre behind the screen face
def handle(lod, side):                                      # n00081 (side -1) / n00084 (+1): a 67.8 .. 70.6 outward, u +-17.88, n -1.95 .. 0.55
    m = Mesh(); s = side
    def A_(x0, x1): return (min(s * x0, s * x1), max(s * x0, s * x1))
    if lod < 2:
        seg, ch = ((4, 0.12), (2, 0.0))[lod]
        a0, a1 = A_(67.8, 68.6); box_rr(m, a0, a1, -17.4, 17.4, -1.95, -1.15, 0.35, seg, ch, "bare_metal")             # rail on the bezel side (the original's back corners are cut at u +-17.46)
        for uc in (-15.6, 15.6):
            a0, a1 = A_(68.5, 69.9); box_rr(m, a0, a1, uc - 1.6, uc + 1.6, -1.75, -0.05, 0.5, seg, ch, "bare_metal")    # standoffs
        bs = (16, 10)[lod]; tube_u(m, s * 69.8, -0.55, -15.0, 15.0, 0.62, bs, "bare_metal")                                 # grip bar Ø1.24
        tube_u(m, s * 69.8, -0.55, -11.5, 11.5, 0.78, bs, "rubber", nseg=4 if lod == 0 else 1)                              # rubber sleeve Ø1.56
    else:                                                   # plain boxes, one per LOD0 element, so each box face maps onto one LOD0 UV island
        box(m, *A_(67.8, 68.6), -17.4, 17.4, -1.95, -1.15, "bare_metal")
        for uc in (-15.6, 15.6): box(m, *A_(68.5, 69.9), uc - 1.6, uc + 1.6, -1.75, -0.05, "bare_metal")
        box(m, *A_(69.02, 70.58), -11.5, 11.5, -1.33, 0.23, "rubber")
        for u0, u1 in ((-15.0, -11.3), (11.3, 15.0)): box(m, *A_(69.18, 70.42), u0, u1, -1.17, 0.07, "bare_metal")   # ends inside the sleeve: no shared end face
    return m
def clip(lod, ca, cu):                                      # n00082/83/85/86: a 67.4 .. 69.6, u cu +-1.1, n -2.9 .. -1.7
    m = Mesh(); s = 1 if ca > 0 else -1; a0, a1 = min(s * 67.45, s * 69.5), max(s * 67.45, s * 69.5)
    seg, ch, hs = ((3, 0.12, 16), (2, 0.0, 8), (1, 0.0, 6))[lod]
    box_rr(m, a0, a1, cu - 1.0, cu + 1.0, -2.88, -2.02, 0.35, seg, ch, "coat_dark", 1, 1)
    if lod < 2: lathe_n(m, (s * 68.55, cu), [(0, -2.10), (0.45, -2.10), (0.45, -1.98), (0.40, -1.86), (0.24, -1.76), (0, -1.73)] if lod == 0 else [(0, -2.10), (0.45, -2.10), (0.45, -1.90), (0, -1.76)], hs, "bare_metal")
    return m
def hood(lod):                                              # n00087: a +-68.5, u 35.45 .. 37.95, n -6.4 .. 9.6; rear 2.75 cm inside the housing
    m = Mesh()                                              # the original's (u, n) box corners are cut by ~0.4, so every outer corner here is cut too
    if lod < 2:
        r, arc, ns = (1.2, 4, 8) if lod == 0 else (0.6, 2, 4)
        poly = [(-6.0, 37.95)] + [(9.6 - r + r * math.cos(math.radians(90 - 90 * j / arc)), 37.95 - r + r * math.sin(math.radians(90 - 90 * j / arc))) for j in range(arc + 1)]
        poly += [(9.6, 35.9), (9.4, 35.45), (9.2, 35.45), (9.2, 37.55), (-6.4, 37.55)]
        prism_nu(m, poly, -68.1, 68.1, "coat_light", ns)
    else:
        prism_nu(m, [(-6.0, 37.95), (8.4, 37.95), (9.6, 36.75), (9.6, 35.9), (9.4, 35.45), (9.2, 35.45), (9.2, 37.55), (-6.4, 37.55)], -68.1, 68.1, "coat_light", 2)   # LOD0 arc -> one facet
    for s in (-1, 1):                                        # end gussets on every LOD, a little inside the plate / lip faces so no face is shared
        g = [(-6.35, 35.95), (-5.9, 35.5), (9.1, 35.5), (9.55, 35.95), (9.55, 37.45), (9.1, 37.9), (-5.9, 37.9), (-6.35, 37.45)]
        prism_nu(m, g, min(s * 67.95, s * 68.5), max(s * 67.95, s * 68.5), "coat_light")
    return m
BUILD = {"part_00079": ("Housing", lambda l: housing(l)), "part_00080": ("Bezel", lambda l: bezel(l)),
         "part_00081": ("HandleL", lambda l: handle(l, -1)), "part_00084": ("HandleR", lambda l: handle(l, 1)),
         "part_00082": ("ClipLB", lambda l: clip(l, -68.5, -32.5)), "part_00083": ("ClipLT", lambda l: clip(l, -68.5, 32.5)),
         "part_00085": ("ClipRB", lambda l: clip(l, 68.5, -32.5)), "part_00086": ("ClipRT", lambda l: clip(l, 68.5, 32.5)), "part_00087": ("Hood", lambda l: hood(l))}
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
        Wv = np.array([W(*p) for p in m.V]); exc = max(float((np.array(ref["boundsMin"]) - Wv).max()), float((Wv - np.array(ref["boundsMax"])).max()))
        if exc > 0.001: raise RuntimeError("%s leaves its own original box by %.4f cm" % (name, exc))
        verts = [tuple(Bv(W(*p)) - Bv(O)) for p in m.V]          # relative to the part pivot, as in batch_000.fbx
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], m.F); me.update(); me.materials.append(MAT)
        zl = me.attributes.new("zone", 'INT', 'FACE'); zl.data.foreach_set("value", m.Z); me.attributes.new("unseen", 'INT', 'FACE').data.foreach_set("value", m.H)
        bm = bmesh.new(); bm.from_mesh(me); vol, flipped = orient_shells(bm)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.normal_update()
        if abs(bm.calc_volume(signed=True) - vol) > 1e-4 * vol: raise RuntimeError("%s: shells not consistently outward after the fix (%.6g vs %.6g)" % (name, bm.calc_volume(signed=True), vol))
        bad = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        for e in bm.edges: a = e.calc_face_angle(); e.smooth = a is not None and a < math.radians(SMOOTH[role])
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me); bm.free(); me.update()
        if bad: raise RuntimeError("%s: %d non-manifold edges" % (name, bad))
        o = bpy.data.objects.new(name, me); o.location = Bv(O); coll("P1_LOD%d" % lod).objects.link(o); OBJ[name] = o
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
for o in L0: set_uv(o, (get_uv(o) - lo) * s + 0.01)         # everything inside u 0 .. 0.5 first, then two specks pin the box corners
dm = bpy.data.meshes.new("UVBOX"); dm.from_pydata([(0, 0, 0), (0.001, 0, 0), (0, 0.001, 0), (1, 0, 0), (1.001, 0, 0), (1, 0.001, 0)], [], [(0, 1, 2), (3, 4, 5)])
dm.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 0.0004, 0, 0, 0.0004, 0.5, 1, 0.4996, 1, 0.5, 0.9996]); dummy = bpy.data.objects.new("UVBOX", dm); SC.collection.objects.link(dummy)
edit_uv(L0 + [dummy], lambda: bpy.ops.uv.pack_islands(udim_source='ORIGINAL_AABB', rotate=True, rotate_method='CARDINAL', scale=True, margin_method='FRACTION', margin=0.0025))   # 5 px at 2048
bpy.data.objects.remove(dummy, do_unlink=True); bpy.data.meshes.remove(dm)
allu = np.concatenate([get_uv(o) for o in L0]); REP["uvLayout"]["bounds"] = [np.round(allu.min(0), 5).tolist(), np.round(allu.max(0), 5).tolist()]
if allu[:, 0].max() > 0.5 or allu.min() < 0 or allu[:, 1].max() > 1: raise RuntimeError("P1 UVs leave u 0 .. 0.5: %s" % REP["uvLayout"]["bounds"])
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
    out[:, 0] = np.clip(out[:, 0], 0.0, 0.5); out[:, 1] = np.clip(out[:, 1], 0.0, 1.0)   # never sample the P2 half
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
for c in ("P1_LOD1", "P1_LOD2"): coll(c).hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "K01_CockpitEquipment_P1.blend"), compress=True)
REP["totals"] = {"LOD%d" % l: sum(v["lods"]["LOD%d" % l]["triangles"] for v in REP["parts"].values() if "lods" in v) for l in range(3)}
json.dump(REP, open(os.path.join(OUT, "data", "build-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("P1_BUILD_OK", REP["totals"], flush=True)
