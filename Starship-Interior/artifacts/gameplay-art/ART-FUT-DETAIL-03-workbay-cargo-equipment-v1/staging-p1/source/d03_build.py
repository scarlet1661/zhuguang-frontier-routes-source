# ART-FUT-DETAIL-03 (Claude): workbay / cargo equipment candidates of one contract group, three LODs each, one shared 2K atlas, in world
# axes. Derived from ART-FUT-DETAIL-02 p34_build.py (pivots, build guard, triangulation, smoothing, UV layout, LOD UV transfer, export
# settings unchanged). Every part keeps its own pivot (vertices relative to the contract origin in float64, one float32 rounding, like the
# batch FBX), its own world box (a pressed-back vertex is reported and must be 0 in a delivered build) and the faces its neighbours sit on:
# details only REMOVE material inside the original silhouette (grooves, stepped borders, chamfers), so nothing grows into a neighbour.
# Kernel: rounded-rectangle or round sections lofted along one world axis (u, v across, w along). All loft quads are planar (every loop of
# one loft has the same angular parametrisation, so neighbouring chords are parallel).
# P1 port service cabinet (21):
#   00227 cabinet      original silhouette (r 3.5 plan corners, tapered plinth 2..15, sloped cap 185..205) with shadow grooves where the
#                      plinth and the cap meet the body; plinth in dark steel (kick plate), back face against the hull unseen
#   00228 panel        service door: field standing proud of a 2.2 cm recessed frame band, rubber gasket on the riser
#   00229/30 rails     mounting rails: 3.5 cm stepped flanges either side of the field the hand-rail brackets sit on
#   00231-33 bars      guard bars with a 1.2 cm pressed front chamfer (bare metal)
#   00234/36 straps    canister strap plates, 00235/37 tag plates: stepped border; the field keeps the original front plane under the
#                      protected source labels (text_part_01579/01581/01597/01599 stay 0.75 cm in front of it)
#   01564/82 canisters 40-sided pressure canisters with two circumferential weld grooves outside the strap; ends hidden in the collars
#   collars (8)        solid clamp collars as before (the canister passes through), 0.6 cm machined chamfers, centre split groove
# LODs: LOD1 keeps every step and groove with fewer corner / round segments; LOD2 drops steps and grooves, keeps every face plane the
# neighbours sit on. UVs: LOD0 smart projection (46 deg), unseen faces at a quarter density, per-part density weights (the big cabinet
# body lower), whole atlas; LOD1/2 map each triangle onto one LOD0 island.
# Usage: blender --background --factory-startup --python d03_build.py -- <Starship-Unreal-Lab dir> <fbx_raw dir> <inventory json> <group> <out dir>
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, FBXRAW, INVP, GROUP, OUT = argv[:5]
sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
for d in ("fbx", "blend", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-03-workbay-cargo-equipment.json"), encoding="utf-8"))
REF = {p["id"]: p for p in CON["referenceParts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
PARTS = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}; INV = json.load(open(INVP, encoding="utf-8"))["parts"]
IDS = CON["groups"][GROUP]; TAG = {"P1_port_service_cabinet": "P1"}[GROUP]; ALL = {p["id"] for p in CON["referenceParts"]}
REP = {"group": GROUP, "batch": TAG, "parts": {}}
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
lo_r = np.min([REF[p]["boundsMin"] for p in IDS], 0) - [160, 60, 10]; hi_r = np.max([REF[p]["boundsMax"] for p in IDS], 0) + [160, 330, 80]   # the survey region
ctx = [q for q, p in PARTS.items() if p.get("kind") != "label" and p.get("fbx") and (np.array(p["boundsMax"]) >= lo_r).all() and (np.array(p["boundsMin"]) <= hi_r).all()
       and not p["sourcePath"].startswith(("Kestrel/ExteriorP2", "Kestrel/HullArmor", "Kestrel/Canopy"))]
for pid in sorted(ctx):
    p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid); V = np.array(m["vertices"], float) * [100, -100, 100] + p["origin"]
    me = bpy.data.meshes.new("SRC_%s_%s" % (pid, p["name"])); me.from_pydata([tuple(Bv(v)) for v in V], [], [tuple(t) for t in m["polygons"]]); me.update()
    if p.get("slots") and p["slots"][0] in MATS: me.materials.append(srcmat(p["slots"][0]))
    o = bpy.data.objects.new(me.name, me); coll("SRC_%s_Original" % TAG if pid in IDS else "SRC_Context").objects.link(o)
REP["context"] = {"parts": len(ctx), "region": [lo_r.tolist(), hi_r.tolist()]}
# ---------------------------------------------------------------- kernel (world cm; a frame maps loft coordinates (u, v, w) onto world axes)
ZONES = {"coat_body": 0, "coat_dark": 1, "ivory": 2, "bare_metal": 3, "coat_strap": 4, "canister": 5, "rubber": 6, "steel_dark": 7}
class Mesh:
    def __init__(s): s.V, s.F, s.Z, s.H = [], [], [], []
    def v(s, p): s.V.append(p); return len(s.V) - 1
    def f(s, idx, zone): s.F.append(list(idx)); s.Z.append(ZONES[zone.rstrip("!")]); s.H.append(int(zone.endswith("!")))
def to_world(fr, u, v, w): ax, sg = fr; p = [0.0, 0.0, 0.0]; p[ax[0]] = sg[0] * u; p[ax[1]] = sg[1] * v; p[ax[2]] = sg[2] * w; return tuple(p)
FRONT_PY = ((0, 2, 1), (1, 1, 1))                           # port side plates: u = x, v = z, w = y (front face towards +y, the aisle)
UP = ((0, 1, 2), (1, 1, 1))                                 # vertical lofts: u = x, v = y, w = z
def rr2(cu, cv, hu, hv, r, seg):                            # rounded rectangle CCW, 4 * (seg + 1) points, r kept >= 0.6 and below the half sizes
    r = min(max(r, 0.6), hu - 0.05, hv - 0.05); pts = []
    for (s0, s1, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        q0, q1 = cu + s0 * (hu - r), cv + s1 * (hv - r)
        pts += [(q0 + r * math.cos(math.radians(a0 + 90.0 * j / seg)), q1 + r * math.sin(math.radians(a0 + 90.0 * j / seg))) for j in range(seg + 1)]
    return pts
def circ2(cu, cv, R, n): return [(cu + R * math.cos(2 * math.pi * k / n), cv + R * math.sin(2 * math.pi * k / n)) for k in range(n)]
def loops_solid(m, loops, zones):                           # loops from w0 to w1; caps on both ends; zones: first cap, bands, last cap
    if len(zones) != len(loops) + 1: raise RuntimeError("zones %d for %d loops" % (len(zones), len(loops)))
    I = [[m.v(p) for p in lp] for lp in loops]; n = len(I[0])
    m.f(I[0][::-1], zones[0])
    for k, (a_, b_) in enumerate(zip(I, I[1:])):
        for i in range(n): m.f((a_[i], a_[(i + 1) % n], b_[(i + 1) % n], b_[i]), zones[k + 1])
    m.f(I[-1], zones[-1])
def loft_rr(m, fr, prof, cu, cv, hu, hv, r, seg, zones):   # prof [(w, inset)] or [(w, inset_u, inset_v, r)]
    L = []
    for e in prof:
        w, iu, iv, rr_ = (e[0], e[1], e[1], r - e[1]) if len(e) == 2 else e
        L.append([to_world(fr, a, b, w) for a, b in rr2(cu, cv, hu - iu, hv - iv, rr_, seg)])
    loops_solid(m, L, zones)
def loft_round(m, fr, prof, cu, cv, n, zones): loops_solid(m, [[to_world(fr, a, b, w) for a, b in circ2(cu, cv, R, n)] for w, R in prof], zones)
def frame_of(pid, fr):                                      # loft coordinates of the part's own box
    lo, hi = np.array(REF[pid]["boundsMin"]), np.array(REF[pid]["boundsMax"]); ax, sg = fr
    c = lambda i: (sg[i] * lo[ax[i]] + sg[i] * hi[ax[i]]) / 2; h = lambda i: (hi[ax[i]] - lo[ax[i]]) / 2
    w0, w1 = sorted((sg[2] * lo[ax[2]], sg[2] * hi[ax[2]])); return c(0), c(1), h(0), h(1), w0, w1
def hide_plane(m, axis, value, tol=0.01):                   # faces lying in a plane against a wall / hull: unseen
    for k, f in enumerate(m.F):
        if all(abs(m.V[i][axis] - value) <= tol for i in f): m.H[k] = 1
# ---------------------------------------------------------------- part designs
def cabinet(pid, lod):
    m = Mesh(); seg = (4, 2, 1)[lod]; cx, cy = -865.0, -260.0
    if lod < 2:
        L = [(2.0, 82.5, 45.0, 3.4, "steel_dark!"), (13.6, 89.19, 49.46, 3.5, "steel_dark"), (13.6, 89.0, 49.2, 2.9, "steel_dark"), (15.2, 89.0, 49.2, 2.9, "steel_dark"),
             (15.2, 90.0, 50.0, 3.5, "steel_dark"), (183.6, 90.0, 50.0, 3.5, "coat_body"), (183.6, 89.4, 49.4, 2.9, "coat_body"), (185.2, 89.4, 49.4, 2.9, "steel_dark"),
             (185.2, 89.9, 49.92, 3.5, "steel_dark"), (204.2, 80.88, 42.8, 3.5, "coat_body"), (205.0, 80.1, 42.0, 2.7, "coat_body")]
    else:
        L = [(2.0, 82.5, 45.0, 3.4, "steel_dark!"), (15.0, 90.0, 50.0, 3.5, "steel_dark"), (185.0, 90.0, 50.0, 3.5, "coat_body"), (205.0, 80.5, 42.5, 3.5, "coat_body")]
    loops = [[to_world(UP, a, b, z) for a, b in rr2(cx, cy, hx, hy, r, seg)] for z, hx, hy, r, _ in L]
    loops_solid(m, loops, [L[0][4]] + [L[k + 1][4] for k in range(len(L) - 1)] + ["coat_body"])
    hide_plane(m, 1, -310.0); return m                      # back face against the hull
def plate(pid, border, recess, zs, lod, back_ch=0.6, front_ch=0.3, fr=FRONT_PY):   # zs: (side, border band, riser, front field)
    m = Mesh(); cu, cv, hu, hv, w0, w1 = frame_of(pid, fr); seg = (3, 2, 1)[lod]; side, band, riser, front = zs
    prof = [(w0, back_ch), (w0 + back_ch, 0.0)]; zones = [side + "!", side + "!"]          # back face and back chamfer sit on / in the mount
    if border and lod < 2:                                  # the outer edge follows the original 0.6 cm front chamfer down to the recess depth
        prof += [(w1 - 0.6, 0.0)] + ([(w1 - recess, 0.6 - recess)] if recess < 0.6 else []); zones += [side] + ([side] if recess < 0.6 else [])
        prof += [(w1 - recess, border), (w1 - front_ch, border), (w1, border + front_ch)]; zones += [band, riser, front, front]
    else:
        prof += [(w1 - 0.6, 0.0), (w1, 0.6)]; zones += [side, front, front]
    loft_rr(m, fr, prof, cu, cv, hu, hv, 1.96, seg, zones); return m
def bar(pid, lod, fr=FRONT_PY):
    m = Mesh(); cu, cv, hu, hv, w0, w1 = frame_of(pid, fr); seg = (3, 2, 1)[lod]; fc = 1.2 if lod < 2 else 0.6
    loft_rr(m, fr, [(w0, 0.6), (w0 + 0.6, 0.0), (w1 - fc, 0.0), (w1, fc)], cu, cv, hu, hv, 1.96, seg, ["bare_metal!", "bare_metal!", "bare_metal", "bare_metal", "bare_metal"]); return m
def canister(pid, lod):
    m = Mesh(); lo, hi = np.array(REF[pid]["boundsMin"]), np.array(REF[pid]["boundsMax"]); cx, cy = (lo[:2] + hi[:2]) / 2; R = 14.5; z0, z1 = lo[2], hi[2]; n = (40, 24, 16)[lod]
    prof = [(z0, R)]; zones = ["canister!"]                 # the original end planes: both ends sit inside the bottom / top collars, and the
    if lod < 2:                                             # small fittings at the top rim (ServiceMesh_1715) are embedded in them
        for zc in (87.0, 125.0): prof += [(zc - 0.4, R), (zc - 0.4, R - 0.35), (zc + 0.4, R - 0.35), (zc + 0.4, R)]; zones += ["canister"] * 4
    prof += [(z1, R)]; zones += ["canister", "canister!"]
    loft_round(m, UP, prof, cx, cy, n, zones); return m
CAN_Z = {}                                                  # canister height range per collar (the collar's inner disc there is inside the canister: unseen)
def collar(pid, lod):
    m = Mesh(); lo, hi = np.array(REF[pid]["boundsMin"]), np.array(REF[pid]["boundsMax"]); cx, cy = (lo[:2] + hi[:2]) / 2; R = 16.9; z0, z1 = lo[2], hi[2]; zm = (z0 + z1) / 2
    n = (32, 20, 12)[lod]; cz0, cz1 = CAN_Z[pid]; inner = lambda z: "coat_dark!" if cz0 < z < cz1 else "coat_dark"
    prof = [(z0, 13.8), (z0, R - 0.6), (z0 + 0.6, R)]; zones = [inner(z0), "coat_dark", "steel_dark"]   # end faces: inner disc + annulus (split at r 13.8)
    if lod < 2: prof += [(zm - 0.35, R), (zm - 0.35, R - 0.15), (zm + 0.35, R - 0.15), (zm + 0.35, R)]; zones += ["coat_dark", "steel_dark", "steel_dark", "steel_dark"]   # shallow split
    prof += [(z1 - 0.6, R), (z1, R - 0.6), (z1, 13.8)]; zones += ["coat_dark", "steel_dark", "coat_dark", inner(z1)]    # line: ServiceMesh_1715 (r <= 16.71) stays enclosed
    loft_round(m, UP, prof, cx, cy, n, zones); return m
BUILD = {"part_00227": ("Cabinet", lambda l: cabinet("part_00227", l)),
         "part_00228": ("ServicePanel", lambda l: plate("part_00228", 2.2, 0.6, ("coat_dark", "coat_dark", "rubber", "coat_dark"), l))}
for p_ in ("part_00229", "part_00230"): BUILD[p_] = ("MountRail", lambda l, p_=p_: plate(p_, 3.5, 0.6, ("ivory", "ivory", "ivory", "ivory"), l))
for p_ in ("part_00231", "part_00232", "part_00233"): BUILD[p_] = ("GuardBar", lambda l, p_=p_: bar(p_, l))
for p_ in ("part_00234", "part_00236"): BUILD[p_] = ("StrapPlate", lambda l, p_=p_: plate(p_, 1.4, 0.5, ("coat_strap", "coat_strap", "coat_strap", "coat_strap"), l))
for p_ in ("part_00235", "part_00237"): BUILD[p_] = ("TagPlate", lambda l, p_=p_: plate(p_, 1.2, 0.4, ("ivory", "ivory", "ivory", "ivory"), l))
for p_ in ("part_01564", "part_01582"): BUILD[p_] = ("Canister", lambda l, p_=p_: canister(p_, l))
for p_ in ("part_01565", "part_01566", "part_01567", "part_01568", "part_01583", "part_01584", "part_01585", "part_01586"): BUILD[p_] = ("Collar", lambda l, p_=p_: collar(p_, l))
for cans, cols in (("part_01564", ("part_01565", "part_01566", "part_01567", "part_01568")), ("part_01582", ("part_01583", "part_01584", "part_01585", "part_01586"))):
    for c_ in cols: CAN_Z[c_] = (REF[cans]["boundsMin"][2], REF[cans]["boundsMax"][2])
DENS = {"part_00227": 0.55, "part_00228": 0.7}               # UV density weights (1.0 otherwise): the big cabinet faces and the mostly hidden door lower
SMOOTH = 35
MAT = bpy.data.materials.new("MI_D03_WorkbayA"); MAT.use_nodes = True; MAT.use_fake_user = True; MAT.use_backface_culling = True   # opaque, one-sided
REP["material"] = {"name": "MI_D03_WorkbayA", "twoSided": False, "blendMode": "opaque", "backfaceCulling": True, "note": "new candidate material; original shared materials untouched"}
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
OBJ = {}
for pid in IDS:
    role, fn = BUILD[pid]; ref = REF[pid]; O = np.array(ref["origin"])
    for lod in range(3):
        m = fn(lod); name = "SM_D03_%s_%s_LOD%d" % (ref["name"], role, lod)
        Wv = np.array(m.V, float); lo_b, hi_b = np.array(ref["boundsMin"]), np.array(ref["boundsMax"])
        Wc = np.clip(Wv, lo_b, hi_b); mv = np.abs(Wc - Wv).max(1); moved = mv > 1e-9
        if mv.max() > 0.35: raise RuntimeError("%s needs a %.3f cm trim at %s: fix the design" % (name, mv.max(), np.round(Wv[int(mv.argmax())], 2)))
        Wv = np.where(moved[:, None], Wc, Wv); P = REP["parts"].setdefault(pid, {}); P.update({"role": role})
        P.setdefault("cornerTrim", {})["LOD%d" % lod] = {"vertices": int(moved.sum()), "maxCm": round(float(mv.max()), 4)}
        P.setdefault("maxPolygonNonPlanarityCm", {})["LOD%d" % lod] = round(max([float(np.abs((Wv[f] - Wv[f].mean(0)) @ np.linalg.svd(Wv[f] - Wv[f].mean(0))[2][2]).max()) for f in m.F if len(f) > 3] or [0.0]), 6)
        me = bpy.data.meshes.new(name); me.from_pydata([((w[0] - O[0]) / 100.0, -(w[1] - O[1]) / 100.0, (w[2] - O[2]) / 100.0) for w in Wv], [], m.F); me.update(); me.materials.append(MAT)   # relative in float64, one float32 rounding
        me.attributes.new("zone", 'INT', 'FACE').data.foreach_set("value", m.Z); me.attributes.new("unseen", 'INT', 'FACE').data.foreach_set("value", m.H)
        bm = bmesh.new(); bm.from_mesh(me); orient_shells(bm); bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.normal_update()
        if orient_shells(bm): raise RuntimeError("%s: shells inward after triangulation" % name)
        bad = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        for e in bm.edges: a = e.calc_face_angle(); e.smooth = a is not None and a < math.radians(SMOOTH)
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me); bm.free(); me.update()
        if bad: raise RuntimeError("%s: %d non-manifold edges" % (name, bad))
        o = bpy.data.objects.new(name, me); o.location = Bv(O); coll("%s_LOD%d" % (TAG, lod)).objects.link(o); OBJ[name] = o
        P.setdefault("lods", {})["LOD%d" % lod] = {"name": name, "triangles": len(me.polygons)}; P["originalTriangles"] = ref["triangles"]
        print("BUILT", name, len(me.polygons), flush=True)
# ---------------------------------------------------------------- UVs (as p34_build.py): LOD0 projection, unseen x0.25, ring islands cut, density weights, whole atlas
def edit_uv(objs, ops):
    for x in list(SC.objects): x.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    with bpy.context.temp_override(active_object=objs[0], selected_objects=objs, selected_editable_objects=objs, object=objs[0]):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); ops(); bpy.ops.object.mode_set(mode='OBJECT')
