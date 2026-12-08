# ART-UI-01 batch 3 (Claude, 2026-10-29): copy of freight-art-v132/build_signs.py (exact quarter-turn export, MAIN-161 fix) with
# the batch-2 sign wording (copy/sign-copy-b2.csv): English dropped or replaced by Chinese on 23 signs; plates, mounts, pivots,
# materials and the 6 PWR signs / 11 cabin details are unchanged. Inputs are read from the v132 work folder (env UI01_V132),
# never written. Sizing rule for the changed lines, see WORDING below.
# MAIN-132 art (Claude). Background Blender: build the v132 sign assemblies on top of scene-before.blend.
#   SIGN_ServiceHeader   (replaces visible label n01686 / part_01689)   plate + teal/grey lit ink + 2 fasteners
#   SIGN_PWR_L8..R16 x6  (replaces n01653/56/59/63/66/69)                 near-black ink printed on the existing cover
#   SIGN_PilotSeat       (replaces n01201 / part_01177)                   plate + existing white label ink on the seat spine
#   SIGN_CargoHeader_A/B (n01571 / part_01557, runtime "capacity")        plate inside the visible band; B keeps a
#                                                                         display window for the runtime summary line
# Plates are lit (M_PBR, no emission). Ink stays on the label pipeline (M_Label, unlit) with the existing label colour,
# never brighter; the dark PWR ink lowers the old emission. Lettering: HarmonyOS Sans SC Bold/Medium (unmodified outlines). Writes: after-scene .blend (A or B active), one FBX per sign
# (Unreal convention of Tools/convert_meshes.py) and signs.json (geometry + placement facts).
# Usage: blender -b scene-before.blend --python build_signs.py -- <Starship-Unreal-Lab> <out dir> <A|B>
import bpy, bmesh, json, sys, math, os, hashlib
import numpy as np
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
LAB, OUT, VARIANT = a[0], a[1], a[2]
INK = a[3] if len(a) > 3 else "label"    # label (chosen): ink on M_Label, existing colour never raised; lit: M_PBR ink (rejected, too dim)
os.makedirs(OUT + "/fbx", exist_ok=True)
S = json.load(open(LAB + "/SourceData/ship.json", encoding="utf-8"))
parts = {p["id"]: p for p in S["parts"]}
LTEXT = {l["id"]: l["text"] for l in S["labels"]}
scn = bpy.context.scene
# Ship-wide sign font (user decision 2026-10-24): HarmonyOS Sans SC, unmodified files from openharmony/resources
# (LICENSE_Fonts kept beside them). Weight comes from the font files; the glyph outlines are never altered.
V132 = os.environ["UI01_V132"]                                       # freight-art-v132 folder (read only)
FONTDIR = a[4] if len(a) > 4 else V132 + "/staging/fonts/HarmonyOS_Sans_SC"
FONTFILES = {w: FONTDIR + "/HarmonyOS_Sans_SC_%s.ttf" % w.capitalize() for w in ("regular", "medium", "bold")}
FONTS = {w: bpy.data.fonts.load(p, check_existing=True) for w, p in FONTFILES.items()}
def font_metrics(path):
    """unitsPerEm, hhea ascender-descender (Slate line height) and OS/2 cap height, read from the font tables."""
    import struct
    b = open(path, "rb").read(); n = struct.unpack(">H", b[4:6])[0]
    tab = {b[12 + 16 * i:16 + 16 * i].decode("latin1"): struct.unpack(">I", b[20 + 16 * i:24 + 16 * i])[0] for i in range(n)}
    upm = struct.unpack(">H", b[tab["head"] + 18:tab["head"] + 20])[0]
    asc, desc = struct.unpack(">hh", b[tab["hhea"] + 4:tab["hhea"] + 8])
    cap = struct.unpack(">h", b[tab["OS/2"] + 88:tab["OS/2"] + 90])[0]
    return {"unitsPerEm": upm, "lineEm": (asc - desc) / upm, "capPerEm": cap / upm, "descEm": -desc / upm}
FM = {w: font_metrics(p) for w, p in FONTFILES.items()}
C_SIGN = bpy.data.collections.new("Signs_v132"); scn.collection.children.link(C_SIGN)

# ---------------- materials (lit; Unreal: MaterialInstance of /Game/Wayfarer/Materials/M_PBR, Tint = linear base colour) ----------------
RECIPES = {
    "MI_Sign_PlatePetrol":  {"Tint": [0.030, 0.042, 0.047], "Roughness": 0.62, "Metallic": 0.0},
    "MI_Sign_InkTeal":      {"Tint": [0.50, 0.78, 0.78], "Roughness": 0.50, "Metallic": 0.0},
    "MI_Sign_InkAmber":     {"Tint": [0.86, 0.60, 0.26], "Roughness": 0.50, "Metallic": 0.0},
    "MI_Sign_InkWhite":     {"Tint": [0.78, 0.79, 0.75], "Roughness": 0.50, "Metallic": 0.0},
    "MI_Sign_InkCyan":      {"Tint": [0.66, 0.86, 0.90], "Roughness": 0.50, "Metallic": 0.0},
    "MI_Sign_InkGrey":      {"Tint": [0.46, 0.49, 0.48], "Roughness": 0.55, "Metallic": 0.0},
    "MI_Sign_InkGraphite":  {"Tint": [0.020, 0.024, 0.026], "Roughness": 0.60, "Metallic": 0.0},
    "MI_Sign_Fastener":     {"Tint": [0.55, 0.56, 0.56], "Roughness": 0.35, "Metallic": 1.0},
    "MI_Sign_DisplayWindow": {"Tint": [0.010, 0.013, 0.015], "Roughness": 0.22, "Metallic": 0.0},
    "MI_Sign_PlateDeep":    {"Tint": [0.010, 0.014, 0.016], "Roughness": 0.62, "Metallic": 0.0,
                             "note": "PlatePetrol x 1/3, same finish; for plates in a lamp hot spot (SIGN_Home, service-bay caps FILTER / POWER A-B), so the lit plate stays dark"},
}
for r in RECIPES.values():
    t = r["Tint"]; r["luminance"] = round(.2126 * t[0] + .7152 * t[1] + .0722 * t[2], 4)
    r.update({"parent": "/Game/Wayfarer/Materials/M_PBR", "Emission": [0, 0, 0], "opaque": True, "twoSided": False})
LABEL_INK = {   # INK == "label": light inks keep the existing unlit label colour (M_Label, Emission = colour), never raised;
                # the dark PWR ink LOWERS the old emission (0.21-0.28) to near black.
    "MI_Sign_InkTeal": ("part_01689", 1.0), "MI_Sign_InkGrey": ("part_01689", .85),
    "MI_Sign_InkWhite": ("part_01177", 1.0), "MI_Sign_InkAmber": ("part_01557", 1.0), "MI_Sign_InkCyan": ("part_01113", 1.0),
    "MI_Sign_InkGraphite": ("part_01648", (0.020, 0.024, 0.026))}
LCOL = {l["id"]: l["color"] for l in S["labels"]}
MAT = {}
for name, r in RECIPES.items():
    if INK == "label" and name in LABEL_INK:
        lid, k = LABEL_INK[name]; c = LCOL[lid]
        rgb = tuple(k) if isinstance(k, tuple) else (c["r"] * k, c["g"] * k, c["b"] * k)
        k = 1.0 if isinstance(k, tuple) else k
        src = next(m for m in bpy.data.materials if m.name == "label_" + lid)          # same node setup as the labels
        m = src.copy(); m.name = name
        m.node_tree.nodes["Emission"].inputs["Color"].default_value = (*rgb, 1)
        r.update({"parent": "/Game/Wayfarer/Materials/M_Label (unlit)", "Tint": [round(x, 4) for x in rgb], "Emission": [round(x, 4) for x in rgb],
                  "note": ("near-black ink; old PWR label emission 0.21-0.28 is lowered" if name == "MI_Sign_InkGraphite" else
                           "existing label colour of %s x %.2f; emission never above the current value" % (lid, k)),
                  "luminance": round(.2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2], 4)})
        MAT[name] = m; continue
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*r["Tint"], 1); b.inputs["Roughness"].default_value = r["Roughness"]
    b.inputs["Metallic"].default_value = r["Metallic"]; m.use_backface_culling = True; MAT[name] = m

