# ART-K01-02 service pump candidate-p0 (Claude, MAIN590): the twelve static pump parts of the contract, three LODs each, one shared 1024
# atlas, in world axes. Derived from ART-FUT-DETAIL-03 d03_build.py: pivots (vertices relative to the contract origin in float64, one
# float32 rounding, like the batch FBX), build guard (a vertex outside the part's own box stops the build), triangulation, the 35 degree
# smoothing rule, the SourceProjection layer and the export settings are unchanged.
# Different here:
#   kernel   every part is a solid of revolution. Its loops use the directions of the SOURCE rim vertices (32 segments, same phase;
#            LODs with 16 segments take every other one), so the outer loop lies on the source vertices and every other vertex is
#            inside the source solid: details only remove material (tapered fins, chamfers, recessed skirt / neck, grooves).
#   UV0      analytic, no projection: one rectangular strip per part (u = angle with the seam on the cabinet side, v = length along
#            the profile; faces that are never seen and narrow groove walls / steps at a quarter) and one planar disc per end face. LOD1 / LOD2 use the same strip:
#            each profile point takes the v of the nearest point of the LOD0 profile. Islands are shelf-packed at the largest density
#            that fits (8 px apart).
# Profiles, zones and segment counts: sp_config.py. Collections: SRC_Context (originals; the installed DETAIL-03 P1 parts when their
# package is given), SRC_Labels, SRC_<GROUP>_Original, <GROUP>_LOD0..2.
# Usage: run_bl.ps1 -Script sp_build.py -ScriptArgs "<Starship-Unreal-Lab dir>|<out dir>[|<DETAIL-03 staging-p1 dir>]"
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, OUT = argv[:2]; P1DIR = argv[2] if len(argv) > 2 else ""
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
import sp_config as C
for d in ("fbx", "blend", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", C.CONTRACT), encoding="utf-8"))
REF = {p["id"]: p for p in CON["parts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
PARTS = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}
IDS = CON["main"]["ids"] + CON["backup"]["ids"]; TAG = {i: C.TAGS[REF[i]["group"]] for i in IDS}; A = C.ATLAS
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
def srcmat(mid):
    if mid in MC: return MC[mid]
    m = MATS[mid]; mat = bpy.data.materials.new("SRC_" + mid); mat.use_nodes = True; bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = tuple(srgb2lin(m["color"][k]) for k in "rgb") + (1,); bs.inputs["Metallic"].default_value = m["metallic"]; bs.inputs["Roughness"].default_value = m["roughness"]
    MC[mid] = mat; return mat
def world(pid): p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid); return np.array(m["vertices"], float) * [100, -100, 100] + p["origin"], m
lo_r = np.min([REF[p]["boundsMin"] for p in IDS], 0) - C.PAD[0]; hi_r = np.max([REF[p]["boundsMax"] for p in IDS], 0) + C.PAD[1]   # context region
ctx = [q for q, p in PARTS.items() if p.get("kind") != "label" and p.get("fbx") and (np.array(p["boundsMax"]) >= lo_r).all() and (np.array(p["boundsMin"]) <= hi_r).all()
       and not p["sourcePath"].startswith(("Kestrel/ExteriorP2", "Kestrel/HullArmor", "Kestrel/Canopy"))]
# Installed neighbours: the 21 DETAIL-03 P1 parts (desktop MAIN589) replace their originals in the context. Their LOD0 FBX are read raw; the
# look comes from their own atlas sampled at the corner UVs into two corner attributes (base colour; roughness / metallic), so the .blend
# does not reference or embed the DETAIL-03 textures (their UV islands are flat zones; the baked bevel normal map is not shown).
P1 = {}; P1MAT = None
if P1DIR:
    P1 = {k: v["lods"]["LOD0"]["name"] for k, v in json.load(open(os.path.join(P1DIR, "data", "build-report.json"), encoding="utf-8"))["parts"].items() if k not in IDS}
    def pix(n): im = bpy.data.images.load(os.path.join(P1DIR, "textures", n)); a = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4)[..., :3].copy(); bpy.data.images.remove(im); return a
    P1BC, P1ORM = pix("T_D03_WorkbayA_BaseColor.png"), pix("T_D03_WorkbayA_ORM.png"); P1BC = np.where(P1BC <= 0.04045, P1BC / 12.92, ((P1BC + 0.055) / 1.055) ** 2.4)
    P1MAT = bpy.data.materials.new("P1_MI_D03_WorkbayA_preview"); P1MAT.use_nodes = True; nt_ = P1MAT.node_tree; bs_ = nt_.nodes["Principled BSDF"]
    a1 = nt_.nodes.new("ShaderNodeVertexColor"); a1.layer_name = "bc"; a2 = nt_.nodes.new("ShaderNodeVertexColor"); a2.layer_name = "rm"; sp_ = nt_.nodes.new("ShaderNodeSeparateColor")
    nt_.links.new(a1.outputs["Color"], bs_.inputs["Base Color"]); nt_.links.new(a2.outputs["Color"], sp_.inputs["Color"]); nt_.links.new(sp_.outputs[0], bs_.inputs["Roughness"]); nt_.links.new(sp_.outputs[1], bs_.inputs["Metallic"])