L0 = [OBJ[n] for n in OBJ if n.endswith("LOD0")]
for o in L0: o.data.uv_layers.new(name="UVMap")
for o in L0: edit_uv([o], lambda: bpy.ops.uv.smart_project(angle_limit=math.radians(46), island_margin=0.003, area_weight=0.0, correct_aspect=True, scale_to_bounds=False))
edit_uv(L0, lambda: bpy.ops.uv.average_islands_scale())
def tri_data(o):
    me = o.data; nt = len(me.polygons); ls = np.zeros(nt, int); me.polygons.foreach_get("loop_start", ls); LI = ls[:, None] + np.arange(3)[None]
    vi = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", vi); co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)[vi[LI]] * 100.0, LI, vi
def get_uv(o): uv = np.zeros(len(o.data.loops) * 2); o.data.uv_layers["UVMap"].data.foreach_get("uv", uv); return uv.reshape(-1, 2)
def set_uv(o, uv): o.data.uv_layers["UVMap"].data.foreach_set("uv", uv.ravel())
def islands(o):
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
def tri_area2(P): return np.abs((P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 1, 1] - P[:, 0, 1]) * (P[:, 2, 0] - P[:, 0, 0])) / 2
REP["uvLayout"] = {"unseenScale": 0.25, "densityWeights": DENS, "unseenPatches": {}, "ringIslandsSplit": {}}
PID_OF = {REP["parts"][p]["lods"]["LOD0"]["name"]: p for p in IDS}
for o in L0:
    TRo, LI, _ = tri_data(o); uv = get_uv(o); isl = islands(o); hid = np.zeros(len(LI), int); o.data.attributes["unseen"].data.foreach_get("value", hid); n = 0
    for k in np.unique(isl):
        tt = np.where((isl == k) & (hid == 1))[0]
        if len(tt): lp = np.unique(LI[tt]); c = uv[lp].mean(0); uv[lp] = c + 0.25 * (uv[lp] - c); n += 1
    uv = uv * DENS.get(PID_OF[o.name], 1.0); set_uv(o, uv); REP["uvLayout"]["unseenPatches"][o.name] = n
    isl = islands(o); uv = get_uv(o); m = 0; Fw = (TRo.mean(1) / 100.0 + np.array(o.location)) * 100.0 * [1, -1, 1]
    for k in np.unique(isl):                                # ring-shaped islands (stepped borders, risers) are cut in four along their own two long axes
        tt = np.where(isl == k)[0]; P = uv[LI[tt]]; bb = P.reshape(-1, 2).max(0) - P.reshape(-1, 2).min(0)
        if tri_area2(P).sum() >= 0.25 * bb[0] * bb[1] or len(tt) < 8: continue
        ext = Fw[tt].max(0) - Fw[tt].min(0); a1, a2 = np.argsort(ext)[::-1][:2]; fa, fu = Fw[tt, a1], Fw[tt, a2]
        ca, cu = (fa.max() + fa.min()) / 2, (fu.max() + fu.min()) / 2; ha, hu = (fa.max() - fa.min()) / 2, (fu.max() - fu.min()) / 2
        side = np.where(np.abs(fa - ca) / max(ha, 1e-6) >= np.abs(fu - cu) / max(hu, 1e-6), np.where(fa > ca, 0, 1), np.where(fu > cu, 2, 3))
        for sd in range(4): lp = np.unique(LI[tt[side == sd]]); uv[lp] += ((sd + 1) * 1.2 * bb.max(), 0.0)
        m += 1
    set_uv(o, uv); REP["uvLayout"]["ringIslandsSplit"][o.name] = m