# ---------------- glyphs ----------------
def glyphs(text, weight="bold"):
    cu = bpy.data.curves.new("g", "FONT"); cu.body = text; cu.font = FONTS[weight]; cu.size = 1; cu.align_x = "LEFT"
    cu.resolution_u = 6
    o = bpy.data.objects.new("g", cu); scn.collection.objects.link(o)
    for x in bpy.context.view_layer.objects: x.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target="MESH")
    me = o.data; me.calc_loop_triangles()
    V = np.array([v.co[:2] for v in me.vertices]); F = np.array([t.vertices[:] for t in me.loop_triangles], int)
    bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
    return V, F
# glyph heights per weight in Blender text units: Latin cap ('H') and a full-height Han glyph ('国')
CAPW = {w: float(np.ptp(glyphs("H", w)[0][:, 1])) for w in FONTS}; HANW = {w: float(np.ptp(glyphs("国", w)[0][:, 1])) for w in FONTS}
CAP, HAN = CAPW["regular"], HANW["regular"]
print("V132_FONT", {w: (round(CAPW[w], 4), round(HANW[w], 4)) for w in FONTS}, FM["regular"])

# ---------------- geometry helpers (sign-local: u right, v up, w toward viewer; metres) ----------------
class Part:
    def __init__(self): self.V, self.F, self.M = [], [], []
    def add(self, verts, faces, mat):
        base = len(self.V); self.V += [tuple(v) for v in verts]; self.F += [tuple(int(i) + base for i in f) for f in faces]; self.M += [mat] * len(faces)

def rounded_rect(w, h, r, seg=6):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(seg + 1):
            t = math.radians(a0 + 90 * k / seg); pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts

def plate(P, w, h, t, r, ch, mat, w0=0.0, u0=0.0, v0=0.0):
    """Closed rounded plate: back at w0, front at w0+t, 45-degree chamfer ch on the front edge."""
    outer = rounded_rect(w, h, r); inner = rounded_rect(w - 2 * ch, h - 2 * ch, max(r - ch, .0005)); n = len(outer)
    ring = lambda pts, z: [(u0 + x, v0 + y, z) for x, y in pts]
    V = ring(inner, w0 + t) + ring(outer, w0 + t - ch) + ring(outer, w0) + [(u0, v0, w0 + t), (u0, v0, w0)]
    cf, cb = 3 * n, 3 * n + 1; F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(cf, i, j)]                                                  # front (fan, convex)
        F += [(i, n + i, n + j), (i, n + j, j)]                            # chamfer
        F += [(n + i, 2 * n + i, 2 * n + j), (n + i, 2 * n + j, n + j)]    # side wall
        F += [(cb, 2 * n + j, 2 * n + i)]                                  # back
    P.add(V, F, mat)

def disc(P, u, v, w0, rad, hgt, mat, seg=12):
    V = [(u + rad * math.cos(2 * math.pi * k / seg), v + rad * math.sin(2 * math.pi * k / seg), w0 + hgt) for k in range(seg)]
    V += [(u + rad * math.cos(2 * math.pi * k / seg), v + rad * math.sin(2 * math.pi * k / seg), w0) for k in range(seg)] + [(u, v, w0 + hgt)]
    F = [(2 * seg, k, (k + 1) % seg) for k in range(seg)] + [(k, seg + k, seg + (k + 1) % seg) for k in range(seg)] + [(k, seg + (k + 1) % seg, (k + 1) % seg) for k in range(seg)]
    P.add(V, F, mat)

# ART-UI-01 batch 3: tessellation repair of the glyph fill, not of the glyph shape. Blender's font fill leaves ear slivers where
# an outline has near-collinear points (the v132 FBX carry 13 faces under Codex's 0.01 mm2 micro limit on 5 signs; Unreal's
# degenerate removal drops such faces and opens the outline). Re-lettered signs only (the six PWR signs stay exactly v132):
#  - a sliver whose two edges at the apex are both outline edges is an ear on a near-straight run: delete it; the apex leaves
#    the outline, which moves by the sliver height (recorded per sign);
#  - otherwise flip its longest edge when that edge is shared and the quad is convex (no vertex moves).
MIN_TRI = .02e-6                                     # m2: 0.02 mm2, twice the micro limit
KEEP_V132 = {"SIGN_PWR_L8", "SIGN_PWR_L12", "SIGN_PWR_L16", "SIGN_PWR_R8", "SIGN_PWR_R12", "SIGN_PWR_R16"}
CUR, REPAIR_LOG = [None], {}
def repair_fill(V, F):
    F = [list(map(int, t)) for t in F]; lg = {"removed": 0, "flipped": 0, "maxOutlineShift_mm": 0.0, "unfixed": 0}
    sa = lambda t: (V[t[1]][0] - V[t[0]][0]) * (V[t[2]][1] - V[t[0]][1]) - (V[t[1]][1] - V[t[0]][1]) * (V[t[2]][0] - V[t[0]][0])   # 2 x signed area
    skip = set()
    for _ in range(1000):
        bad = [i for i, t in enumerate(F) if abs(sa(t)) / 2 < MIN_TRI and i not in skip]
        if not bad: break
        em_ = {}
        for j, t in enumerate(F):
            for k in range(3): em_.setdefault(tuple(sorted((t[k], t[(k + 1) % 3]))), []).append(j)
        i = bad[0]; t = F[i]; E = [(t[k], t[(k + 1) % 3]) for k in range(3)]
        ln = [float(np.hypot(*(V[b] - V[a]))) for a, b in E]; L = int(np.argmax(ln))
        bnd = [len(em_[tuple(sorted(e))]) == 1 for e in E]
        if bnd[(L + 1) % 3] and bnd[(L + 2) % 3]:                           # ear on a near-straight outline run
            lg["maxOutlineShift_mm"] = max(lg["maxOutlineShift_mm"], abs(sa(t)) / ln[L] * 1000); del F[i]; lg["removed"] += 1
            skip = {s_ - (s_ > i) for s_ in skip if s_ != i}; continue
        if not bnd[L]:
            j = [x for x in em_[tuple(sorted(E[L]))] if x != i][0]; p, q, a = t[L], t[(L + 1) % 3], t[(L + 2) % 3]
            b = [x for x in F[j] if x not in (p, q)][0]; n1, n2 = [a, p, b], [a, b, q]
            s0 = np.sign(sa(t))
            if np.sign(sa(n1)) == s0 and np.sign(sa(n2)) == s0 and min(abs(sa(n1)), abs(sa(n2))) / 2 >= MIN_TRI:
                F[i], F[j] = n1, n2; lg["flipped"] += 1; continue
        skip.add(i); lg["unfixed"] += 1
    used = sorted({x for t in F for x in t}); remap = {o: k for k, o in enumerate(used)}
    return V[used], np.array([[remap[x] for x in t] for t in F], int), lg

def text(P, s, mat, w, cap=None, han=None, weight="bold", u=0.0, v=0.0, align="CENTER"):
    """One line in HarmonyOS Sans SC <weight>; size by Latin cap height or Han glyph height (metres); the glyph bbox
    is centred on v (visual centring) and centred on / starting at u. Glyph outlines are used as-is (no offset, no
    geometric bolding: the earlier Noto offset/overlap workarounds are retired)."""
    em = cap / CAPW[weight] if cap else han / HANW[weight]               # metres per Blender text unit
    V, F = glyphs(s, weight); V = V * em
    if CUR[0] not in KEEP_V132:
        V, F, lg = repair_fill(V, F); rl = REPAIR_LOG.setdefault(CUR[0], {"removed": 0, "flipped": 0, "maxOutlineShift_mm": 0.0, "unfixed": 0})
        for k_ in ("removed", "flipped", "unfixed"): rl[k_] += lg[k_]
        rl["maxOutlineShift_mm"] = max(rl["maxOutlineShift_mm"], lg["maxOutlineShift_mm"])
    lo, hi = V.min(axis=0), V.max(axis=0)
    du = (u - (lo[0] + hi[0]) / 2) if align == "CENTER" else (u - lo[0])
    dv = v - (lo[1] + hi[1]) / 2
    P.add([(x + du, y + dv, w) for x, y in V], F, mat)
    return {"text": s, "font": "HarmonyOS Sans SC " + weight.capitalize(), "em_mm": round(em * CAPW[weight] / FM[weight]["capPerEm"] * 1000, 1),
            "capHeight_mm": round(em * CAPW[weight] * 1000, 1), "hanHeight_mm": round(em * HANW[weight] * 1000, 1),
            "width_mm": round(float(hi[0] - lo[0]) * 1000, 1), "u_mm": [round(float(lo[0] + du) * 1000, 1), round(float(hi[0] + du) * 1000, 1)],
            "v_mm": [round(float(lo[1] + dv) * 1000, 1), round(float(hi[1] + dv) * 1000, 1)], "ink": mat}

