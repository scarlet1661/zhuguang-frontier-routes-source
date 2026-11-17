# ART-K01-03 service tools candidate-p0 (Claude, MAIN595): the twelve parts of the four wall tools, three LODs each, in world axes, plus
# the preview scene. Derived from ART-K01-02 sp_build.py (same pivots: vertices relative to the contract origin in float64, one float32
# rounding; same triangulation, 35 degree smoothing rule, SourceProjection layer and FBX export settings).
# Kernel: a loft of rings. Every ring is drawn inside the SOURCE ring of the same station, in that ring's own frame:
#   shaft   20 source directions; round stations reuse the source vertices, bar stations use the outline of tk_config.BAR
#   head    the 20 source rings of the fork tube; a hexagon whose in-plane tips are the source vertices 5 and 15
#   ring    the 32 source segments of the torus; a hexagon whose radial tips are the source vertices
# so the tool outline, the jaw opening and the ring hole stay on source vertices and everything else is inside the source solid (asserted
# per ring with a point-in-polygon test). The build never clamps: a point outside its source section stops it.
# UV0 is analytic: one strip per part (along the path x around the section) and planar end caps; the four tools are translated copies and
# share the same islands (their AO is the tool's own, so it is the same for all four). LODs reuse the strip coordinates of LOD0.
# The FBX slot keeps the original slot name (mat_0026). Collections: SRC_Context (installed neighbours in their installed state),
# SRC_Labels, SRC_MAIN_Original, SRC_BACKUP_Original, MAIN_LOD0..2, BACKUP_LOD0 (the handwheel originals with the candidate material: preview only).
# Usage: run_bl.ps1 -Script tk_build.py -ScriptArgs "<game root>|<out dir>"
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; GAME, OUT = argv[:2]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
import tk_config as C
LAB = os.path.join(GAME, "Starship-Unreal-Lab"); GA = os.path.join(GAME, "Starship-Interior", "artifacts", "gameplay-art")
for d in ("fbx", "blend", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", C.CONTRACT), encoding="utf-8"))
REF = {p["id"]: p for p in CON["parts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
PARTS = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}
MAIN, BACK = CON["main"]["parts"], CON["backup"]["parts"]; IDS = MAIN + BACK; TAG = {i: C.TAGS[REF[i]["group"]] for i in IDS}; A = C.ATLAS
REP = {"contract": C.CONTRACT, "parts": {}, "zones": {k: {"id": v[0], "srgb": v[1], "roughness": v[2], "metallic": v[3]} for k, v in C.ZONES.items()}}
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for blk in (bpy.data.meshes, bpy.data.materials): [blk.remove(x) for x in list(blk)]
SC = bpy.context.scene
def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in SC.collection.children: SC.collection.children.link(c)
    return c
def Bv(w): return Vector((w[0] / 100.0, -w[1] / 100.0, w[2] / 100.0))
def srgb2lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
MC = {}
def plain(name, col, rough, metal):
    mat = bpy.data.materials.new(name); mat.use_nodes = True; bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = tuple(srgb2lin(x) for x in col) + (1,); bs.inputs["Metallic"].default_value = metal; bs.inputs["Roughness"].default_value = rough; return mat
def srcmat(mid):
    if mid not in MC: m = MATS[mid]; MC[mid] = plain("SRC_" + mid, [m["color"][k] for k in "rgb"], m["roughness"], m["metallic"])
    return MC[mid]
def world(pid): p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid); return np.array(m["vertices"], float) * [100, -100, 100] + p["origin"], m
for i in IDS:
    assert all(np.allclose(PARTS[i][k], REF[i][k], atol=1e-6) for k in ("origin", "boundsMin", "boundsMax")) and PARTS[i]["slots"] == REF[i]["slots"], i
lo_r = np.min([REF[p]["boundsMin"] for p in IDS], 0) - C.PAD[0]; hi_r = np.max([REF[p]["boundsMax"] for p in IDS], 0) + C.PAD[1]
ctx = [q for q, p in PARTS.items() if p.get("fbx") and (np.array(p["boundsMax"]) >= lo_r).all() and (np.array(p["boundsMin"]) <= hi_r).all()
       and not p["sourcePath"].startswith(("Kestrel/ExteriorP2", "Kestrel/HullArmor", "Kestrel/Canopy"))]
# installed neighbours (read only): their LOD0 FBX and their own atlas sampled at the polygon centres into two corner attributes
INST = {}
def pix(path): im = bpy.data.images.load(path); a = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4)[..., :3].copy(); bpy.data.images.remove(im); return a
for rel, repf, texf, (bcn, ormn), skip in C.INSTALLED:
    pk = os.path.join(GA, *rel.split("/")); rep = json.load(open(os.path.join(pk, *repf.split("/")), encoding="utf-8"))["parts"]; bc = pix(os.path.join(pk, *(texf % bcn).split("/"))); orm = pix(os.path.join(pk, *(texf % ormn).split("/")))
    bc = np.where(bc <= 0.04045, bc / 12.92, ((bc + 0.055) / 1.055) ** 2.4)
    for pid, v in rep.items():
        if pid not in skip and pid not in IDS: INST[pid] = (os.path.join(pk, "fbx", v["lods"]["LOD0"]["name"] + ".fbx"), v["lods"]["LOD0"]["name"], bc, orm, rel)