NSRC = 0; NP1 = 0
for pid in sorted(ctx):
    p = PARTS[pid]; sub = pid in P1
    if sub: m = model_mesh(os.path.join(P1DIR, "fbx", P1[pid] + ".fbx"), P1[pid]); V = np.array(m["vertices"], float) * [100, -100, 100] + p["origin"]; NP1 += 1
    else: V, m = world(pid)
    me = bpy.data.meshes.new("%s_%s_%s" % ("P1" if sub else "SRC", pid, p["name"])); me.from_pydata([tuple(Bv(v)) for v in V], [], [tuple(t) for t in m["polygons"]]); me.update()
    if sub:
        uv = np.array(m["uvs"]["UVMap"], float); assert len(uv) == len(me.loops), (pid, len(uv), len(me.loops)); H_, W_ = P1BC.shape[:2]
        ls = np.zeros(len(me.polygons), int); lt = np.zeros(len(me.polygons), int); me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt)
        bc = np.ones((len(me.loops), 4), np.float32); rm = np.ones((len(me.loops), 4), np.float32)
        # one sample at the polygon centre (corners sit on island borders)
        for s_, t_ in zip(ls, lt): c_ = uv[s_:s_ + t_].mean(0); x_ = min(W_ - 1, int(c_[0] * W_)); y_ = min(H_ - 1, int(c_[1] * H_)); bc[s_:s_ + t_, :3] = P1BC[y_, x_]; rm[s_:s_ + t_, 0] = P1ORM[y_, x_, 1]; rm[s_:s_ + t_, 1] = P1ORM[y_, x_, 2]; rm[s_:s_ + t_, 2] = 0
        me.color_attributes.new("bc", 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", bc.ravel()); me.color_attributes.new("rm", 'FLOAT_COLOR', 'CORNER').data.foreach_set("color", rm.ravel()); me.materials.append(P1MAT)
    elif p.get("slots") and p["slots"][0] in MATS: me.materials.append(srcmat(p["slots"][0]))
    nrm = next(iter(m["normals"].values()), None)            # the file corner normals (file axes = Blender axes): the parts are shown as shaded in the game, not faceted
    if nrm and len(nrm) == len(me.loops): me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.normals_split_custom_set([tuple(x) for x in nrm]); NSRC += 1
    o = bpy.data.objects.new(me.name, me); coll("SRC_%s_Original" % TAG[pid] if pid in IDS else "SRC_Context").objects.link(o)
LABM = bpy.data.materials.new("SRC_Label"); LABM.use_nodes = True; LABM.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.82, 0.84, 0.84, 1); LABELS = []
for p in MAN.get("labels", []):                             # source label meshes inside the region (the client may show other wording on them; they are only context here)
    if not ((np.array(p["boundsMax"]) >= lo_r).all() and (np.array(p["boundsMin"]) <= hi_r).all()): continue
    m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), p["id"]); V = np.array(m["vertices"], float) * [100, -100, 100] + p["origin"]
    me = bpy.data.meshes.new("LABEL_%s" % p["id"]); me.from_pydata([tuple(Bv(v)) for v in V], [], [tuple(t) for t in m["polygons"]]); me.update(); me.materials.append(LABM)
    coll("SRC_Labels").objects.link(bpy.data.objects.new(me.name, me)); LABELS.append(p["id"])