# ---------------- sign definitions ----------------
def frame(front, up=(0, 0, 1)):
    n = Vector(front).normalized(); r = (-n).cross(Vector(up)).normalized(); u = n.cross(r)   # u re-orthogonalised for tilted faces
    return r, u, n
def unity_origin_B(pid):
    m = parts[pid]["matrix"]; return Vector((m[3], m[11], m[7]))

SIGNS = []
def sign(name, label_id, hide, mount_center, front, build, pivot_label=None, notes="", up=(0, 0, 1)):
    CUR[0] = name; P = Part(); meta = build(P)
    r, u, n = frame(front, up)
    M = Matrix(((r.x, u.x, n.x), (r.y, u.y, n.y), (r.z, u.z, n.z)))
    c = Vector(mount_center)
    W = [c + M @ Vector(p) for p in P.V]
    slots = sorted(set(P.M), key=list(RECIPES).index)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in W], [], P.F); me.update()
    for s in slots: me.materials.append(MAT[s])
    me.polygons.foreach_set("material_index", np.array([slots.index(m) for m in P.M], np.int32))
    for poly in me.polygons:
        poly.use_smooth = False
        if "Ink" in slots[poly.material_index] and poly.normal.dot(n) < 0: poly.flip()     # printed ink faces the viewer
    ob = bpy.data.objects.new(name, me); C_SIGN.objects.link(ob)
    piv = unity_origin_B(pivot_label or label_id)
    ob["labelId"] = label_id; ob["hide"] = ",".join(hide)
    SIGNS.append({"name": name, "labelId": label_id, "sourceId": parts[label_id]["sourceId"] or parts[parts[label_id]["parent"]]["sourceId"],
                  "labelPath": parts[label_id]["path"], "hideActors": hide, "pivotLabel": pivot_label or label_id,
                  "pivot_blender": list(piv), "mountCenter_blender": list(c), "front_blender": list(n), "right_blender": list(r),
                  "slots": slots, "triangles": len(P.F), "layout": meta, "notes": notes})
    if name in REPAIR_LOG: SIGNS[-1]["glyphFillRepair"] = REPAIR_LOG[name]
    return ob

# Wording follows signage-copy.md (user 2026-10-24): a sign carries only a name or ID; actions, explanations and live
# numbers live in the HUD prompt / Tab detail panel / terminals.
# WORDING (ART-UI-01 batch 3, user 2026-10-29: Chinese first, English only on equipment codes and the exterior livery):
#  - a line that keeps its Chinese keeps the v132 size formula and ink; only the English part is dropped and the line
#    re-centred, so the Han glyphs (the tallest in the line) keep their height and the line keeps its vertical footprint.
#    Where the English had limited the width (Filter / Power row 23.5-25 mm caps, Habitat 39.6 mm), the same formula now
#    reaches its height cap (27 / 40 mm), equal on all four service-bay caps;
#  - an English-only line becomes Chinese at a Han height that keeps >= 0.6 x glyph height free above and below on the
#    plate (spec section 2) and fits the width, never below the tier minimum (T1 44 mm, T3 25 mm Han);
#  - a second English line (CARTRIDGE, COOLANT PUMP, THERMAL / 02, PILOT / SEAT 01) is dropped; its number joins the
#    first line and the remaining line is centred on the plate;
#  - the two console labels are read from the pilot seat, 1.7 m away at about 28 degrees to the console top: v132's 22 mm caps
#    came to about 6 px (spec: h * 1024 / d, readable from about 10 px), so the Chinese lines take 40 mm Han (about 11 px),
#    which the clear far band still holds (right band 92 mm deep, the line 42 mm). The line sits 10 mm further from the
#    pilot so its near edge stays where v132's was (the instrument housings in front hide that edge first); it grows away
#    from the pilot, 15 mm short of the right band's far edge.
def svc(P):
    plate(P, .86, .16, .006, .008, .0015, "MI_Sign_PlatePetrol", w0=.001)
    for s in (-1, 1): disc(P, s * .40, 0, .007, .006, .0015, "MI_Sign_Fastener")
    return {"plate_mm": [860, 160, 6], "standoff_mm": 1, "lines": [text(P, "04 维修区", "MI_Sign_InkTeal", .0074, cap=.052, weight="bold")]}
sign("SIGN_ServiceHeader", "part_01689", ["text_part_01689"], (0, -7.175, 2.65), (0, 1, 0), svc,
     notes="Mounted on ServiceMesh_1096 (part_01069) front face y=-7.175 (Blender), flat z 2.52-2.78; plate back 1 mm off it. Short wording: second line removed.")

PWR = [("SIGN_PWR_L8", "part_01648", -.43, .85), ("SIGN_PWR_L12", "part_01652", -.43, 1.24), ("SIGN_PWR_L16", "part_01656", -.43, 1.63),
       ("SIGN_PWR_R8", "part_01662", .43, .85), ("SIGN_PWR_R12", "part_01666", .43, 1.24), ("SIGN_PWR_R16", "part_01670", .43, 1.63)]
for nm, lid, x, z in PWR:
    sign(nm, lid, ["text_" + lid], (x, -9.466, z), (0, 1, 0),
         lambda P, lid=lid: {"plate_mm": None, "lines": [text(P, LTEXT[lid], "MI_Sign_InkGraphite", .0004, cap=.046, weight="bold")]},
         notes="Printed ink 0.4 mm proud of the existing breaker cover (ServiceMesh_0282-0288, face y=-9.466); cover screws at +-0.21 m stay clear.")

def pilot(P):
    plate(P, .280, .116, .003, .006, .001, "MI_Sign_PlatePetrol", w0=.0005)
    return {"plate_mm": [280, 116, 3], "standoff_mm": 0.5, "lines": [text(P, "驾驶座 01", "MI_Sign_InkWhite", .0039, han=.032, weight="bold")]}
sign("SIGN_PilotSeat", "part_01177", ["text_part_01177"], (0, 6.8275, 1.2), (0, -1, 0), pilot,
     notes="Mounted on PilotSeatSpine (part_00069 / n00069) face y=6.8275; seat, collision, camera and seat interaction untouched. '[E] 入座' left to the HUD prompt.")

def cargo(P):
    plate(P, .90, .100, .005, .006, .001, "MI_Sign_PlatePetrol", w0=.001)
    for s in (-1, 1): disc(P, s * .42, 0, .006, .005, .0012, "MI_Sign_Fastener")
    return {"plate_mm": [900, 100, 5], "standoff_mm": 1, "lines": [text(P, "03 货舱", "MI_Sign_InkAmber", .0064, cap=.040)]}
sign("SIGN_CargoHeader", "part_01557", ["text_part_01557"], (0, -1.866, 2.577), (0, 1, 0), cargo,
     notes="On the existing Sign_backing (part_02336) front face y=-1.866, inside the band left visible by the lowered ceiling edge "
           "(Ceiling_n00943, underside z=2.55 at y=-1.45). Runtime 'capacity' widget to be hidden by Codex (summary lives in the HUD).")

# ---------------- wave 2 (positions from the player-side face scan probe_w2b.py -> work/w2-visible.json) ----------------
W2V = json.load(open(V132 + "/work/w2-visible.json", encoding="utf-8"))
W2V.update(json.load(open(V132 + "/work/w3-visible.json", encoding="utf-8")))   # wave-3 scan
def lframe(lid):
    d = W2V[lid]; return Vector(d["centre"]), Vector(d["front"]), Vector(d["right"]), Vector(d["up"])
def face_rect(obj, c, n, r, u):
    """Front-most face of a mount object along n: depth (m, relative to c) and its extents in (r, u)."""
    ob = bpy.data.objects[obj]; V = np.array([ob.matrix_world @ v.co for v in ob.data.vertices]); C = np.array(c)
    d = (V - C) @ np.array(n); front = d.max(); sel = V[d >= front - .001]
    pu, pv = (sel - C) @ np.array(r), (sel - C) @ np.array(u)
    return float(front), float(pu.min()), float(pu.max()), float(pv.min()), float(pv.max())
def fit(s, weight, maxw, by="cap"):
    """Largest cap (or Han) height in metres for which the line s fits in maxw metres."""
    V, _ = glyphs(s, weight); w = float(np.ptp(V[:, 0])); return maxw / w * (CAPW[weight] if by == "cap" else HANW[weight])
def backing_lum(obj):
    m = bpy.data.objects[obj].material_slots[0].material; c = m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