P1MAT = bpy.data.materials.new("INSTALLED_preview"); P1MAT.use_nodes = True; nt_ = P1MAT.node_tree; bs_ = nt_.nodes["Principled BSDF"]
a1 = nt_.nodes.new("ShaderNodeVertexColor"); a1.layer_name = "bc"; a2 = nt_.nodes.new("ShaderNodeVertexColor"); a2.layer_name = "rm"; sp_ = nt_.nodes.new("ShaderNodeSeparateColor")
nt_.links.new(a1.outputs["Color"], bs_.inputs["Base Color"]); nt_.links.new(a2.outputs["Color"], sp_.inputs["Color"]); nt_.links.new(sp_.outputs[0], bs_.inputs["Roughness"]); nt_.links.new(sp_.outputs[1], bs_.inputs["Metallic"])
NI = {}
for pid in sorted(ctx):
    p = PARTS[pid]; sub = pid in INST
    if sub: fp, nm, bcA, ormA, rel = INST[pid]; m = model_mesh(fp, nm); V = np.array(m["vertices"], float) * [100, -100, 100] + p["origin"]; NI[rel] = NI.get(rel, 0) + 1
    else: V, m = world(pid)
    me = bpy.data.meshes.new("%s_%s_%s" % ("INST" if sub else "SRC", pid, p["name"])); me.from_pydata([tuple(Bv(v)) for v in V], [], [tuple(t) for t in m["polygons"]]); me.update()
    if sub:
        uv = np.array(m["uvs"]["UVMap"], float); assert len(uv) == len(me.loops), pid; H_, W_ = bcA.shape[:2]; ls = np.zeros(len(me.polygons), int); lt = np.zeros(len(me.polygons), int)
        me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt); bc = np.ones((len(me.loops), 4), np.float32); rm = np.ones((len(me.loops), 4), np.float32)
        for s_, t_ in zip(ls, lt):
            c_ = uv[s_:s_ + t_].mean(0); x_ = min(W_ - 1, int(c_[0] * W_)); y_ = min(H_ - 1, int(c_[1] * H_)); bc[s_:s_ + t_, :3] = bcA[y_, x_]; rm[s_:s_ + t_, 0] = ormA[y_, x_, 1]; rm[s_:s_ + t_, 1] = ormA[y_, x_, 2]; rm[s_:s_ + t_, 2] = 0
        me.color_attributes.new("bc", 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", bc.ravel()); me.color_attributes.new("rm", 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", rm.ravel()); me.materials.append(P1MAT)
    elif p.get("slots") and p["slots"][0] in MATS: me.materials.append(srcmat(p["slots"][0]))
    nrm = next(iter(m["normals"].values()), None)
    if nrm and len(nrm) == len(me.loops): me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.normals_split_custom_set([tuple(x) for x in nrm])
    o = bpy.data.objects.new(me.name, me); coll("SRC_%s_Original" % TAG[pid] if pid in IDS else "SRC_Context").objects.link(o)
