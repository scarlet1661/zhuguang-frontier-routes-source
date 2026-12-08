# ART-FUT-DETAIL-02 P3 / P4 (Claude): 16 control-module parts and 3 insert pads (MAIN204 addendum: the three hidden boot rings 00135..00137
# stay original; the boot skirt may reach z 109.74; the throttle head top is the original support plane), three LODs each, atlas B, in world
# axes (the parts are axis-aligned: identity rotation in their source transforms). Inputs: contract, manifest, the inventory of
# p34_inventory.py. Every part keeps its own pivot (vertices relative to the contract origin, like batch_000.fbx), its own world box
# (build guard; a pressed-back vertex is reported and must be 0 in a delivered build), its bottom contact, and every top surface another
# part stands on: a stepped edge is only cut where the footprints of the carried parts (vertices within 0.35 cm of the top) stay at least
# 0.3 cm away. Runtime: all 22 are static visuals (runtime-bindings: kind visual, mechanism false, collision false), so no motion pivots.
#   right stick   00133 machined mounting plate with a stepped edge; 00134 rubber bellows boot inside the old frustum (clamp ring at the
#                 foot, five folds; the three hidden rings 00135..00137 stay inside the folds); 00138 grip: metal collar, rubber grip zone
#                 with three finger rings, seam, coated head; 00139 thumb cap with a stepped edge (top kept where CockpitMesh_1274 sits)
#   left throttle 00140 base plate / 00141 panel with stepped edges only where nothing stands; 00142 handle head: coated shoulders and a
#                 grooved rubber band; bottom face (stem 1288 below) and top support face (the five bars 1289..1293 on it) are the original
#                 planes and outlines (an earlier greybox lowered the top 0.02 cm; MAIN204 rejected that: restored)
#   strip / keys  00143 switch strip (top kept under the switch guards); eight keys = bezel frame + cap (warm or metal like the originals)
#   inserts (P4)  00077 / 00089 / 00100: same top face and chamfer, a 0.3 cm embedding seam round the visible side
# LODs: LOD1 keeps every band, fold and ring with fewer corner segments; LOD2 drops steps, seams, folds and rings but keeps
# every top / bottom height. UVs: LOD0 smart projection (46 deg), unseen faces at a quarter density, frame islands cut in four, P4
# islands at half the P3 density (quiet coated plates), packed into the whole atlas B; LOD1/2 map each triangle onto one LOD0 island.
# Zones (face attribute "zone"): coat_light 0, coat_dark 1, bare_metal 2, rubber 3, warm 4, coat_mid 5; "!" = unseen.
# Usage: blender --background --factory-startup --python p34_build.py -- <Starship-Unreal-Lab dir> <fbx_raw dir> <inventory json> <out dir>
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, FBXRAW, INVP, OUT = argv[:4]
sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
for d in ("fbx", "blend", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-02-cockpit-equipment.json"), encoding="utf-8"))
REF = {p["id"]: p for p in CON["referenceParts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
PARTS = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}; INV = json.load(open(INVP, encoding="utf-8"))["parts"]
ADD = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-02-p34-addendum.json"), encoding="utf-8"))   # MAIN204 addendum
P3, P4 = ADD["scope"]["P3ReplacementParts"], ADD["scope"]["P4ReplacementParts"]; IDS = P3 + P4   # 16 + 3: the hidden boot rings stay original
BOXMIN = {ADD["bootSkirt"]["part"]: [None, None, ADD["bootSkirt"]["candidateMinimumZCm"]]}          # the only box exception: the boot skirt
TOPZ = ADD["throttleSupport"]["restoreTopPlaneZCm"]
REP = {"batch": "P3+P4", "parts": {}, "addendum": {"retainedOriginal": ADD["scope"]["retainedOriginalParts"], "bootMinZ": ADD["bootSkirt"]["candidateMinimumZCm"], "throttleTopZ": TOPZ}}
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
SKIP = ("Kestrel/ExteriorP2", "Kestrel/HullArmor", "Kestrel/Canopy", "Kestrel/CockpitLowerPressureSkin")
ctx = [pid for pid, p in PARTS.items() if p["boundsMax"][0] >= 640 and p["boundsMin"][0] <= 900 and abs(p["boundsMin"][1] + p["boundsMax"][1]) / 2 <= 240
       and p["boundsMax"][2] >= -5 and p["boundsMin"][2] <= 200 and not p["sourcePath"].startswith(SKIP)]
SRC = {}
for pid in sorted(ctx):
    p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid); V = np.array(m["vertices"], float) * [100, -100, 100] + p["origin"]; SRC[pid] = V
    me = bpy.data.meshes.new("SRC_%s_%s" % (pid, p["name"])); me.from_pydata([tuple(Bv(v)) for v in V], [], [tuple(t) for t in m["polygons"]]); me.update()
    me.materials.append(srcmat(p["slots"][0])); o = bpy.data.objects.new(me.name, me); coll("SRC_P34_Original" if pid in IDS else "SRC_Context").objects.link(o)   # kept rings: context
# ---------------------------------------------------------------- kernel (world cm: first axis x, second y, third z)
ZONES = {"coat_light": 0, "coat_dark": 1, "bare_metal": 2, "rubber": 3, "warm": 4, "coat_mid": 5}
class Mesh:
    def __init__(s): s.V, s.F, s.Z, s.H = [], [], [], []
    def v(s, p): s.V.append(p); return len(s.V) - 1
    def f(s, idx, zone): s.F.append(list(idx)); s.Z.append(ZONES[zone.rstrip("!")]); s.H.append(int(zone.endswith("!")))
def rr(cx, cy, hx, hy, r, seg, z, nx, ny):                  # rounded rectangle loop CCW at height z; straight sides split nx / ny times
    r = max(min(r, hx - 0.01, hy - 0.01), 0.02); pts, arcs = [], []
    for (s0, s1, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        q0, q1 = cx + s0 * (hx - r), cy + s1 * (hy - r)
        arcs.append([(q0 + r * math.cos(math.radians(a0 + 90.0 * j / seg)), q1 + r * math.sin(math.radians(a0 + 90.0 * j / seg))) for j in range(seg + 1)])
    for i, arc in enumerate(arcs):
        pts += arc; nxt = arcs[(i + 1) % 4][0]; n = nx if i % 2 == 0 else ny   # i even: side along x
        pts += [tuple(a + (b - a) * j / n for a, b in zip(arc[-1], nxt)) for j in range(1, n)]
    return [(p[0], p[1], z) for p in pts]
def loops_solid(m, loops, zones):                           # loops bottom -> top; caps on both ends; zones: bottom cap, bands, top cap
    if len(zones) != len(loops) + 1: raise RuntimeError("zones %d for %d loops" % (len(zones), len(loops)))
    I = [[m.v(p) for p in lp] for lp in loops]; n = len(I[0])
    m.f(I[0][::-1], zones[0])
    for k, (a_, b_) in enumerate(zip(I, I[1:])):
        for i in range(n): m.f((a_[i], a_[(i + 1) % n], b_[(i + 1) % n], b_[i]), zones[k + 1])
    m.f(I[-1], zones[-1])
SUB = (4, 8, 1e9)                                           # straight-side split length per LOD (cm); LOD2 = no splits
def loft(m, prof, cx, cy, hx, hy, r, seg, zones, env=None, lod=0, rfun=None):   # prof: [(z, inset)], env(z) -> (cx, cy, hx, hy) for tapered parts;
    nx, ny = max(1, round(hx / SUB[lod])), max(1, round(hy / SUB[lod])); L = []   # rfun(inset) -> corner radius (default r - inset)
    if env: e0 = env(prof[0][0]); nx, ny = max(1, round(e0[2] / SUB[lod])) if lod < 2 else 1, max(1, round(e0[3] / SUB[lod])) if lod < 2 else 1
    if env and lod == 0: nx, ny = 1, 1                       # greybox LOD0 of the tapered parts was built with single sides: kept
    for z, i in prof:
        c0, c1, h0, h1 = env(z) if env else (cx, cy, hx, hy); L.append(rr(c0, c1, h0 - i, h1 - i, rfun(i) if rfun else r - i, seg, z, nx, ny))
    loops_solid(m, L, zones)
def geo(pid):                                               # original box, plan corner radius and first chamfer from the inventory
    q = INV[pid]; lo, hi = np.array(q["boundsMin"]), np.array(q["boundsMax"]); c, h = (lo + hi) / 2, (hi - lo) / 2
    lv = [x for x in q["heightLayersCm"] if isinstance(x, float)]; ch = round(lv[1] - lv[0], 3) if len(lv) >= 2 else 0.3
    return c, h, lo, hi, max(q["plan"].get("cornerRadiusX", 0.5), 0.3), ch
def carried_fp(pid):                                        # union box of what stands on this part's top (vertices within 0.35 cm of it)
    top = INV[pid]["boundsMax"][2]; boxes = []
    for c in INV[pid]["carries"]:
        V = SRC.get(c["part"])
        if V is None: continue
        S_ = V[np.abs(V[:, 2] - top) < 0.35]
        if len(S_): boxes.append((S_[:, :2].min(0), S_[:, :2].max(0)))
    return (np.min([b[0] for b in boxes], 0), np.max([b[1] for b in boxes], 0)) if boxes else None
def slab(pid, side, top, step=0.8, seam=None, top_ch=0.3, keep_top_ch=False, lod=0):   # stepped / seamed slab inside the original box
    c, h, lo, hi, r, ch = geo(pid); m = Mesh(); seg = (4 if r >= 1 else 3, 2, 1)[lod]; fp = carried_fp(pid); s = step
    if fp is not None:                                      # room between the carried footprints and the edge
        room = min(fp[0][0] - lo[0], hi[0] - fp[1][0], fp[0][1] - lo[1], hi[1] - fp[1][1]); s = min(step, room - 0.3)
    s = s if s >= 0.3 else 0.0; tch = ch if keep_top_ch else top_ch; z0, z1 = lo[2], hi[2]; zst = z1 - min(1.0, 0.4 * (z1 - z0))
    if lod == 2: s, seam = 0.0, None                        # LOD2: no step, no seam; same bottom / top heights
    prof = [(z0, ch), (z0 + ch, 0.0)]; zones = [side + "!", side]           # bottom face sits on / in its support: unseen
    if seam: prof += [(seam, 0.0), (seam, 0.25), (seam + 0.3, 0.25), (seam + 0.3, 0.0)]; zones += [side, side, side, side]
    if s: prof += [(zst, 0.0), (zst, s)]; zones += [side, top]
    prof += [(z1 - tch, s), (z1, s + tch)]; zones += [side, top, top]
    loft(m, prof, c[0], c[1], h[0], h[1], r, seg, zones, lod=lod)
    if lod == 0: REP["parts"].setdefault(pid, {})["design"] = {"stepInsetCm": s, "carriedFootprint": None if fp is None else [np.round(fp[0], 2).tolist(), np.round(fp[1], 2).tolist()]}
    return m
def lerp_env(levels):                                       # piecewise-linear outline between the original's loft levels (z, cx, cy, hx, hy)
    L = np.array(levels, float)
    def env(z): return tuple(np.interp(z, L[:, 0], L[:, k]) for k in range(1, 5))
    return env
def boot(lod=0):                                            # 00134: clamp ring + rubber folds (5 / 5 / none: LOD1 keeps the folds so its faces stay
    env = lerp_env([(110.5, 782, 113, 11.5, 9.5), (115, 782, 113, 10, 8.5), (122, 780.5, 113, 5.5, 4.5)]); m = Mesh(); nf = (5, 5, 0)[lod]   # on the LOD0 UV islands)
    zb = ADD["bootSkirt"]["candidateMinimumZCm"]           # MAIN204 addendum: the clamp ring reaches down to 0.01 cm into the plate top (old gap 0.76 cm),
    prof = [(zb, 0.0), (111.2, 0.0), (111.2, 0.25)]; zones = ["bare_metal!", "bare_metal", "bare_metal"]   # same XY as the old lower plane
    if nf:
        p = (121.4 - 111.2) / nf
        for k in range(nf): prof += [(111.2 + (k + 0.5) * p, 0.7), (111.2 + (k + 1) * p, 0.2)]; zones += ["rubber", "rubber"]
    else: prof += [(121.4, 0.45)]; zones += ["rubber"]
    prof += [(122.0, 0.45)]; zones += ["rubber", "rubber"]
    loft(m, prof, 0, 0, 0, 0, 1.4, (4, 2, 1)[lod], zones, env, lod); return m
def grip(lod=0):                                            # 00138: collar, rubber grip with three rings (none on LOD2), seam, coated head
    env = lerp_env([(128, 777.5, 113, 5.5, 4.5), (141, 774, 113, 7, 5), (147, 775.7, 113, 6.5, 8)]); m = Mesh()
    prof = [(128.0, 0.3), (128.4, 0.0), (129.6, 0.0), (129.6, 0.25)]; zones = ["bare_metal!", "bare_metal", "bare_metal", "bare_metal"]
    if lod < 2:
        for zc in (131.5, 134.0, 136.5): prof += [(zc - 0.3, 0.25), (zc - 0.15, 0.55), (zc + 0.15, 0.55), (zc + 0.3, 0.25)]; zones += ["rubber"] * 4
    prof += [(139.8, 0.25), (139.8, 0.6), (140.3, 0.6), (140.3, 0.0), (146.7, 0.0), (147.0, 0.3)]; zones += ["rubber", "rubber", "rubber", "coat_dark", "coat_dark", "coat_dark", "coat_dark"]
    loft(m, prof, 0, 0, 0, 0, 1.26, (4, 2, 1)[lod], zones, env, lod); return m
def handle_head(lod=0):                                     # 00142: shoulders + grooved rubber band (flat band on LOD2); MAIN204: the top face is the
    c, h, lo, hi, r, ch = geo("part_00142"); m = Mesh()     # original support plane again (UE z 128.99999991, the five bars sit on it unmoved) with the
    def rf(i): return 4.0 - (4.0 - 2.403) * i / 2.08        # original outline: the original's top / bottom loops have r 2.403 corners (measured)
    if lod < 2:
        prof = [(121.0, 2.08), (121.7, 1.15), (122.4, 0.5), (123.08, 0.0), (123.3, 0.15), (124.75, 0.15), (124.75, 0.4), (125.25, 0.4), (125.25, 0.15), (126.7, 0.15),
                (126.92, 0.0), (127.6, 0.5), (128.3, 1.15), (TOPZ, 2.08)]
        zones = ["coat_light!"] + ["coat_light"] * 3 + ["rubber"] * 7 + ["coat_light"] * 3 + ["coat_light"]
    else:
        prof = [(121.0, 2.08), (122.4, 0.5), (123.08, 0.0), (126.92, 0.0), (127.6, 0.5), (TOPZ, 2.08)]; zones = ["coat_light!", "coat_light", "coat_light", "rubber", "coat_light", "coat_light", "coat_light"]
    loft(m, prof, c[0], c[1], h[0], h[1], 4.0, 6, zones, lod=lod, rfun=rf); return m   # 6-segment corners on every LOD: the outer bars keep the original seat
def key(pid, lod=0):                                        # bezel frame + cap, cap finish of the original (warm or metal)
    c, h, lo, hi, r, ch = geo(pid); m = Mesh(); capz = "warm" if INV[pid]["material"]["slot"] == "mat_0012" else "bare_metal"; seg = (3, 2, 1)[lod]
    loft(m, [(lo[2], ch), (lo[2] + ch, 0.0), (108.1, 0.0), (108.3, 0.2)], c[0], c[1], h[0], h[1], 0.5, seg, ["coat_dark!", "coat_dark", "coat_dark", "coat_dark", "coat_dark"], lod=lod)
    loft(m, [(108.2, 0.6), (109.2, 0.6), (hi[2], 0.9)], c[0], c[1], h[0], h[1], 1.05, seg, [capz + "!", capz, capz, capz], lod=lod); return m   # cap corner r 0.45 / 0.15
BUILD = {"part_00133": ("Plate", lambda l: slab("part_00133", "bare_metal", "bare_metal", lod=l)), "part_00134": ("Boot", boot),
         "part_00138": ("Grip", grip),                      # 00135..00137 (hidden boot rings) are not rebuilt: MAIN204 keeps the originals
         "part_00139": ("ThumbCap", lambda l: slab("part_00139", "coat_light", "coat_light", step=0.3, top_ch=0.25, lod=l)),
         "part_00140": ("BasePlate", lambda l: slab("part_00140", "bare_metal", "bare_metal", lod=l)), "part_00141": ("Panel", lambda l: slab("part_00141", "coat_dark", "coat_dark", step=0.5, top_ch=0.2, lod=l)),
         "part_00142": ("HandleHead", handle_head), "part_00143": ("SwitchStrip", lambda l: slab("part_00143", "coat_light", "coat_light", step=0.6, lod=l)),
         "part_00077": ("InsertCentre", lambda l: slab("part_00077", "coat_mid", "coat_mid", step=0.0, seam=95.1, keep_top_ch=True, lod=l)),
         "part_00089": ("InsertLeft", lambda l: slab("part_00089", "coat_mid", "coat_mid", step=0.0, seam=104.6, keep_top_ch=True, lod=l)),
         "part_00100": ("InsertRight", lambda l: slab("part_00100", "coat_mid", "coat_mid", step=0.0, seam=104.6, keep_top_ch=True, lod=l))}
for pid in ("part_00090", "part_00091", "part_00092", "part_00093", "part_00101", "part_00102", "part_00103", "part_00104"): BUILD[pid] = ("Key", lambda l, pid=pid: key(pid, l))
SMOOTH = 35
MAT = bpy.data.materials.new("MI_K01_EquipB"); MAT.use_nodes = True; MAT.use_fake_user = True; MAT.use_backface_culling = True   # opaque, one-sided
REP["material"] = {"name": "MI_K01_EquipB", "twoSided": False, "blendMode": "opaque", "backfaceCulling": True, "note": "new candidate material; original shared materials (mat_0017 two-sided etc.) untouched"}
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
        if sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i + 1].co)) for f in comp for i in range(1, len(f.verts) - 1)) < 0:
            for f in comp: f.normal_flip()
            flipped += 1
    return flipped