RETIRED = {"part_01970": "K01 / 7：原位在生活区书架格内，可见墙面被书本挡住，透视下文字被遮",
           "part_01581": "左侧泵组上方检修模块面板：冷却泵散热片在面板前 12 mm 内盖住左半边，只剩 48 mm 宽，放不下牌；同侧下方面板保留",
           "part_01978": "K01 / 40：原位已被委托终端外壳覆盖，玩家可见面只有终端本体，不宜再贴检修口标",
           "part_01990": "K01 / 120：原位在维修区船壳肩部与泵组之后，玩家看不到"}
for k, lid in (("24", "part_01974"), ("72", "part_01982"), ("104", "part_01986")):
    c, n, r, u = lframe(lid); vis = W2V[lid]["visibleFlat"]
    mc = c + r * vis["centreOffset_m"][0] + u * vis["centreOffset_m"][1] + n * (vis["depth_mm"] / 1000)
    # ink by how the face renders in place (Blender preview): the cargo hatches are mid-grey albedo but dimly lit -> light ink;
    # the habitat wall is white -> near-black ink
    ink = {"72": "MI_Sign_InkWhite", "104": "MI_Sign_InkWhite"}.get(k, "MI_Sign_InkWhite" if backing_lum(vis["obj"]) < .45 else "MI_Sign_InkGraphite")
    hu, hv = vis["half"]
    def acc(P, k=k, ink=ink, hu=hu, hv=hv):
        s = min(1.0, (2 * hv - .030) / .070, fit("检修口", "medium", 2 * hu - .040, "han") / .022)   # shrink only on narrow faces
        return {"plate_mm": None, "lines": [text(P, "K01 / " + k, ink, .0004, cap=.030 * s, weight="bold", v=.019 * s),
                                            text(P, "检修口", ink, .0004, han=.022 * s, weight="medium", v=-.021 * s)]}
    sign("SIGN_Access_" + k, lid, ["text_" + lid], tuple(mc), tuple(n), acc,
         notes="Original label sits %d mm behind the current wall cladding; stencil moved onto the visible face %s (%s) at offset %s m, %s ink." %
               (round(W2V[lid]["visibleFlat"]["depth_mm"]), vis["obj"], vis["path"], vis["centreOffset_m"], "light" if ink.endswith("White") else "dark"))
FP = [("SIGN_Filter_A", "part_01579", "part_00235", "过滤 A"), ("SIGN_Filter_B", "part_01597", "part_00237", "过滤 B"),
      ("SIGN_Power_A", "part_01623", "part_00248", "供电 A"), ("SIGN_Power_B", "part_01641", "part_00250", "供电 B")]
# User decisions 2026-10-24: signs whose near-black ink stays under the spec's 4.5:1 floor within 3 m (dim spot) take a
# dark plate with the standard light label ink, accepting that they read brighter than their old dark labels; the other
# three service-bay caps follow POWER A so the row looks the same.
LIGHT_EXCEPTION = {"SIGN_Power_A", "SIGN_Power_B", "SIGN_Filter_A", "SIGN_Filter_B", "SIGN_Galley", "SIGN_Thermal"}
LIGHT_WHY = {"SIGN_Power_A": "near-black ink measured 3.4:1", "SIGN_Power_B": "matches POWER A in the service bay",
             "SIGN_Filter_A": "matches POWER A in the service bay", "SIGN_Filter_B": "matches POWER A in the service bay"}
for nm, lid, mount, words in FP:
    c, n, r, u = lframe(lid); depth, u0, u1, v0, v1 = face_rect(mount, c, n, r, u)
    mc = c + r * ((u0 + u1) / 2) + u * ((v0 + v1) / 2) + n * depth; fw, fh = u1 - u0, v1 - v0
    def fp(P, words=words, fw=fw, fh=fh, nm=nm):
        if nm in LIGHT_EXCEPTION:
            # B caps sit in a lamp hot spot (PlatePetrol rendered mid grey, 3.3:1); all four caps use the deep plate so the row matches
            pw, ph = min(.276, fw - .012), min(.075, fh - .012); plate(P, pw, ph, .003, .006, .001, "MI_Sign_PlateDeep", w0=.0005)
            line = text(P, words, "MI_Sign_InkWhite", .0039, cap=min(.030, ph * .36, fit(words, "bold", pw - .030)), weight="bold")
            return {"plate_mm": [round(pw * 1000), round(ph * 1000), 3], "face_mm": [round(fw * 1000), round(fh * 1000)], "lines": [line]}
        line = text(P, words, "MI_Sign_InkGraphite", .0004, cap=min(.030, fh * .36, fit(words, "bold", fw - .030)), weight="bold")
        assert line["width_mm"] / 1000 <= fw - .024, (words, line["width_mm"], fw)
        return {"plate_mm": None, "face_mm": [round(fw * 1000), round(fh * 1000)], "lines": [line]}
    sign(nm, lid, ["text_" + lid], tuple(mc), tuple(n), fp, notes=(
         "Dark plate with light label ink on the white cap %s (user-approved 2026-10-24: brighter than the old dark label; %s)." % (mount, LIGHT_WHY[nm])
         if nm in LIGHT_EXCEPTION else "Near-black ink printed 0.4 mm proud of the white cap %s, centred on its face." % mount))
CT = [("SIGN_Cartridge_L2", "part_01599", "part_00236"),
      ("SIGN_Cartridge_R1", "part_01625", "part_00247"), ("SIGN_Cartridge_R2", "part_01643", "part_00249")]
for nm, lid, mount in CT:
    c, n, r, u = lframe(lid); depth, u0, u1, v0, v1 = face_rect(mount, c, n, r, u)
    # keep 8 mm clear of anything touching the panel face (pipe clamps): project it onto the face, pick the largest clear rectangle
    obs = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name == mount or not o.users_collection or o.users_collection[0].name != "Ship": continue
        V = np.array([o.matrix_world @ v.co for v in o.data.vertices]); d = (V - np.array(c)) @ np.array(n)
        V = V[(d > depth + .0002) & (d < depth + .012)]          # only geometry a 3.5 mm plate could touch
        if len(V):
            pu, pv = (V - np.array(c)) @ np.array(r), (V - np.array(c)) @ np.array(u)
            if pu.max() > u0 and pu.min() < u1 and pv.max() > v0 and pv.min() < v1: obs.append((pu.min() - .008, pu.max() + .008, pv.min() - .008, pv.max() + .008))
    best = None
    for cw in np.arange(min(.120, (u1 - u0) - .016), .07, -.005):
        for chh in np.arange(min(.080, (v1 - v0) - .016), .05, -.005):
            for cu in np.arange(u0 + .008 + cw / 2, u1 - .008 - cw / 2 + 1e-9, .005):
                for cv in np.arange(v0 + .008 + chh / 2, v1 - .008 - chh / 2 + 1e-9, .005):
                    if any(not (cu + cw / 2 < a or cu - cw / 2 > b or cv + chh / 2 < e or cv - chh / 2 > g) for a, b, e, g in obs): continue
                    sc = cw * chh - .02 * (abs(cu - (u0 + u1) / 2) + abs(cv - (v0 + v1) / 2))
                    if best is None or sc > best[0]: best = (sc, cw, chh, cu, cv)
    assert best, "no clear plate area on " + mount
    _, pw, ph, pcu, pcv = best
    mc = c + r * pcu + u * pcv + n * depth
    def ct(P, pw=pw, ph=ph):
        plate(P, pw, ph, .003, .004, .0008, "MI_Sign_PlatePetrol", w0=.0005)
        han = min(.026, ph * .36, fit("检修模块", "bold", pw - .030, "han"))     # one centred line (CARTRIDGE dropped); 15 mm sides
        l1 = text(P, "检修模块", "MI_Sign_InkWhite", .0039, han=han, weight="bold")
        assert l1["width_mm"] / 1000 <= pw - .029
        return {"plate_mm": [round(pw * 1000), round(ph * 1000), 3], "standoff_mm": 0.5, "lines": [l1]}
    sign(nm, lid, ["text_" + lid], tuple(mc), tuple(n), ct, notes="Dark plate on the grey cartridge panel %s, sized to its face with 8 mm margins." % mount)
c, n, r, u = lframe("part_01113")
def airlock(P):
    plate(P, .92, .116, .003, .006, .001, "MI_Sign_PlatePetrol", w0=.001)
    return {"plate_mm": [920, 116, 3], "standoff_mm": 1, "lines": [text(P, "01 气闸", "MI_Sign_InkCyan", .0044, han=.051, weight="bold")]}