LABM = plain("SRC_Label", (0.92, 0.93, 0.93), 0.8, 0.0); LABS = []
for p in MAN.get("labels", []):
    if not ((np.array(p["boundsMax"]) >= lo_r).all() and (np.array(p["boundsMin"]) <= hi_r).all()): continue
    m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), p["id"]); V = np.array(m["vertices"], float) * [100, -100, 100] + p["origin"]
    me = bpy.data.meshes.new("LABEL_%s" % p["id"]); me.from_pydata([tuple(Bv(v)) for v in V], [], [tuple(t) for t in m["polygons"]]); me.update(); me.materials.append(LABM); coll("SRC_Labels").objects.link(bpy.data.objects.new(me.name, me)); LABS.append(p["id"])
REP["context"] = {"parts": len(ctx), "installedNeighbours": NI, "labels": len(LABS), "region": [lo_r.tolist(), hi_r.tolist()]}
# ---------------------------------------------------------------- source structure
def unique(pid): V, m = world(pid); _, first, inv = np.unique(np.round(V, 4), axis=0, return_index=True, return_inverse=True); return V[first], inv.reshape(-1)[np.array(m["polygons"], int)]   # welded table, unrounded source values
def inside2(q, poly, tol=1e-6):                              # q inside the convex polygon (rows in order), either orientation
    d = np.roll(poly, -1, 0) - poly; s = d[:, 0] * (q[1] - poly[:, 1]) - d[:, 1] * (q[0] - poly[:, 0]); return bool((s >= -tol).all() or (s <= tol).all())
def tube_rings(U, F):                                        # the rings of an open tube, end loop first, vertices matched ring to ring
    ec = {}; nb = {}
    for a, b, c in F:
        for x, y in ((a, b), (b, c), (c, a)): k = (min(x, y), max(x, y)); ec[k] = ec.get(k, 0) + 1; nb.setdefault(x, set()).add(y); nb.setdefault(y, set()).add(x)
    bn = {}
    for (a, b), n in ec.items():
        if n == 1: bn.setdefault(a, []).append(b); bn.setdefault(b, []).append(a)
    def walk(start):
        loop = [start]; prev, cur = None, start
        while True:
            nxt = [x for x in bn[cur] if x != prev][0]
            if nxt == start: return loop
            loop.append(nxt); prev, cur = cur, nxt
    la = walk(min(bn)); lb = walk(min(x for x in bn if x not in la)); loop = la if U[la][:, 1].mean() < U[lb][:, 1].mean() else lb   # start at the arm with the smaller y: the same for every tool
    i0 = int(np.argmin(U[loop][:, 0])); loop = loop[i0:] + loop[:i0]                      # index 0 = the vertex at the back (-x)
    if (U[loop[5]] - U[loop].mean(0))[1] > 0: loop = [loop[0]] + loop[:0:-1]                # index 5 = the outer side of that arm (-y)
    rings = [loop]; used = set(loop)
    while len(used) < len(U):
        new = [min((x for x in nb[v] if x not in used), key=lambda x: np.linalg.norm(U[x] - U[v])) for v in rings[-1]]; assert len(set(new)) == len(new); rings.append(new); used |= set(new)
    return rings
class Loft:                                                  # rings of (point, u); v per ring; faces carry zone, island and corner UVs (island space 0..1)
    def __init__(s): s.V, s.F, s.Z, s.I, s.UV = [], [], [], [], []
    def add(s, rings, vs, zones, closed=False, caps=None):
        base = len(s.V); S = len(rings); N = len(rings[0][0])
        for pts, _ in rings: s.V += [tuple(p) for p in pts]
        idx = lambda k, i: base + (k % S) * N + (i % N)
        for k in range(S if closed else S - 1):
            v0, v1 = vs[k], (vs[k + 1] if k + 1 < S else 1.0)
            for i in range(N):
                u0 = rings[k][1][i]; u1 = rings[k][1][i + 1] if i + 1 < N else 1.0
                s.F.append([idx(k, i), idx(k, i + 1), idx(k + 1, i + 1), idx(k + 1, i)]); s.Z.append(C.ZONES[zones(k, i)][0]); s.I.append(0); s.UV.append([(v0, u0), (v0, u1), (v1, u1), (v1, u0)])
        if caps:
            for which, zn in zip((0, S - 1), caps):
                P = np.array(rings[which][0]); c = P.mean(0); e = np.linalg.svd(P - c)[2]; q = (P - c) @ e[:2].T; q = (q - q.min(0)) / np.maximum(q.max(0) - q.min(0), 1e-9)
                f = [idx(which, i) for i in range(N)]; s.F.append(f[::-1] if which == 0 else f); s.Z.append(C.ZONES[zn][0]); s.I.append(1 if which == 0 else 2); s.UV.append([tuple(x) for x in (q[::-1] if which == 0 else q)])