REP["context"] = {"parts": len(ctx), "partsWithFileNormals": NSRC, "installedDetail03P1Parts": NP1, "labels": LABELS, "region": [lo_r.tolist(), hi_r.tolist()]}
# ---------------------------------------------------------------- source template: axis, centre, rim directions (seam first)
def template(pid):
    ref = REF[pid]; ax = C.AXIS[ref["group"]]; o1, o2 = [i for i in range(3) if i != ax]; V, _ = world(pid)
    c = (np.array(ref["boundsMin"]) + np.array(ref["boundsMax"])) / 2; d1, d2 = V[:, o1] - c[o1], V[:, o2] - c[o2]; r = np.hypot(d1, d2); w = V[:, ax]
    rim = np.where((np.abs(w - w.min()) < 1e-4) & (r > 0.9 * r.max()))[0]; ang = np.arctan2(d2[rim], d1[rim]) % (2 * math.pi); order = np.argsort(ang); keep = []
    for i in order:                                         # the batch mesh repeats the seam vertex: one direction per angle
        if not keep or (ang[i] - ang[keep[-1]] > 1e-6 and 2 * math.pi - ang[i] + ang[keep[0]] > 1e-6): keep.append(i)
    dirs = [(float(d1[rim[i]] / r[rim[i]]), float(d2[rim[i]] / r[rim[i]])) for i in keep]
    ycomp = [(cs if o1 == 1 else (sn if o2 == 1 else 0.0)) for cs, sn in dirs]; j0 = int(np.argmin(ycomp)); dirs = dirs[j0:] + dirs[:j0]   # seam: the direction closest to -y (cabinet side)
    return {"ax": ax, "o1": o1, "o2": o2, "c": c, "R": float(r[rim].min()), "w0": float(w.min()), "w1": float(w.max()), "dirs": dirs, "n": len(dirs),
            "rimRadiusSpreadCm": float(r[rim].max() - r[rim].min()), "srcRim": np.stack([V[rim[i]] for i in keep[j0:] + keep[:j0]])}
class Mesh:
    def __init__(s): s.V, s.F, s.Z, s.H, s.B = [], [], [], [], []
    def v(s, p): s.V.append(p); return len(s.V) - 1
    def f(s, idx, zone, band): s.F.append(list(idx)); s.Z.append(C.ZONES[zone.rstrip("!~")][0]); s.H.append(int(zone.endswith("!"))); s.B.append(band)