sign("SIGN_Airlock", "part_01113", ["text_part_01113"], tuple(c + n * -.0078), tuple(n), airlock,
     notes="Exterior marking on the airlock collar band (part_01138 Finish_blue_dark), flat +-0.06 m vertically; plate fits inside the band.")
c, n, r, u = lframe("part_01383")
def flight(P):
    plate(P, .66, .13, .005, .008, .0012, "MI_Sign_PlatePetrol", w0=.001)
    for s in (-1, 1): disc(P, s * .30, 0, .006, .005, .0012, "MI_Sign_Fastener")
    return {"plate_mm": [660, 130, 5], "standoff_mm": 1, "lines": [text(P, "01 驾驶舱", "MI_Sign_InkWhite", .0064, cap=.040, weight="bold")]}
sign("SIGN_FlightDoor", "part_01383", ["text_part_01383"], tuple(c + n * -.008), tuple(n), flight,
     notes="On the cockpit door pocket (part_01003 HabitatMesh_1030) beside the cockpit door; short wording '01 驾驶舱 / FLIGHT'.")

# ---------------- wave 3 (user 2026-10-24: remaining floating / light-on-light / undersized labels) ----------------
RETIRED.update({
    "part_01087": "01 / FLIGHT：在降顶上方的吊顶空腔里，看不见；驾驶舱门旁已有 SIGN_FlightDoor",
    "part_01223": "驾驶舱 / FLIGHT：悬空在驾驶舱里、正面朝向挡风玻璃，只能从舱外看到；与驾驶舱门旁的牌重复",
    "part_01372": "水 / 空气：在生命保障终端屏幕后 95 mm，被挡住；终端标题已写“生命保障 AIR & WATER”",
    "part_02566": "◆ 生活区 · 委托终端：悬空导向字，背后无表面；站位最多看到 6/9（probe_viewpoint.py）；委托终端有自己的标题，导航交给 HUD 导览（M）",
    "part_02594": "生活区 · 生命保障：悬空在生命保障终端上方 24 cm，站位最多看到 7/9；与终端标题重复",
    "part_02608": "气闸 · 备件柜：悬空在备件终端上方 24 cm，任何站位都看不到；与终端标题重复",
    "part_02650": "床铺 · 值班日志：悬空在值班日志终端上方 24 cm，与终端标题重复"})
KEPT = {"part_01660": "DC / 24 ⏎ ISOLATION：在配电板下方的深色槽内（底 0.13），浅字深底；审计的“悬空 80 mm”量到的是槽底，属误报（预览见 v132-13）",
        "part_01674": "同上（右侧）",
        "part_02716": "P-01 货位牌：浅字（0.81）在深灰货位牌（0.33）上，预览中清楚可读（见 v132-13）；审计判“浅底”偏严",
        "part_02774": "P-02 货位牌：同上", "part_02886": "P-03 货位牌：同上"}
def plate_(P, pw, ph, mat="MI_Sign_PlatePetrol"): plate(P, pw, ph, .003, .006, .001, mat, w0=.0005)
def on_face(name, lid, words, inks, sizes, plate_wh=None, notes="", plate_mat="MI_Sign_PlatePetrol", centre=None):
    """New sign on the visible face behind a wave-3 label. words = lines; inks and sizes per line, sizes as
    ("cap" | "han", metres); plate_wh = (w, h) for a dark plate, None for printed ink. Face, centre and depth come
    from the player-side scan (probe_w2b.py -> work/w3-visible.json); lines shrink to fit the face. centre = (right, up)
    offset from the label centre overrides the scan's centre on the same face (same depth)."""
    c, n, r, u = lframe(lid); vis = W2V[lid]["visibleFlat"]
    co = centre or vis["centreOffset_m"]
    mc = c + r * co[0] + u * co[1] + n * (vis["depth_mm"] / 1000)
    hu, hv = vis["half"]
    pw, ph = (min(plate_wh[0], 2 * hu - .012), min(plate_wh[1], 2 * hv - .012)) if plate_wh else (2 * hu, 2 * hv)
    def b(P):
        w = .0004
        if plate_wh: plate_(P, pw, ph, plate_mat); w = .0039
        k = len(words); pitch = (sizes[0][1] + sizes[-1][1]) * .75 if k > 1 else 0
        lines = []
        for i, (s, ink, (kind, size)) in enumerate(zip(words, inks, sizes)):
            weight = "bold" if i == 0 else "medium"; size = min(size, fit(s, weight, pw - .03, kind))
            lines.append(text(P, s, ink, w, weight=weight, v=(pitch / 2 - i * pitch) if k > 1 else 0, **{kind: size}))
        return {"plate_mm": [round(pw * 1000), round(ph * 1000), 3] if plate_wh else None, "lines": lines}
    sign(name, lid, ["text_" + lid], tuple(mc), tuple(n), b, notes=notes or "On %s (%s), from the player-side face scan." % (vis["obj"], vis["path"]))
G, Wt = "MI_Sign_InkGraphite", "MI_Sign_InkWhite"
# HOME and PERSONAL: the plaque and drawer front render light grey (measured 1.25 / 1.31:1 before, 1.30 / 1.36:1 with
# light ink alone), so both get a dark plate with the original light label colour, as the audit recommends. HOME sits
# in the hot spot of the bunk lamp: a PlatePetrol plate there rendered mid grey (3.3:1), so it uses the deeper plate.
on_face("SIGN_Home", "part_01313", ["母港", "轨道 07"], [Wt, Wt], [("han", .030), ("han", .030)], plate_wh=(.24, .12), plate_mat="MI_Sign_PlateDeep",
        notes="Deep plate on the existing plaque HabitatMesh_0175 (renders light grey, lamp hot spot); Han 30 mm (was HOME / ORBIT 07, caps 30 mm).")
on_face("SIGN_Galley", "part_01350", ["厨房 01"], [Wt], [("han", .032)], plate_wh=(.30, .075),
        notes="Original label floated 20 mm off a 45-degree hood; dark plate on the vertical face above it, light label ink (user-approved 2026-10-24; near-black ink measured 3.3:1).")
on_face("SIGN_Thermal", "part_01732", ["冷链机组 02"], [Wt], [("han", .040)], plate_wh=(.30, .13),
        notes="Dark plate on the white cold unit CargoMesh_0298, light label ink (user-approved 2026-10-24; near-black ink measured 3.5:1).")
# ART-REQ-004 (Codex MAIN-142): under the drawer pull the plate sat in the pull's shadow band (the pull stands 64 mm off
# the front, so from a 1.65 m eye at 1.0 m it hides the face 0.27-0.30 m high: 73.9 % of the glyphs visible). Same face,
# same plate and 28 mm caps, moved above the pull: centre z 0.438, 19 mm clear of the pull top (0.386) and of the drawer
# top edge (0.49), y 1.55-1.89 between the corner fasteners. Viewed from above, nothing stands between eye and plate.
on_face("SIGN_Personal", "part_01423", ["个人柜 01"], [Wt], [("han", .028)], plate_wh=(.34, .066), centre=(0.0, -.042),
        notes="Original label floated 32 mm off the bunk drawer; dark plate on the drawer front (renders light grey), above the drawer pull (ART-REQ-004).")
on_face("SIGN_HabitatHeader", "part_01381", ["02 生活区"], [Wt], [("cap", .040)], plate_wh=(.56, .15),
        notes="Original header floated 70 mm off the wall; plate on Wall_n00007_panel_upper. Short wording drops the second line (rest / REST).")
# The pump plinth face (ServiceMesh_0295) is planar but leans back ~5.2 degrees: depth -65.0 / -72.3 / -79.5 mm at
# v = -0.08 / 0 / +0.08 m (probe_ray_stack.py). The plate lies on that plane.
c, n, r, u = lframe("part_01724"); slope = (79.5 - 65.0) / 1000 / .16
mc = c + n * -.0723; ntilt = (n + u * slope).normalized()
def pump(P):
    pw, ph = .30, .11; plate_(P, pw, ph)
    han = min(.036, fit("C-02 冷却泵", "bold", pw - .03, "han"))                # one centred line (COOLANT PUMP dropped)
    return {"plate_mm": [round(pw * 1000), round(ph * 1000), 3], "lines": [text(P, "C-02 冷却泵", Wt, .0039, han=han, weight="bold")]}
sign("SIGN_CoolantPump", "part_01724", ["text_part_01724"], tuple(mc), tuple(ntilt), pump,
     notes="Original label floated 70 mm off the pump plinth ServiceMesh_0295; dark plate on the plinth face, which leans back 5.2 degrees.")