def cum(P, closed=False):                                    # normalised cumulative length along points (0 .. <1 when closed, 0 .. 1 when open) and the total
    P = np.array(P, float); d = np.linalg.norm(np.diff(np.vstack([P, P[:1]]) if closed else P, axis=0), axis=1); t = d.sum(); return np.concatenate([[0], np.cumsum(d)])[:len(P)] / t, float(t)
# ---- designs
def shaft(pid, lod):
    U, F = unique(pid); z0, z1 = U[:, 2].min(), U[:, 2].max(); ring = U[np.abs(U[:, 2] - z0) < 1e-3]; c = ring[:, :2].mean(0); ang = np.round(np.degrees(np.arctan2(ring[:, 0] - c[0], ring[:, 1] - c[1])) % 360, 3)
    src = ring[np.argsort(ang)][:, :2]; assert len(src) == 20 and abs(z0 - 90.0) < 1e-3 and abs(z1 - 140.0) < 1e-3
    for y, x in C.BAR: assert inside2((c[0] + x, c[1] + y), src, 1e-4), (pid, y, x)   # the two tips coincide with source vertices (float32 noise of the batch file)
    bar = lambda k: (src[k][0], src[k][1]) if k in (0, 10) else (c[0] + C.BAR[k][1], c[1] + C.BAR[k][0])   # tips: the source vertices themselves
    order = [10 + j for j in range(10)] + list(range(10)); keep = [k for k in order if k in C.SHAFT_KEEP[lod]]   # seam on the -y tip (k = 10): both sides of it are the same zone
    ubar, per = cum([C.BAR[k] for k in order], closed=True); U0 = dict(zip(order, ubar)); stations = C.SHAFT_Z if lod < 2 else [(90.0, "bar"), (140.0, "bar")]; zz = lambda z: z0 if abs(z - 90.0) < 1e-3 else (z1 if abs(z - 140.0) < 1e-3 else z)   # the two ends take the source values
    vs, length = cum([(0, 0, z) for z, _ in C.SHAFT_Z]); VZ = dict(zip([z for z, _ in C.SHAFT_Z], vs))
    rings = [([(src[k][0], src[k][1], zz(z)) if kind == "round" else bar(k) + (zz(z),) for k in keep], [U0[k] for k in keep]) for z, kind in stations]
    def zone(kb, i):
        if stations[kb][1] != "bar" or stations[kb + 1][1] != "bar": return "tool_satin"
        return C.BAR_ZONE[keep[i] % 10]                      # column k -> next kept direction; BAR_ZONE is symmetric, so the back half reads the same table (the texture is rasterised from LOD0 only)
    L = Loft(); L.add(rings, [VZ[z] for z, _ in stations], zone, caps=("tool_satin", "tool_satin")); return L, {"strip": (length, per), "caps": [(3.6, 3.6, True), (3.6, 3.6, True)]}