OBJ = {}
for pid in IDS:
    role, fn = BUILD[pid]; ref = REF[pid]; O = np.array(ref["origin"])
    for lod in range(3):
        m = fn(lod); name = "SM_K01_%s_%s_LOD%d" % (ref["name"], role, lod)
        Wv = np.array(m.V, float); lo_b, hi_b = np.array(ref["boundsMin"]), np.array(ref["boundsMax"])
        if pid in BOXMIN: lo_b = np.array([x if o is None else o for x, o in zip(lo_b, BOXMIN[pid])])   # addendum: boot skirt minimum z
        Wc = np.clip(Wv, lo_b, hi_b); mv = np.abs(Wc - Wv).max(1); moved = mv > 1e-9
        if mv.max() > 0.35: raise RuntimeError("%s needs a %.3f cm trim at %s: fix the design" % (name, mv.max(), np.round(Wv[int(mv.argmax())], 2)))
        Wv = np.where(moved[:, None], Wc, Wv); P = REP["parts"].setdefault(pid, {}); P.update({"role": role})
        P.setdefault("cornerTrim", {})["LOD%d" % lod] = {"vertices": int(moved.sum()), "maxCm": round(float(mv.max()), 4)}
        P.setdefault("maxPolygonNonPlanarityCm", {})["LOD%d" % lod] = round(max([float(np.abs((Wv[f] - Wv[f].mean(0)) @ np.linalg.svd(Wv[f] - Wv[f].mean(0))[2][2]).max()) for f in m.F if len(f) > 3] or [0.0]), 6)
        me = bpy.data.meshes.new(name); me.from_pydata([((w[0] - O[0]) / 100.0, -(w[1] - O[1]) / 100.0, (w[2] - O[2]) / 100.0) for w in Wv], [], m.F); me.update(); me.materials.append(MAT)   # relative in float64, one float32 rounding (as the pivot control)
        me.attributes.new("zone", 'INT', 'FACE').data.foreach_set("value", m.Z); me.attributes.new("unseen", 'INT', 'FACE').data.foreach_set("value", m.H)
        bm = bmesh.new(); bm.from_mesh(me); orient_shells(bm); bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.normal_update()
        if orient_shells(bm): raise RuntimeError("%s: shells inward after triangulation" % name)
        bad = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        for e in bm.edges: a = e.calc_face_angle(); e.smooth = a is not None and a < math.radians(SMOOTH)
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me); bm.free(); me.update()
        if bad: raise RuntimeError("%s: %d non-manifold edges" % (name, bad))
        o = bpy.data.objects.new(name, me); o.location = Bv(O); coll("P34_LOD%d" % lod).objects.link(o); OBJ[name] = o
        P.setdefault("lods", {})["LOD%d" % lod] = {"name": name, "triangles": len(me.polygons)}; P["originalTriangles"] = ref["triangles"]
        print("BUILT", name, len(me.polygons), flush=True)