# Console tops (ConsoleInsertRight / Left, dark petrol, z 1.0695): the strip in front of the instrument housings is only
# 15 mm deep (probe_console_fine.py), so the text goes on the clear far band (probe_console_band.py: right y 7.976-8.068,
# left y 8.026-8.206 over x 1.02-1.58), which the seated pilot sees past the housings (left: y 8.14 keeps the line of
# sight clear of the raised CockpitMesh_0160, top z 1.29; probe_console.py). Light ink = original label colour.
for nm, lid, x, y, words in (("SIGN_ConsoleManeuver", "part_01249", 1.30, 8.022, "机动 / 辅助"), ("SIGN_ConsoleComms", "part_01251", -1.30, 8.140, "通信 / 系统")):
    sign(nm, lid, ["text_" + lid], (x, y, 1.0695), (0, 0, 1),
         lambda P, words=words: {"plate_mm": None, "lines": [text(P, words, Wt, .0004, han=min(.040, fit(words, "bold", .48, "han")), weight="bold", v=.010)]},
         up=(0, 1, 0), notes="Flat console label: original floated 35 mm above and 50 mm in front of the console lip; printed on the clear far band of the console top (z 1.0695), clear of the housings and keys.")

# ---------------- cabin detail fixes (user 2026-10-24 "继续检查舱内布设，完善细节"; findings: cabin-detail-review.md) ----------------
# New visible-only meshes (NoCollision, like the signs) that close gaps found by probe_detail*.py / probe_pipe*.py.
# Nothing existing is moved: the spare canister is a runtime 'spare' item (visibility only), the pipes and the shelf
# keep their transforms. Built in scene coordinates; each detail reuses the existing material of the part it extends.
C_DET = bpy.data.collections.new("Details_v132"); scn.collection.children.link(C_DET)
SM = {m["id"]: m for m in S["materials"]}
for slot, pid, mid in (("MI_Detail_ShelfDark", "part_02652", "mat_0250"), ("MI_Detail_PipeTan", "part_01601", "mat_0012"),
                       ("MI_Detail_CargoPipe", "part_01454", "mat_0134"), ("MI_Detail_MetalRail", "part_01409", "mat_0002")):
    t = [round(SM[mid]["color"][k], 4) for k in "rgb"]
    RECIPES[slot] = {"Tint": t, "Roughness": round(SM[mid]["roughness"], 3), "Metallic": round(SM[mid]["metallic"], 3), "parent": "existing " + mid,
                     "Emission": [0, 0, 0], "opaque": True, "twoSided": False, "luminance": round(.2126 * t[0] + .7152 * t[1] + .0722 * t[2], 4),
                     "note": "reuse the existing material instance of ship material %s (%s), the one %s already uses" % (mid, SM[mid]["name"], parts[pid]["path"])}
    m = bpy.data.objects[pid].data.materials[0].copy(); m.name = slot; MAT[slot] = m      # preview: identical shading to the part
DETAILS = []
def d_box(P, lo, hi, mat):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    P.add([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
          [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)
def d_prism_x(P, yz, x0, x1, mat):
    """Closed prism: polygon in (y, z) extruded along x."""
    k = len(yz); V = [(x0, y, z) for y, z in yz] + [(x1, y, z) for y, z in yz]
    P.add(V, [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], mat)
def d_rings(P, rings, mat, cap=True):
    """Closed tube through a list of rings (each a list of points, same count)."""
    k = len(rings[0]); V = [p for r in rings for p in r]
    F = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(len(rings) - 1) for i in range(k)]
    if cap: F += [tuple(range(k))[::-1], tuple(range((len(rings) - 1) * k, len(rings) * k))]
    P.add(V, F, mat)
def d_circle(c, u, v, r, seg): return [tuple(Vector(c) + (Vector(u) * math.cos(2 * math.pi * i / seg) + Vector(v) * math.sin(2 * math.pi * i / seg)) * r) for i in range(seg)]
def d_cyl(P, c, axis, r, h0, h1, mat, seg=32):
    ax = Vector(axis).normalized(); u = ax.orthogonal().normalized(); v = ax.cross(u)
    d_rings(P, [d_circle(Vector(c) + ax * h0, u, v, r, seg), d_circle(Vector(c) + ax * h1, u, v, r, seg)], mat)
def d_annulus_z(P, c, r0, r1, z0, z1, mat, seg=40): d_annulus(P, (c[0], c[1], 0), (0, 0, 1), r0, r1, z0, z1, mat, seg)
def d_annulus(P, c, axis, r0, r1, h0, h1, mat, seg=40):
    ax = Vector(axis).normalized(); u = Vector((1, 0, 0)) if abs(ax.x) < .9 else Vector((0, 1, 0)); u = (u - ax * u.dot(ax)).normalized(); v = ax.cross(u)
    b0, b1 = Vector(c) + ax * h0, Vector(c) + ax * h1
    o0, o1 = d_circle(b0, u, v, r1, seg), d_circle(b1, u, v, r1, seg)
    i0, i1 = d_circle(b0, u, v, r0, seg), d_circle(b1, u, v, r0, seg)
    V = o0 + o1 + i0 + i1; k = seg
    F = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]                                         # outer wall
    F += [(2 * k + i, 3 * k + i, 3 * k + (i + 1) % k, 2 * k + (i + 1) % k) for i in range(k)]                # inner wall
    F += [(k + i, k + (i + 1) % k, 3 * k + (i + 1) % k, 3 * k + i) for i in range(k)]                         # top
    F += [(i, 2 * k + i, 2 * k + (i + 1) % k, (i + 1) % k) for i in range(k)]                                 # bottom
    P.add(V, F, mat)
class DPart(Part):
    def __init__(self): super().__init__(); self.S = []
    def add(self, verts, faces, mat, smooth=None):
        super().add(verts, faces, mat); self.S += smooth if smooth is not None else [False] * len(faces)
def detail(name, build, pivot, fixes, mounts, notes, closes=()):
    P = DPart(); build(P)
    slots = sorted(set(P.M), key=list(RECIPES).index)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in P.V], [], P.F); me.update()
    for s in slots: me.materials.append(MAT[s])
    me.polygons.foreach_set("material_index", np.array([slots.index(m) for m in P.M], np.int32))
    # closed pieces (flanges, rosettes, caps, brackets): recalc outward normals; open-start tubes are wound outward by construction
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); seen = set()
    for f0 in bm.faces:
        if f0.index in seen: continue
        isl, stack = [], [f0]
        while stack:
            f = stack.pop()
            if f.index in seen: continue
            seen.add(f.index); isl.append(f); stack += [g for e in f.edges for g in e.link_faces if g.index not in seen]
        if all(len(e.link_faces) == 2 for f in isl for e in f.edges): bmesh.ops.recalc_face_normals(bm, faces=isl)
    bm.to_mesh(me); bm.free()
    for poly, s in zip(me.polygons, P.S): poly.use_smooth = s
    ob = bpy.data.objects.new(name, me); C_DET.objects.link(ob)
    DETAILS.append({"name": name, "fixes": fixes, "mountParts": mounts, "pivot_blender": list(pivot), "slots": slots, "triangles": sum(len(p.vertices) - 2 for p in me.polygons),
                    "notes": notes, "closesEnds": list(closes)})
# Open tube ends measured by probe_pipe_ends.py / probe_pipe_hood.py (exact welded ring vertices, centre, outward axis, radius).
HOOD = json.load(open(V132 + "/work/pipe-hood.json", encoding="utf-8"))
def tube_from_ring(P, key, path, radii, mat, cap=True):
    """Continue an open tube from its exact ring: ring vertices ordered counter-clockwise about the outward axis, frame
    transported along the path (same angles on every ring, no twist), smooth sides, optional cap at the far end."""
    h = HOOD[key]; c0, ax = Vector(h["centre"]), Vector(h["axisOut"]).normalized(); ring = [Vector(v) for v in h["ringVerts"]]
    u = ring[0] - c0; u = (u - ax * u.dot(ax)).normalized(); w = ax.cross(u)
    ang = sorted(((math.atan2((p - c0).dot(w), (p - c0).dot(u)), p) for p in ring), key=lambda t: t[0]); k = len(ang)
    rings, t_prev = [[tuple(p) for _, p in ang]], ax.copy()
    for (pt, t), rr in zip(path, radii):
        q = t_prev.rotation_difference(t); u, w, t_prev = q @ u, q @ w, t.normalized()
        rings.append([tuple(pt + (u * math.cos(a) + w * math.sin(a)) * rr) for a, _ in ang])
    V = [p for rg in rings for p in rg]
    F = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(len(rings) - 1) for i in range(k)]
    S = [True] * len(F)
    if cap: F.append(tuple(range((len(rings) - 1) * k, len(rings) * k))); S.append(False)
    P.add(V, F, mat, smooth=S)
    return c0, ax, h["radius"]