HEADR = {}
def head(pid, lod):
    U, F = unique(pid); R = tube_rings(U, F); assert len(R) == 20 and len(R[0]) == 20; outline = C.HEAD_HEX if lod < 2 else C.HEAD_DIAMOND; uh, per = cum(C.HEAD_HEX, closed=True); uu = list(uh) if lod < 2 else [uh[0], (uh[1] + uh[2]) / 2, uh[3], (uh[4] + uh[5]) / 2]
    cen = np.array([U[r].mean(0) for r in R]); vs, length = cum(cen); rings = []
    for r in R:
        P = U[r]; c = P.mean(0); eb = (P[5] - c) / np.linalg.norm(P[5] - c); ex = (P[10] - c) / np.linalg.norm(P[10] - c); assert ex[0] > 0.99, ex; poly = np.stack([(P - c) @ eb, (P - c) @ ex], 1)
        for b, x in outline: assert inside2((b, x), poly, 2e-4), (pid, b, x)   # 2e-4: the unique-vertex table is rounded to 1e-4 cm
        rings.append(([tuple(P[5] if (x == 0 and b > 0) else (P[15] if x == 0 else c + b * eb + x * ex)) for b, x in outline], uu))   # in-plane tips: the source vertices themselves
    zn = (lambda k, i: C.HEAD_HEX_ZONE[i]) if lod < 2 else (lambda k, i: "tool_polished" if i in (0, 1) else "tool_polished")
    L = Loft(); L.add(rings, list(vs), zn, caps=("tool_polished", "tool_polished")); return L, {"strip": (length, per), "caps": [(2.8, 1.7, False), (2.8, 1.7, False)]}
def ring(pid, lod):
    U, F = unique(pid); c = (U.max(0) + U.min(0)) / 2; rad = np.hypot(U[:, 1] - c[1], U[:, 2] - c[2]); Rm = (rad.max() + rad.min()) / 2; n0 = C.RING_SEG[0]; nseg = C.RING_SEG[lod]; outline = C.RING_HEX if lod == 0 else C.RING_DIAMOND
    sec = U[np.abs(np.arctan2(U[:, 2] - c[2], U[:, 1] - c[1])) < 1e-4]; poly = np.stack([sec[:, 1] - c[1] - Rm, sec[:, 0] - c[0]], 1); poly = poly[np.argsort(np.arctan2(poly[:, 1], poly[:, 0]))]; assert len(poly) == 10 and abs(Rm - 3.05) < 1e-3
    for rho, x in outline: assert inside2((rho, x), poly, 2e-4), (pid, rho, x)
    uh, per = cum(C.RING_HEX, closed=True); uu = list(uh) if lod == 0 else [uh[0], (uh[1] + uh[2]) / 2, uh[3], (uh[4] + uh[5]) / 2]; rin = (rad.min() / math.cos(math.pi / nseg)) if nseg != n0 else rad.min(); rings = []
    for j in range(nseg):
        th = 2 * math.pi * j / nseg; er = np.array([0.0, math.cos(th), math.sin(th)]); pts = []
        for rho, x in outline: rr = Rm + rho if rho > -0.6 else rin; pts.append(tuple(c + rr * er + np.array([x, 0, 0])))
        rings.append((pts, uu))
    if lod == 0: assert max(np.linalg.norm(U - np.array(r_[0][0]), axis=1).min() for r_ in rings) < 1e-3   # outer tips on source vertices
    zn = (lambda k, i: C.RING_HEX_ZONE[i]) if lod == 0 else (lambda k, i: "tool_polished")
    L = Loft(); L.add(rings, [j / nseg for j in range(nseg)], zn, closed=True); return L, {"strip": (2 * math.pi * Rm, per), "caps": []}
DESIGN = {"ToolShaft": shaft, "ToolHead": head, "ToolRing": ring}
SMOOTH = 35
MAT = bpy.data.materials.new(REF[MAIN[0]]["slots"][0]); MAT.use_nodes = True; MAT.use_fake_user = True; MAT.use_backface_culling = True   # the slot keeps its original name
REP["material"] = {"slot": MAT.name, "privateInstance": C.MI["main"], "twoSided": False, "blendMode": "opaque", "note": "FBX slot name = original slot name; the private instance is bound by engineering"}
def orient_shells(bm):
    bm.faces.ensure_lookup_table(); seen, flipped = set(), 0
    for f0 in bm.faces:
        if f0.index in seen: continue
        comp, stack = [], [f0]; seen.add(f0.index)
        while stack:
            f = stack.pop(); comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); stack.append(g)
        cen = sum((v.co for f in comp for v in f.verts), Vector()) / sum(len(f.verts) for f in comp)
        if sum((f.verts[0].co - cen).dot((f.verts[i].co - cen).cross(f.verts[i + 1].co - cen)) for f in comp for i in range(1, len(f.verts) - 1)) < 0:
            for f in comp: f.normal_flip()
            flipped += 1
    return flipped