allu = np.concatenate([get_uv(o) for o in L0]); lo, hi = allu.min(0), allu.max(0); s = min(0.98 / (hi[0] - lo[0]), 0.98 / (hi[1] - lo[1]))
for o in L0: set_uv(o, (get_uv(o) - lo) * s + 0.01)
dm = bpy.data.meshes.new("UVBOX"); dm.from_pydata([(0, 0, 0), (0.001, 0, 0), (0, 0.001, 0), (1, 0, 0), (1.001, 0, 0), (1, 0.001, 0)], [], [(0, 1, 2), (3, 4, 5)])
dm.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 0.0004, 0, 0, 0.0004, 1, 1, 0.9996, 1, 1, 0.9996]); dummy = bpy.data.objects.new("UVBOX", dm); SC.collection.objects.link(dummy)
edit_uv(L0 + [dummy], lambda: bpy.ops.uv.pack_islands(udim_source='ORIGINAL_AABB', rotate=True, rotate_method='CARDINAL', scale=True, margin_method='FRACTION', margin=0.0025))
bpy.data.objects.remove(dummy, do_unlink=True); bpy.data.meshes.remove(dm)
allu = np.concatenate([get_uv(o) for o in L0]); REP["uvLayout"]["bounds"] = [np.round(allu.min(0), 5).tolist(), np.round(allu.max(0), 5).tolist()]
if allu.min() < 0 or allu.max() > 1: raise RuntimeError("UVs leave the atlas: %s" % REP["uvLayout"]["bounds"])
def pt_tri_dist(P, TR):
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
for name, o in OBJ.items():                                 # LOD1/2: each triangle takes ONE LOD0 island; corners > 0.5 cm off it shrink to 2 %
    if name.endswith("LOD0"): continue
    s0 = OBJ[name[:-1] + "0"]; TR0, LI0, _ = tri_data(s0); uv0 = get_uv(s0); isl = islands(s0); n0 = unit_n(TR0)
    TR, LI, _ = tri_data(o); nn = unit_n(TR); D = pt_tri_dist(TR.mean(1), TR0) + 10.0 * ((nn @ n0.T) < 0.5); pick = D.argmin(1)
    out = np.zeros((len(o.data.loops), 2)); far, far_area = 0, 0.0
    for t in range(len(LI)):
        cand = np.where(isl == isl[pick[t]])[0]; Dc = pt_tri_dist(np.vstack([TR[t], TR[t].mean(0)[None]]), TR0[cand]); uvs = []
        for k in range(4):
            j = cand[Dc[k].argmin()]; a, b, c = TR0[j]; p = TR[t, k] if k < 3 else TR[t].mean(0); v0, v1, v2 = b - a, c - a, p - a
            d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01; w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den
            uvs.append((1 - w1 - w2) * uv0[LI0[j, 0]] + w1 * uv0[LI0[j, 1]] + w2 * uv0[LI0[j, 2]])
        if Dc[:3].min(1).max() > 0.5:
            far += 1; far_area += float(np.linalg.norm(np.cross(TR[t, 1] - TR[t, 0], TR[t, 2] - TR[t, 0])) / 2); uvs = [uvs[3] + 0.02 * (x - uvs[3]) for x in uvs[:3]]
        for k in range(3): out[LI[t, k]] = uvs[k]
    out = np.clip(out, 0.0, 1.0); o.data.uv_layers.new(name="UVMap").data.foreach_set("uv", out.ravel())
    REP["lodUV"][name] = {"triangles": len(LI), "shrunkFarTriangles": far, "shrunkAreaCm2": round(far_area, 2)}; print("LODUV", name, REP["lodUV"][name], flush=True)