def dome(c0, ax, r):                                              # rounded end cap path for an open tube end
    return [(c0 + ax * s, ax) for s in (.004, .009, .013, .016)], [r, r * .86, r * .6, r * .3]
def flange(P, W, room, r, mat, bolt_r):
    """Wall flange centred on wall point W, axis pointing into the room, back face 0.5 mm inside the wall; 4 bolts."""
    room = Vector(room).normalized(); d_cyl(P, W, room, r, -.0005, .0115, mat, seg=32)
    u = Vector((1, 0, 0)) if abs(room.x) < .9 else Vector((0, 1, 0)); u = (u - room * u.dot(room)).normalized(); v = room.cross(u)
    for k in range(4):
        a_ = math.pi / 4 + k * math.pi / 2; d_cyl(P, Vector(W) + room * .0115 + (u * math.cos(a_) + v * math.sin(a_)) * bolt_r, room, .004, -.0005, .003, F_, seg=12)
F_ = "MI_Sign_Fastener"
# 1. Spare shelf (MissionFixtures/_MeshInstance3D_82): slab x 2.225-2.875, y -1.675..-1.225, z 0.84-0.96, 23.2 cm in front of the
#    bulkhead (Formed_panel_n010771, face y -1.908), nothing below, no collider. Back filler in the slab's own material
#    bridges the gap (0.5 mm clear of slab and wall faces, no coplanar faces); two steel gusset brackets with wall plates carry it.
SL = {"x": (2.225, 2.875), "back": -1.675, "wall": -1.908, "z": (.84, .96)}
def shelf(P):
    d_box(P, (SL["x"][0] + .0005, SL["wall"] + .0005, SL["z"][0] + .0005), (SL["x"][1] - .0005, SL["back"] - .0005, SL["z"][1] - .0005), "MI_Detail_ShelfDark")
    for xc in (2.32, 2.78):
        d_prism_x(P, [(SL["wall"] + .001, SL["z"][0] - .0015), (SL["wall"] + .001, .56), (-1.385, SL["z"][0] - .0015)], xc - .006, xc + .006, F_)   # gusset
        d_box(P, (xc - .015, SL["wall"] + .0012, SL["z"][0] - .0055), (xc + .015, -1.38, SL["z"][0] - .0005), F_)                                   # top flange
        d_box(P, (xc - .025, SL["wall"] + .0005, .545), (xc + .025, SL["wall"] + .0085, SL["z"][0] - .0065), F_)                                    # wall plate
        for zb in (.575, .80): d_cyl(P, (xc, SL["wall"] + .0085, zb), (0, 1, 0), .006, -.0005, .003, F_, seg=16)                                    # bolt heads
detail("DETAIL_SpareShelfSupport", shelf, (2.55, -1.45, .84), "MissionFixtures/_MeshInstance3D_82 floats 23.2 cm in front of the bulkhead with no support",
       ["part_02652", "part_02303"], "Back filler (slab material) + 2 steel gusset brackets with wall plates; visible only, NoCollision, the slab is not moved.")
# 2. Spare cartridge (MissionFixtures/_MeshInstance3D_81, runtime role 'spare', visibility only): r 0.1256 m at (2.55, -1.4556),
#    bottom z 1.01 = 5 cm above the slab top 0.96. Steel cup: base 0.9605-1.0095, lip r 0.1295-0.145 up to 1.045. Stays as an
#    empty holder once the cartridge is issued.
def cradle(P):
    d_cyl(P, (2.55, -1.4556, 0), (0, 0, 1), .145, .9605, 1.0095, F_, seg=40)
    d_annulus_z(P, (2.55, -1.4556), .1295, .145, 1.0094, 1.045, F_)
detail("DETAIL_SpareCradle", cradle, (2.55, -1.4556, .9605), "Spare cartridge _MeshInstance3D_81 hovers 5 cm above the shelf",
       ["part_02652", "part_02651"], "Steel cup between slab top and cartridge bottom (0.5 mm clear of both); the runtime spare item keeps its transform.")
# 3. Four tan service-bay pipes (HabitatMesh_1610/1611/1650/1651): the lower leg ends open (r 0.035, 20-vertex ring) at x -/+1.90,
#    z 2.05, tilted 14 degrees inward (axis -/+0.2425, 0, -0.9701), 2.03 m above the floor. Continue from the exact ring: 1 cm straight,
#    90-degree bend (radius 0.08) toward the nearest wall (back pipes y -9.48 -> back wall face y -9.70; front pipes y -7.75 -> bay
#    bulkhead face y -7.39), straight run into a wall flange (r 0.065). Replaces the first, misaligned elbows of 15:48.
def elbow(key, wall_dir, wall_y):
    def b(P):
        h = HOOD[key]; c0, d0 = Vector(h["centre"]), Vector(h["axisOut"]).normalized(); d1 = Vector(wall_dir); Rb = .08
        p0 = c0 + d0 * .01; C = p0 + d1 * Rb
        arc = [(C - d1 * Rb * math.cos(th) + d0 * Rb * math.sin(th), d1 * math.sin(th) + d0 * math.cos(th)) for th in [math.pi / 2 * i / 12 for i in range(1, 13)]]
        p1 = arc[-1][0]; W = Vector((p1.x, wall_y, p1.z)); end = W - d1 * .004
        path = [(p0, d0)] + arc + [(end, d1)]
        tube_from_ring(P, key, path, [h["radius"]] * len(path), "MI_Detail_PipeTan", cap=True)
        flange(P, W, -d1, .065, "MI_Detail_PipeTan", .05)
        b.pivot = W
    return b
for nm, key, wd, wy in (("DETAIL_PipeElbow_BL", "part_01601:1", (0, -1, 0), -9.70), ("DETAIL_PipeElbow_BR", "part_01645:1", (0, -1, 0), -9.70),
                        ("DETAIL_PipeElbow_FL", "part_01600:1", (0, 1, 0), -7.39), ("DETAIL_PipeElbow_FR", "part_01644:1", (0, 1, 0), -7.39)):
    bf = elbow(key, wd, wy); obj = key.split(":")[0]; wall = HOOD[key]["rays"]["-y" if wd[1] < 0 else "+y"]["obj"]
    P0 = DPart(); bf(P0)
    detail(nm, bf, tuple(bf.pivot), "%s lower end hangs open 2.03 m above the floor" % parts[obj]["path"], [obj, wall],
           "Continues the exact end ring (same 20 vertices, r 0.035, tilted axis): 1 cm + 90-degree bend + run + wall flange; the pipe is not moved.", closes=[key])
# 4. Cargo ceiling runs (HabitatMesh_1469/1486 left, 1532/1549 right, teal mat_0134): open ends at y -2.35 (r 0.035, axis +y), the cargo
#    bulkhead face 25.6 cm ahead at y -2.092. Straight continuation from the exact ring into a flange (r 0.06) on the bulkhead.
def cargo_ext(keys):
    def b(P):
        for key in keys:
            h = HOOD[key]; c0, ax = Vector(h["centre"]), Vector(h["axisOut"]).normalized(); fy = h["rays"]["axis"]["at"][1]
            W = Vector((c0.x, fy, c0.z)); tube_from_ring(P, key, [(W - ax * .004, ax)], [h["radius"]], "MI_Detail_CargoPipe", cap=True)
            flange(P, W, -ax, .06, "MI_Detail_CargoPipe", .047)
    return b
for nm, keys in (("DETAIL_CargoPipeExt_L", ["part_01454:0", "part_01471:0"]), ("DETAIL_CargoPipeExt_R", ["part_01517:0", "part_01534:0"])):
    h0 = HOOD[keys[0]]
    detail(nm, cargo_ext(keys), (h0["centre"][0], h0["rays"]["axis"]["at"][1], (h0["centre"][2] + HOOD[keys[1]]["centre"][2]) / 2),
           "%s and %s stop 25.6 cm short of the cargo bulkhead" % tuple(parts[k.split(":")[0]]["path"] for k in keys),
           [k.split(":")[0] for k in keys] + sorted({HOOD[k]["rays"]["axis"]["obj"] for k in keys}),
           "Straight continuation of both runs from their exact end rings into bulkhead flanges; the pipes are not moved.", closes=keys)