def solid(T, pts, zones, nseg):                             # loops from the first end to the last; n-gon caps; band k joins loop k and k + 1
    if len(zones) != len(pts) + 1: raise RuntimeError("zones %d for %d profile points" % (len(zones), len(pts)))
    if T["n"] % nseg: raise RuntimeError("%d segments are not a subset of the %d source directions" % (nseg, T["n"]))
    dirs = T["dirs"][::T["n"] // nseg]; m = Mesh(); I = []
    for w, r in pts:
        lp = []
        for cs, sn in dirs: p = [0.0, 0.0, 0.0]; p[T["ax"]] = w; p[T["o1"]] = T["c"][T["o1"]] + r * cs; p[T["o2"]] = T["c"][T["o2"]] + r * sn; lp.append(m.v(tuple(p)))
        I.append(lp)
    m.f(I[0][::-1], zones[0], -1)
    for k, (a_, b_) in enumerate(zip(I, I[1:])):
        for i in range(nseg): m.f((a_[i], a_[(i + 1) % nseg], b_[(i + 1) % nseg], b_[i]), zones[k + 1], k)
    m.f(I[-1], zones[-1], -2); return m, dirs
SMOOTH = 35
MAT = bpy.data.materials.new(C.MATNAME); MAT.use_nodes = True; MAT.use_fake_user = True; MAT.use_backface_culling = True   # opaque, one-sided
REP["material"] = {"name": C.MATNAME, "twoSided": False, "blendMode": "opaque", "backfaceCulling": True, "note": "new private candidate material; original shared materials untouched"}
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
OBJ, INFO, TPL = {}, {}, {}
for pid in IDS:
    ref = REF[pid]; role = C.ROLE[pid]; O = np.array(ref["origin"]); T = TPL[pid] = template(pid); P = REP["parts"].setdefault(pid, {"role": role, "group": ref["group"], "sourceId": ref["sourceId"]})
    if T["n"] != 32: raise RuntimeError("%s: %d source rim directions" % (pid, T["n"]))
    P["template"] = {"axis": "xyz"[T["ax"]], "segments": T["n"], "rimRadiusCm": round(T["R"], 6), "rimRadiusSpreadCm": round(T["rimRadiusSpreadCm"], 7), "extentCm": [round(T["w0"], 5), round(T["w1"], 5)],
                     "seamDirection": [round(x, 6) for x in T["dirs"][0]]}
    for lod in range(3):
        pts, zones = C.profile(role, lod, T["w0"], T["w1"], T["R"], C.FAR.get(pid, "last")); nseg = C.SEGMENTS[role][lod]; m, dirs = solid(T, pts, zones, nseg); name = "%s_%s_%s_LOD%d" % (C.PREFIX, ref["name"], role, lod)
        Wv = np.array(m.V, float); lo_b, hi_b = np.array(ref["boundsMin"]), np.array(ref["boundsMax"]); out = float(max((lo_b - Wv.min(0)).max(), (Wv.max(0) - hi_b).max(), 0.0))
        if out > 1e-5: raise RuntimeError("%s leaves its own box by %.6f cm: fix the design" % (name, out))   # no clamping: the design has to fit
        if lod == 0:
            k_out = int(np.argmax([r for _, r in pts])); ring = Wv[k_out * nseg:(k_out + 1) * nseg]; ring = ring.copy(); ring[:, T["ax"]] = T["srcRim"][:, T["ax"]]
            P["outerLoopToSourceRimMaxCm"] = round(float(np.abs(ring - T["srcRim"]).max()), 7)
        P.setdefault("outsideOwnBoxCm", {})["LOD%d" % lod] = round(out, 7)
        me = bpy.data.meshes.new(name); me.from_pydata([((w[0] - O[0]) / 100.0, -(w[1] - O[1]) / 100.0, (w[2] - O[2]) / 100.0) for w in Wv], [], m.F); me.update(); me.materials.append(MAT)   # relative in float64, one float32 rounding
        for an, vals in (("zone", m.Z), ("unseen", m.H), ("band", m.B)): me.attributes.new(an, 'INT', 'FACE').data.foreach_set("value", vals)
        bm = bmesh.new(); bm.from_mesh(me); orient_shells(bm); bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.normal_update()
        if orient_shells(bm): raise RuntimeError("%s: shells inward after triangulation" % name)
        bad = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        for e in bm.edges: a = e.calc_face_angle(); e.smooth = a is not None and a < math.radians(SMOOTH)
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me); bm.free(); me.update()
        if bad: raise RuntimeError("%s: %d non-manifold edges" % (name, bad))
        o = bpy.data.objects.new(name, me); o.location = Bv(O); coll("%s_LOD%d" % (TAG[pid], lod)).objects.link(o); OBJ[name] = o; INFO[name] = (pid, lod, pts, zones, nseg, dirs)
        P.setdefault("lods", {})["LOD%d" % lod] = {"name": name, "triangles": len(me.polygons), "segments": nseg, "profile": [[round(w, 4), round(r, 4)] for w, r in pts], "zones": zones}
        P["originalTriangles"] = ref["triangles"]; print("BUILT", name, len(me.polygons), flush=True)