for name, o in OBJ.items():                                 # SourceProjection layer by the convert_meshes.py rule (Unity axes), like the source parts
    sp = o.data.uv_layers.new(name="SourceProjection")
    for poly in o.data.polygons:
        n = poly.normal; a = (abs(n.y), abs(n.z), abs(n.x)); pair = (2, 1) if a[0] > a[1] and a[0] > a[2] else ((0, 1) if a[2] > a[1] else (0, 2))
        for li in poly.loop_indices:
            p = o.data.vertices[o.data.loops[li].vertex_index].co + o.location; uu = (-p.y, p.z, p.x); sp.data[li].uv = (uu[pair[0]], uu[pair[1]])
def export(o, path):                                        # identical settings to the DETAIL-02 builds
    loc = o.location.copy(); o.location = (0, 0, 0)
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='EDGE', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    o.location = loc
for name, o in OBJ.items(): export(o, os.path.join(OUT, "fbx", name + ".fbx"))
for c in ("%s_LOD1" % TAG, "%s_LOD2" % TAG): coll(c).hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "D03_Workbay_%s.blend" % TAG), compress=True)
REP["totals"] = {"LOD%d" % l: sum(REP["parts"][p]["lods"]["LOD%d" % l]["triangles"] for p in IDS) for l in range(3)}
json.dump(REP, open(os.path.join(OUT, "data", "build-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("D03_BUILD_OK", TAG, REP["totals"], flush=True)