# 5. Galley bar HabitatMesh_1425 (mat_0002, r 0.018): cabinet end 6.9 cm short of the cabinet's lower bevel (normal 0.838, 0, -0.545);
#    room end open. Extend into the cabinet (deep enough for the slanted face) with a rosette on the bevel; dome cap on the room end.
def galley_bar(P):
    k0, k1 = "part_01409:0", "part_01409:1"; h = HOOD[k0]; c0, ax = Vector(h["centre"]), Vector(h["axisOut"]).normalized()
    hit = Vector(h["rays"]["axis"]["at"]); n = Vector(h["rays"]["axis"]["normal"]).normalized(); L = (hit - c0).dot(ax) + h["radius"] * .7
    tube_from_ring(P, k0, [(c0 + ax * L, ax)], [h["radius"]], "MI_Detail_MetalRail", cap=True)
    d_cyl(P, hit, n, .026, -.0005, .005, "MI_Detail_MetalRail", seg=24)
    h1 = HOOD[k1]; c1, a1 = Vector(h1["centre"]), Vector(h1["axisOut"]).normalized(); path, radii = dome(c1, a1, h1["radius"])
    tube_from_ring(P, k1, path, radii, "MI_Detail_MetalRail", cap=True)
detail("DETAIL_GalleyBarMount", galley_bar, tuple(HOOD["part_01409:0"]["rays"]["axis"]["at"]), "Kestrel/HabitatMesh_1425 floats 6.9 cm off the galley cabinet, room end open",
       ["part_01409", HOOD["part_01409:0"]["rays"]["axis"]["obj"]], "Extension into the cabinet bevel + rosette, dome cap on the room end; the bar is not moved.", closes=["part_01409:0", "part_01409:1"])
# 6. Galley rail HabitatMesh_1368 (mat_0002, r 0.013): both legs stop 3.8 cm above the counter top (z 1.080). Extend 4 mm into it, foot rosettes.
def rail_feet(P):
    for key in ("part_01348:0", "part_01348:1"):
        h = HOOD[key]; c0, ax = Vector(h["centre"]), Vector(h["axisOut"]).normalized(); top = Vector(h["rays"]["axis"]["at"])
        tube_from_ring(P, key, [(Vector((c0.x, c0.y, top.z - .004)), ax)], [h["radius"]], "MI_Detail_MetalRail", cap=True)
        d_cyl(P, Vector((c0.x, c0.y, top.z)), (0, 0, 1), .018, -.0005, .005, "MI_Detail_MetalRail", seg=24)
detail("DETAIL_GalleyRailFeet", rail_feet, (HOOD["part_01348:0"]["centre"][0], (HOOD["part_01348:0"]["centre"][1] + HOOD["part_01348:1"]["centre"][1]) / 2, 1.08),
       "Kestrel/HabitatMesh_1368 legs stop 3.8 cm above the galley counter", ["part_01348", HOOD["part_01348:0"]["rays"]["axis"]["obj"]],
       "Leg extensions 4 mm into the counter + foot rosettes; the rail is not moved.", closes=["part_01348:0", "part_01348:1"])
# 7. Habitat overhead rail HabitatMesh_1336 (mat_0002, r 0.024): the corridor-side end hangs open 17 cm below the ceiling (z 2.55).
#    Dome cap, a collar 8 cm in from the end, a steel hanger rod up to the ceiling and a ceiling rosette.
def rail_hanger(P):
    key = "part_01316:1"; h = HOOD[key]; c0, ax = Vector(h["centre"]), Vector(h["axisOut"]).normalized(); path, radii = dome(c0, ax, h["radius"])
    tube_from_ring(P, key, path, radii, "MI_Detail_MetalRail", cap=True)
    ceil = c0.z + .002 * 0 + h["rays"]["+z"]["dist"]; hp = c0 - ax * .08
    d_annulus(P, hp, ax, h["radius"] + .0003, h["radius"] + .005, -.01, .01, "MI_Detail_MetalRail", seg=24)
    d_cyl(P, Vector((hp.x, hp.y, 0)), (0, 0, 1), .007, c0.z + h["radius"] * .75, ceil + .004, F_, seg=16)
    d_cyl(P, Vector((hp.x, hp.y, ceil)), (0, 0, -1), .022, -.0005, .005, "MI_Detail_MetalRail", seg=24)
detail("DETAIL_HabRailHanger", rail_hanger, tuple(HOOD["part_01316:1"]["centre"]), "Kestrel/HabitatMesh_1336 end hangs open 17 cm below the ceiling",
       ["part_01316", HOOD["part_01316:1"]["rays"]["+z"]["obj"]], "Dome cap + collar + hanger rod + ceiling rosette; the rail is not moved.", closes=["part_01316:1"])

# ---------------- after-state of the scene (preview only) ----------------
for s in SIGNS:
    for h in s["hideActors"]:
        o = bpy.data.objects.get(h)
        if o: o.hide_render = True; o.hide_viewport = True
# Terminal-bezel "[ E ] 操作 / USE" lines duplicate the HUD prompt. WayfarerCabinPresentation hides them only while the
# terminal panel is open, so on an idle terminal they still show (Unreal Shipping signage-2 / signage-9): hide all 7 always.
HIDE_PROMPTS = ["part_02562", "part_02576", "part_02590", "part_02604", "part_02618", "part_02632", "part_02646"]
for lid in list(RETIRED) + HIDE_PROMPTS:                                # retired labels and prompts: Codex hides them, no new sign
    o = bpy.data.objects.get("text_" + lid)
    if o: o.hide_render = True; o.hide_viewport = True
WIDGET = None
rt = bpy.data.objects.get("rt_capacity")
if rt: rt.hide_render = True; rt.hide_viewport = True                   # Codex hides the runtime 'capacity' widget
# ---------------- FBX per sign (Tools/convert_meshes.py convention: world orientation baked, pivot = label source origin) ----------------
def RZ(p): return Vector((p[1], -p[0], p[2]))      # this scene (Unity x, z, y) -> converter Blender space (Unity z, -x, y); exact
                                                   # -90 deg about Z (a float32 Matrix.Rotation leaks cos = -4.4e-8: 1-ulp jitter)
B2U = np.array(json.load(open(LAB + "/Automation/Evidence/coordinate-calibration.json"))["blender_to_unreal"])
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
for s in SIGNS + DETAILS:
    src = bpy.data.objects[s["name"]]; piv = Vector(s["pivot_blender"])
    me = src.data.copy(); me.name = s["name"]
    for v in me.vertices: v.co = RZ(v.co - piv)
    tmp = bpy.data.objects.new(s["name"], me); scn.collection.objects.link(tmp)
    src.name = s["name"] + "__placed"; tmp.name = s["name"]
    for x in bpy.context.view_layer.objects: x.select_set(False)
    tmp.select_set(True); bpy.context.view_layer.objects.active = tmp
    path = OUT + "/fbx/" + s["name"] + ".fbx"
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, axis_forward="-Y", axis_up="Z", global_scale=1,
                             apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False,
                             use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=False, add_leaf_bones=False, bake_anim=False, path_mode="AUTO")
    V = np.array([v.co[:] for v in me.vertices]); U = V @ B2U.T
    s.update({"fbx": "fbx/" + s["name"] + ".fbx", "sha256": sha(path), "boundsMinLocal_ue_cm": U.min(axis=0).round(3).tolist(),
              "boundsMaxLocal_ue_cm": U.max(axis=0).round(3).tolist(),
              "pivot_ue_cm": [round(piv.y * 100, 3), round(piv.x * 100, 3), round(piv.z * 100, 3)], "rotation_ue": [0, 0, 0], "scale": [1, 1, 1]})
    bpy.data.objects.remove(tmp, do_unlink=True); src.name = s["name"]
json.dump({"variantInScene": VARIANT, "retired": RETIRED, "kept": KEPT, "hidePrompts": HIDE_PROMPTS, "font": {"family": "HarmonyOS Sans SC", "files": {w: os.path.basename(f) for w, f in FONTFILES.items()}, "metrics": FM, "blenderUnits": {w: [CAPW[w], HANW[w]] for w in FONTS}, "license": "LICENSE_Fonts (Huawei): unmodified files, prominent in-game notice, keep notice+agreement with copies"}, "recipes": RECIPES, "signs": SIGNS, "details": DETAILS, "cargoWidgetB": WIDGET},
          open(OUT + "/signs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/scene-after-" + VARIANT + ".blend", compress=True)
print("V132_SIGNS_OK", len(SIGNS), VARIANT)