# ---------------------------------------------------------------- UV0: strips and discs, shelf-packed
def strip_s(pts, zones):
    S = [0.0]
    for k in range(len(pts) - 1): S.append(S[-1] + math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]) * (C.UNSEEN if zones[k + 1].endswith(("!", "~")) else 1.0))
    return S
L0 = {pid: INFO[REP["parts"][pid]["lods"]["LOD0"]["name"]] for pid in IDS}; ITEMS = []; S0 = {}
for pid in IDS:
    _, _, pts, zones, _, _ = L0[pid]; S0[pid] = strip_s(pts, zones); f0 = C.UNSEEN if zones[0].endswith("!") else 1.0; f1 = C.UNSEEN if zones[-1].endswith("!") else 1.0
    ITEMS += [((pid, "strip"), 2 * math.pi * max(r for _, r in pts) * C.U_SCALE, S0[pid][-1]), ((pid, "disc0"), 2 * pts[0][1] * f0, 2 * pts[0][1] * f0), ((pid, "disc1"), 2 * pts[-1][1] * f1, 2 * pts[-1][1] * f1)]
def pack(d, border=4):
    rects = sorted(((k, int(math.ceil(w * d)), int(math.ceil(h * d))) for k, w, h in ITEMS), key=lambda t: (-t[2], -t[1], t[0])); x = y = border; sh = 0; out = {}
    for k, w, h in rects:
        if w > A - 2 * border: return None
        if x + w > A - border: x = border; y += sh + C.GAP; sh = 0
        if y + h > A - border: return None
        out[k] = (x, y, w, h); x += w + C.GAP; sh = max(sh, h)
    return out
lo_d, hi_d = 0.5, 32.0
for _ in range(40):
    mid = (lo_d + hi_d) / 2
    if pack(mid): lo_d = mid
    else: hi_d = mid
D = math.floor(lo_d * 100) / 100.0; RECT = pack(D)
if not RECT: raise RuntimeError("atlas packing failed")
REP["uvLayout"] = {"atlas": A, "densityAlongProfilePxPerCm": D, "densityAroundRimFactor": C.U_SCALE, "unseenScale": C.UNSEEN, "gapPx": C.GAP, "islands": {"%s %s" % k: list(v) for k, v in RECT.items()},
                   "coveredFraction": round(sum(v[2] * v[3] for v in RECT.values()) / float(A * A), 4)}
def project(q, pts, S):                                      # v of the nearest point of the LOD0 profile
    best = (1e30, 0.0)
    for k in range(len(pts) - 1):
        a = np.array(pts[k], float); b = np.array(pts[k + 1], float); ab = b - a; t = float(np.clip(((np.array(q) - a) @ ab) / max(ab @ ab, 1e-30), 0.0, 1.0)); dist = float(np.linalg.norm(a + t * ab - np.array(q)))
        if dist < best[0] - 1e-9: best = (dist, S[k] + t * (S[k + 1] - S[k]))
    return best