OBJ, ISL = {}, {}
for pid in MAIN:
    ref = REF[pid]; role = C.ROLE[pid]; O = np.array(ref["origin"]); P = REP["parts"].setdefault(pid, {"role": role, "group": "main", "sourceId": ref["sourceId"], "originalTriangles": ref["triangles"], "originUeCm": ref["origin"]})
    for lod in range(3):
        L, isl = DESIGN[role](pid, lod); name = "%s_%s_%s_LOD%d" % (C.PREFIX, ref["name"], role, lod); ISL.setdefault(role, isl)
        Wv = np.array(L.V, float); lo_b, hi_b = np.array(ref["boundsMin"]), np.array(ref["boundsMax"]); out = float(max((lo_b - Wv.min(0)).max(), (Wv.max(0) - hi_b).max(), 0.0))
        if out > 1e-4: raise RuntimeError("%s leaves its own box by %.6f cm: fix the design" % (name, out))
        me = bpy.data.meshes.new(name); me.from_pydata([((w[0] - O[0]) / 100.0, -(w[1] - O[1]) / 100.0, (w[2] - O[2]) / 100.0) for w in Wv], [], L.F); me.update(); me.materials.append(MAT)
        for an, vals in (("zone", L.Z), ("island", L.I)): me.attributes.new(an, 'INT', 'FACE').data.foreach_set("value", vals)
        uvl = me.uv_layers.new(name="UVMap"); flat = [c for f in L.UV for uvp in f for c in uvp]; uvl.data.foreach_set("uv", flat)
        bm = bmesh.new(); bm.from_mesh(me); orient_shells(bm); bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.normal_update()
        if orient_shells(bm): raise RuntimeError("%s: shells inward after triangulation" % name)
        bad = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        sm = math.radians(20 if role == "ToolShaft" else SMOOTH)   # shaft: 20 degrees keeps the 18 degree facets of the round bosses smooth and the twisted transition quads hard (35 left 16 corner normals more than 35 degrees off their face)
        for e in bm.edges: a = e.calc_face_angle(); e.smooth = a is not None and a < sm
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me); bm.free(); me.update()
        if bad: raise RuntimeError("%s: %d non-manifold edges" % (name, bad))
        o = bpy.data.objects.new(name, me); o.location = Bv(O); coll("MAIN_LOD%d" % lod).objects.link(o); OBJ[name] = (o, pid, role, lod)
        P.setdefault("lods", {})["LOD%d" % lod] = {"name": name, "triangles": len(me.polygons), "outsideOwnBoxCm": round(out, 7)}; print("BUILT", name, len(me.polygons), flush=True)
# ---------------------------------------------------------------- UV0 layout: shared islands per role, shelf-packed, strips lie along the path
ITEMS = []
for role, isl in ISL.items():
    ITEMS.append(((role, 0), isl["strip"][0], isl["strip"][1]))
    for n, (w, h, unseen) in enumerate(isl["caps"]): f = 0.25 if unseen else 1.0; ITEMS.append(((role, n + 1), w * f, h * f))
def pack(d, border=4):
    rects = sorted(((k, int(math.ceil(w * d)), int(math.ceil(h * d))) for k, w, h in ITEMS), key=lambda t: (-t[2], -t[1], t[0])); x = y = border; sh = 0; out = {}
    for k, w, h in rects:
        if w > A - 2 * border: return None
        if x + w > A - border: x = border; y += sh + C.GAP; sh = 0
        if y + h > A - border: return None
        out[k] = (x, y, w, h); x += w + C.GAP; sh = max(sh, h)
    return out
lo_d, hi_d = 0.5, 64.0
for _ in range(40):
    mid = (lo_d + hi_d) / 2
    if pack(mid): lo_d = mid
    else: hi_d = mid
D = math.floor(lo_d * 100) / 100.0; RECT = pack(D); assert RECT
REP["uvLayout"] = {"atlas": A, "densityPxPerCm": D, "gapPx": C.GAP, "sharedByTheFourTools": True, "islands": {"%s %s" % (k[0], ("strip", "cap0", "cap1")[k[1]]): list(v) for k, v in RECT.items()},
                   "coveredFraction": round(sum(v[2] * v[3] for v in RECT.values()) / float(A * A), 4), "stripSizesCm": {r: [round(x, 3) for x in i["strip"]] for r, i in ISL.items()}}