# ---------------------------------------------------------------- UVs (as shell_build.py): LOD0 projection, unseen x0.25, frames cut, P4 at half density, whole atlas B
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
REP["uvLayout"] = {"unseenScale": 0.25, "p4DensityScale": 0.5, "unseenPatches": {}, "ringIslandsSplit": {}}
P4NAMES = {REP["parts"][p]["lods"]["LOD0"]["name"] for p in P4}
for o in L0:
    TRo, LI, _ = tri_data(o); uv = get_uv(o); isl = islands(o); hid = np.zeros(len(LI), int); o.data.attributes["unseen"].data.foreach_get("value", hid); n = 0
    for k in np.unique(isl):
        tt = np.where((isl == k) & (hid == 1))[0]
        if len(tt): lp = np.unique(LI[tt]); c = uv[lp].mean(0); uv[lp] = c + 0.25 * (uv[lp] - c); n += 1
    if o.name in P4NAMES: uv = uv * 0.5                       # quiet coated plates: half the texel density of the control parts
    set_uv(o, uv); REP["uvLayout"]["unseenPatches"][o.name] = n
    isl = islands(o); uv = get_uv(o); m = 0; Fw = (TRo.mean(1) / 100.0 + np.array(o.location)) * 100.0 * [1, -1, 1]; fa, fu = Fw[:, 0], Fw[:, 1]   # world x / y
    for k in np.unique(isl):
        tt = np.where(isl == k)[0]; P = uv[LI[tt]]; bb = P.reshape(-1, 2).max(0) - P.reshape(-1, 2).min(0)
        if tri_area2(P).sum() >= 0.25 * bb[0] * bb[1] or len(tt) < 8: continue
        ca, cu = (fa[tt].max() + fa[tt].min()) / 2, (fu[tt].max() + fu[tt].min()) / 2; ha, hu = (fa[tt].max() - fa[tt].min()) / 2, (fu[tt].max() - fu[tt].min()) / 2
        side = np.where(np.abs(fa[tt] - ca) / max(ha, 1e-6) >= np.abs(fu[tt] - cu) / max(hu, 1e-6), np.where(fa[tt] > ca, 0, 1), np.where(fu[tt] > cu, 2, 3))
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
if allu.min() < 0 or allu.max() > 1: raise RuntimeError("UVs leave atlas B: %s" % REP["uvLayout"]["bounds"])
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
def export(o, path):                                        # identical settings to p1_build.py / shell_build.py
    loc = o.location.copy(); o.location = (0, 0, 0)
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='EDGE', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    o.location = loc
for name, o in OBJ.items(): export(o, os.path.join(OUT, "fbx", name + ".fbx"))
for c in ("P34_LOD1", "P34_LOD2"): coll(c).hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "K01_CockpitEquipment_P34.blend"), compress=True)
REP["totals"] = {"LOD%d" % l: {"P3": sum(REP["parts"][p]["lods"]["LOD%d" % l]["triangles"] for p in P3), "P4": sum(REP["parts"][p]["lods"]["LOD%d" % l]["triangles"] for p in P4)} for l in range(3)}
json.dump(REP, open(os.path.join(OUT, "data", "build-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("P34_BUILD_OK", REP["totals"], flush=True)