for name, o in OBJ.items():
    pid, lod, pts, zones, nseg, dirs = INFO[name]; me = o.data; pts0 = L0[pid][2]; pr = [project(q, pts0, S0[pid]) for q in pts]; Sk = [p[1] for p in pr]
    band = np.zeros(len(me.polygons), int); me.attributes["band"].data.foreach_get("value", band); uvl = me.uv_layers.new(name="UVMap"); x0, y0, w, h = RECT[(pid, "strip")]
    for poly in me.polygons:
        b = int(band[poly.index]); js = [vi % nseg for vi in poly.vertices]
        if b >= 0:
            wrap = max(js) == nseg - 1 and min(js) == 0
            for li, vi in zip(poly.loop_indices, poly.vertices):
                k, j = divmod(vi, nseg); u = 1.0 if (wrap and j == 0) else j / float(nseg); uvl.data[li].uv = ((x0 + u * w) / A, (y0 + Sk[k] * D) / A)
        else:
            dx, dy, dw, dh = RECT[(pid, "disc0" if b == -1 else "disc1")]; rad = (min(dw, dh) - 1) / 2.0
            for li, vi in zip(poly.loop_indices, poly.vertices): cs, sn = dirs[vi % nseg]; uvl.data[li].uv = ((dx + dw / 2.0 + cs * rad) / A, (dy + dh / 2.0 + sn * rad) / A)
    for key, sel in (("strip", lambda b: b >= 0), ("disc0", lambda b: b == -1), ("disc1", lambda b: b == -2)):   # no mirrored island: UV orientation follows the face winding
        polys = [p for p in me.polygons if sel(int(band[p.index]))]; ux = (RECT[(pid, key)][0] + RECT[(pid, key)][2] / 2.0) / A; q = [[uvl.data[p.loop_start + i].uv.copy() for i in range(3)] for p in polys]
        if sum((b_[0] - a_[0]) * (c_[1] - a_[1]) - (b_[1] - a_[1]) * (c_[0] - a_[0]) for a_, b_, c_ in q) < 0:
            for p in polys:
                for li in p.loop_indices: u_, v_ = uvl.data[li].uv; uvl.data[li].uv = (2 * ux - u_, v_)
    if min(b_ - a_ for a_, b_ in zip(Sk, Sk[1:])) <= 1e-6: raise RuntimeError("%s: a band collapses in v: %s" % (name, Sk))
    REP["parts"][pid]["lods"]["LOD%d" % lod]["profileToLod0MaxCm"] = round(max(p[0] for p in pr), 4)
for name, o in OBJ.items():                                 # SourceProjection layer by the convert_meshes.py rule (Unity axes), like the source parts
    sp = o.data.uv_layers.new(name="SourceProjection")
    for poly in o.data.polygons:
        n = poly.normal; a = (abs(n.y), abs(n.z), abs(n.x)); pair = (2, 1) if a[0] > a[1] and a[0] > a[2] else ((0, 1) if a[2] > a[1] else (0, 2))
        for li in poly.loop_indices:
            p = o.data.vertices[o.data.loops[li].vertex_index].co + o.location; uu = (-p.y, p.z, p.x); sp.data[li].uv = (uu[pair[0]], uu[pair[1]])
    o.data.uv_layers["UVMap"].active = True; o.data.uv_layers["UVMap"].active_render = True
def export(o, path):                                        # identical settings to the DETAIL-02 / DETAIL-03 builds
    loc = o.location.copy(); o.location = (0, 0, 0)
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='EDGE', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    o.location = loc
for name, o in OBJ.items(): export(o, os.path.join(OUT, "fbx", name + ".fbx"))
for g in C.TAGS.values():
    for l in (1, 2): coll("%s_LOD%d" % (g, l)).hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "K0102_ServicePump.blend"), compress=True)
REP["totals"] = {g: {"LOD%d" % l: sum(REP["parts"][p]["lods"]["LOD%d" % l]["triangles"] for p in CON[g]["ids"]) for l in range(3)} for g in ("main", "backup")}
REP["budget"] = {g: CON[g]["lodTriangles"] for g in ("main", "backup")}; REP["original"] = {g: sum(REF[p]["triangles"] for p in CON[g]["ids"]) for g in ("main", "backup")}
for g in ("main", "backup"):
    if any(REP["totals"][g]["LOD%d" % l] > CON[g]["lodTriangles"][l] for l in range(3)): raise RuntimeError("%s over the triangle budget: %s" % (g, REP["totals"][g]))
json.dump(REP, open(os.path.join(OUT, "data", "build-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SP_BUILD_OK", REP["totals"], "density", D, "covered", REP["uvLayout"]["coveredFraction"], flush=True)