for name, (o, pid, role, lod) in OBJ.items():
    me = o.data; isl = np.zeros(len(me.polygons), int); me.attributes["island"].data.foreach_get("value", isl); uvl = me.uv_layers["UVMap"]
    for key in sorted(set(isl.tolist())):
        polys = [p for p in me.polygons if isl[p.index] == key]; q = [[uvl.data[p.loop_start + i].uv.copy() for i in range(3)] for p in polys]
        mirror = sum((b_[0] - a_[0]) * (c_[1] - a_[1]) - (b_[1] - a_[1]) * (c_[0] - a_[0]) for a_, b_, c_ in q) < 0; x0, y0, w, h = RECT[(role, key)]
        for p in polys:
            for li in p.loop_indices: s_, t_ = uvl.data[li].uv; uvl.data[li].uv = ((x0 + s_ * w) / A, (y0 + ((1 - t_) if mirror else t_) * h) / A)
for name, (o, pid, role, lod) in OBJ.items():                # SourceProjection layer by the convert_meshes.py rule (Unity axes), like the source parts
    spl = o.data.uv_layers.new(name="SourceProjection")
    for poly in o.data.polygons:
        n = poly.normal; a = (abs(n.y), abs(n.z), abs(n.x)); pair = (2, 1) if a[0] > a[1] and a[0] > a[2] else ((0, 1) if a[2] > a[1] else (0, 2))
        for li in poly.loop_indices:
            p = o.data.vertices[o.data.loops[li].vertex_index].co + o.location; uu = (-p.y, p.z, p.x); spl.data[li].uv = (uu[pair[0]], uu[pair[1]])
    o.data.uv_layers["UVMap"].active = True; o.data.uv_layers["UVMap"].active_render = True
def export(o, path):                                        # identical settings to the DETAIL-03 / pump builds
    loc = o.location.copy(); o.location = (0, 0, 0)
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='EDGE', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    o.location = loc
for name, (o, pid, role, lod) in OBJ.items(): export(o, os.path.join(OUT, "fbx", name + ".fbx"))
# ---------------------------------------------------------------- backup preview: the handwheel originals with the candidate zone values (no geometry or UV change here)
WM = {"WheelRim": plain("PREVIEW_wheel_coat", *C.ZONES["wheel_coat"][1:]), "WheelSpoke": plain("PREVIEW_wheel_metal", *C.ZONES["wheel_metal"][1:])}
for pid in BACK:
    src = next(o for o in bpy.data.collections["SRC_BACKUP_Original"].objects if ("_%s_" % pid) in o.name); o = src.copy(); o.data = src.data.copy(); o.name = "BACKUP_PREVIEW_%s" % pid; o.data.materials.clear(); o.data.materials.append(WM[C.ROLE[pid]])
    coll("BACKUP_LOD0").objects.link(o); REP["parts"][pid] = {"role": C.ROLE[pid], "group": "backup", "sourceId": REF[pid]["sourceId"], "originalTriangles": REF[pid]["triangles"], "preview": "original mesh with the candidate zone values; no FBX is built by this script"}
for l in (1, 2): coll("MAIN_LOD%d" % l).hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "K0103_ServiceTools.blend"), compress=True)
REP["totals"] = {"main": [sum(REP["parts"][p]["lods"]["LOD%d" % l]["triangles"] for p in MAIN) for l in range(3)]}; REP["budget"] = {"main": CON["main"]["lodTriangleCaps"]}; REP["original"] = {"main": sum(REF[p]["triangles"] for p in MAIN)}
if any(a_ > b_ for a_, b_ in zip(REP["totals"]["main"], REP["budget"]["main"])): raise RuntimeError("main over the triangle budget: %s" % REP["totals"])
json.dump(REP, open(os.path.join(OUT, "data", "build-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TK_BUILD_OK", REP["totals"], "density", D, "covered", REP["uvLayout"]["coveredFraction"], REP["context"]["installedNeighbours"], flush=True)
