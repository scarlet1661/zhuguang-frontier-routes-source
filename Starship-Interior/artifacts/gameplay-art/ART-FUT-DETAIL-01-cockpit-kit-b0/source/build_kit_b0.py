# ART-FUT-DETAIL-01 cockpit equipment kit, batch 0 sample (Claude): the centre switch panel's static parts, rebuilt at real scale.
# Replaces (visual only, nothing in Unreal is touched): panel strip part_00143, switch bases part_01273/01277/01281, guards part_01275/01276/
# 01279/01280/01283/01284. The three toggle levers part_01274/01278/01282 are moving parts and stay exactly as they are (same mesh, same place).
#   Tray      coated tray with a 0.5 cm pocket, 0.2 cm outer chamfer; bottom kept at the old strip bottom (sits 0.15 cm into the centre insert)
#   FacePlate black anodised plate in the pocket, 1 mm assembly seam all round, top flush with the tray (= old strip top)
#   Screws    four M3 raised countersunk heads that hold the plate (functional, the only fasteners), 0.35 mm proud of the plate
#   Mounts    per switch: keyed washer + hex nut + bushing in bare steel, Ø4.2 cm instead of the Ø6.6 cm disc; top kept at the old top so the
#             lever root stays inside
#   Guards    the old 1.6 cm tapered 12-gon hoops become bent 1.0 cm black-oxide rods on 1.6 cm foot collars: same leg positions, same top
#             height, 1.0 cm bends; the rod sits farther from the lever than before (no new limit on a future lever throw) and the collars
#             sit 0.02 cm into the plate (the old hoops floated 0.15 cm above the strip)
# Everything stays inside the replaced parts' boxes. Three LODs per mesh (screws two). Geometry is built from explicit vertex loops, so the
# meshes are closed by construction. Context (the original cockpit parts around, read from the source FBX) is only for the comparison renders.
# Usage: blender --background --factory-startup --python build_kit_b0.py -- <Starship-Unreal-Lab dir> <fbx_raw dir> <out dir>
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, FBXRAW, OUT = argv[:3]
sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
for d in ("fbx", "blend", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SD = os.path.join(LAB, "SourceData"); MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
PARTS = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}
REP = {"replaced": ["part_00143", "part_01273", "part_01277", "part_01281", "part_01275", "part_01276", "part_01279", "part_01280", "part_01283", "part_01284"],
       "keptMoving": ["part_01274", "part_01278", "part_01282"], "meshes": {}}
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for blk in (bpy.data.meshes, bpy.data.materials): [blk.remove(x) for x in list(blk)]
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 1.0
def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in SC.collection.children: SC.collection.children.link(c)
    return c
def B(x, y, z): return Vector((x / 100.0, -y / 100.0, z / 100.0))          # Unreal cm -> Blender m
# ---------------------------------------------------------------- context: original parts near the cockpit (source FBX, world placed)
def srgb2lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
MATCACHE = {}
def mat_from_manifest(mid):
    if mid in MATCACHE: return MATCACHE[mid]
    m = MATS[mid]; mat = bpy.data.materials.new("SRC_" + mid); mat.use_nodes = True; bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = tuple(srgb2lin(m["color"][k]) for k in "rgb") + (1,)
    bs.inputs["Metallic"].default_value = m["metallic"]; bs.inputs["Roughness"].default_value = m["roughness"]
    em = [m["emission"][k] for k in "rgb"]
    if max(em) > 0: bs.inputs["Emission Color"].default_value = tuple(srgb2lin(x) for x in em) + (1,); bs.inputs["Emission Strength"].default_value = 1.0
    MATCACHE[mid] = mat; return mat
SKIP = ("Kestrel/ExteriorP2", "Kestrel/HullArmor", "Kestrel/Canopy", "Kestrel/CockpitLowerPressureSkin")
ctx = [pid for pid, p in PARTS.items() if p["boundsMax"][0] >= 640 and p["boundsMin"][0] <= 900 and abs(p["boundsMin"][1] + p["boundsMax"][1]) / 2 <= 240
       and p["boundsMax"][2] >= -5 and p["boundsMin"][2] <= 200 and not p["sourcePath"].startswith(SKIP)]
SRCV = {}
for pid in sorted(ctx):
    p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid)
    V = np.array(m["vertices"], float) * [100, -100, 100] + p["origin"]; SRCV[pid] = (V, np.array(m["polygons"], int))
    me = bpy.data.meshes.new("SRC_%s_%s" % (pid, p["name"])); me.from_pydata([tuple(B(*v)) for v in V], [], [tuple(t) for t in m["polygons"]]); me.update()
    for poly in me.polygons: poly.use_smooth = False
    me.materials.append(mat_from_manifest(p["slots"][0]))
    o = bpy.data.objects.new(me.name, me)
    coll("SRC_Replaced" if pid in REP["replaced"] else ("SRC_KeptMoving" if pid in REP["keptMoving"] else "SRC_Context")).objects.link(o)
REP["contextParts"] = len(ctx)
# ---------------------------------------------------------------- kit materials (parameter proposals; no textures)
KITMAT = {"MI_K01_PanelCoat": {"baseColorSRGB": [0.20, 0.22, 0.23], "metallic": 0.0, "roughness": 0.62, "use": "tray: dark slate paint on aluminium"},
          "MI_K01_AnodizedPlate": {"baseColorSRGB": [0.10, 0.11, 0.12], "metallic": 0.0, "roughness": 0.50, "use": "face plate: dark grey anodised aluminium"},
          "MI_K01_BareSteel": {"baseColorSRGB": [0.60, 0.61, 0.62], "metallic": 1.0, "roughness": 0.36, "use": "screws, washers, nuts, bushings: bare steel"},
          "MI_K01_BlackOxideSteel": {"baseColorSRGB": [0.22, 0.22, 0.23], "metallic": 1.0, "roughness": 0.45, "use": "guard hoops and their foot collars: black-oxide steel rod"}}
KM = {}
for nm, p in KITMAT.items():
    mat = bpy.data.materials.new(nm); mat.use_nodes = True; bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = tuple(srgb2lin(c) for c in p["baseColorSRGB"]) + (1,); bs.inputs["Metallic"].default_value = p["metallic"]
    bs.inputs["Roughness"].default_value = p["roughness"]; mat.use_fake_user = True; KM[nm] = mat
REP["materials"] = KITMAT
# ---------------------------------------------------------------- explicit-loop builders (Unreal cm in, Blender m out; closed by construction)
class Mesh:
    def __init__(s): s.V, s.F, s.M = [], [], []
    def v(s, p): s.V.append(B(*p)); return len(s.V) - 1
    def f(s, idx, mat): s.F.append(list(idx)); s.M.append(mat)
def rr_loop(cx, cy, hx, hy, r, seg, z, nx=2, ny=7):          # rounded rectangle, counter-clockwise seen from above in Unreal axes; straight
    pts, corners = [], []                                    # sides split into nx / ny pieces (same counts on every loop of a mesh) so thin
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):     # chamfer bands along the 74 cm sides stay well-shaped
        ccx, ccy = cx + sx * (hx - r), cy + sy * (hy - r)
        corners.append([(ccx + r * math.cos(math.radians(a0 + 90.0 * k / seg)), ccy + r * math.sin(math.radians(a0 + 90.0 * k / seg)), z) for k in range(seg + 1)])
    for i, arc in enumerate(corners):
        pts += arc; nxt = corners[(i + 1) % 4][0]; n = nx if i % 2 == 0 else ny       # after corner 0 / 2 the side runs along x, after 1 / 3 along y
        pts += [tuple(a + (b - a) * k / n for a, b in zip(arc[-1], nxt)) for k in range(1, n)]
    return pts
def stitch(m, A, Bl, mat, flip=False):
    n = len(A)
    for i in range(n):
        q = (A[i], A[(i + 1) % n], Bl[(i + 1) % n], Bl[i]); m.f(q[::-1] if flip else q, mat)
# Unreal axes are left-handed against Blender's after the y flip: a loop that is CCW in Unreal (x, y) is CW in Blender, so caps / walls are
# emitted in the Unreal sense and the whole mesh is reversed once at the end (checked: every face normal points away from the solid).
def finish(m, name, cname, mats, smooth_deg=30):            # edges under smooth_deg are soft (tubes: 50, so an 8-sided rod reads round)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in m.V], [], [f[::-1] for f in m.F]); me.update()
    for nm in mats: me.materials.append(KM[nm])
    for poly, mi in zip(me.polygons, m.M): poly.material_index = mats.index(mi)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.normal_update()
    vol = bm.calc_volume(signed=True); bad = [e for e in bm.edges if len(e.link_faces) != 2]
    for e in bm.edges: a = e.calc_face_angle(); e.smooth = a is not None and a < math.radians(smooth_deg)
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); me.update()
    o = bpy.data.objects.new(name, me); coll(cname).objects.link(o)
    return o, vol, len(bad)
def tray(seg, chamfer, rimch):
    m = Mesh(); cx, cy, hx, hy, r = 803.0, 0.0, 9.0, 37.0, 1.2; z0, z1, ins, dep = 97.35, 99.85, 0.8, 0.5
    L = [rr_loop(cx, cy, hx, hy, r, seg, z0)]
    if chamfer: L += [rr_loop(cx, cy, hx, hy, r, seg, z1 - 0.2), rr_loop(cx, cy, hx - 0.2, hy - 0.2, r - 0.2, seg, z1)]
    else: L += [rr_loop(cx, cy, hx, hy, r, seg, z1)]
    if rimch: L += [rr_loop(cx, cy, hx - ins + 0.05, hy - ins + 0.05, r - ins + 0.05, seg, z1), rr_loop(cx, cy, hx - ins, hy - ins, r - ins, seg, z1 - 0.05)]
    else: L += [rr_loop(cx, cy, hx - ins, hy - ins, r - ins, seg, z1)]
    L += [rr_loop(cx, cy, hx - ins, hy - ins, r - ins, seg, z1 - dep)]
    I = [[m.v(p) for p in lp] for lp in L]
    m.f(I[0][::-1], "MI_K01_PanelCoat")
    for a, b in zip(I, I[1:]): stitch(m, a, b, "MI_K01_PanelCoat")
    m.f(I[-1], "MI_K01_PanelCoat"); return m
def plate(seg, chamfer):
    m = Mesh(); cx, cy, hx, hy, r = 803.0, 0.0, 9.0 - 0.9, 37.0 - 0.9, 0.3; z0, z1 = 99.33, 99.85
    L = [rr_loop(cx, cy, hx, hy, r, seg, z0)]
    L += [rr_loop(cx, cy, hx, hy, r, seg, z1 - 0.05), rr_loop(cx, cy, hx - 0.05, hy - 0.05, r - 0.05, seg, z1)] if chamfer else [rr_loop(cx, cy, hx, hy, r, seg, z1)]
    I = [[m.v(p) for p in lp] for lp in L]; m.f(I[0][::-1], "MI_K01_AnodizedPlate")
    for a, b in zip(I, I[1:]): stitch(m, a, b, "MI_K01_AnodizedPlate")
    m.f(I[-1], "MI_K01_AnodizedPlate"); return m
def lathe(m, c, prof, seg, mat, rot=0.0):                    # closed solid of revolution about a vertical axis; prof from bottom pole to top pole
    rings = []
    for (r, z) in prof[1:-1]:
        rings.append([m.v((c[0] + r * math.cos(rot + 2 * math.pi * k / seg), c[1] + r * math.sin(rot + 2 * math.pi * k / seg), z)) for k in range(seg)])
    b, t = m.v((c[0], c[1], prof[0][1])), m.v((c[0], c[1], prof[-1][1]))
    for k in range(seg): m.f((b, rings[0][(k + 1) % seg], rings[0][k]), mat)
    for a, bb in zip(rings, rings[1:]): stitch(m, a, bb, mat)
    for k in range(seg): m.f((t, rings[-1][k], rings[-1][(k + 1) % seg]), mat)
SCREWS = [(795.8, -35.2), (795.8, 35.2), (810.2, -35.2), (810.2, 35.2)]
def screws(seg):                                            # raised countersunk (oval) M3 heads: Ø0.56 cm at the plate face, 0.035 cm proud
    m = Mesh()
    for c in SCREWS: lathe(m, c, [(0, 99.70), (0.28, 99.70), (0.28, 99.85), (0.24, 99.872), (0.13, 99.882), (0, 99.885)], seg, "MI_K01_BareSteel")
    return m
MOUNT_Y = (-25.0, 0.0, 25.0)
def mounts(seg, chamfer):
    m = Mesh(); af = 3.4; rc = af / math.sqrt(3)
    for y in MOUNT_Y:
        c = (803.0, y)
        lathe(m, c, [(0, 99.83), (2.1, 99.83), (2.1, 99.93), (0, 99.93)], seg, "MI_K01_BareSteel")                                   # keyed washer
        nut = [(0, 99.91), (rc * 0.9, 99.91), (rc, 99.97), (rc, 100.42), (rc * 0.9, 100.48), (0, 100.48)] if chamfer else [(0, 99.91), (rc, 99.91), (rc, 100.48), (0, 100.48)]
        lathe(m, c, nut, 6, "MI_K01_BareSteel", rot=math.radians(30))                                                           # hex nut
        bus = [(0, 100.46), (1.4, 100.46), (1.4, 101.62), (1.32, 101.70), (0, 101.70)] if chamfer else [(0, 100.46), (1.4, 100.46), (1.4, 101.70), (0, 101.70)]
        lathe(m, c, bus, seg, "MI_K01_BareSteel")                                                                               # threaded bushing
    return m
def guard_outline(arcseg):                                  # profile in Unreal (x, z), CCW: foot, pilot-side radius 3.0, back radius 1.0
    x0, x1, zb, zt = 798.2, 808.8, 99.83, 108.11; pts = [(x0, zb), (x1, zb)]
    for k in range(arcseg + 1):
        a = math.radians(90.0 * k / arcseg); pts.append((x1 - 1.0 + 1.0 * math.cos(a), zt - 1.0 + 1.0 * math.sin(a)))
    for k in range(arcseg + 1):
        a = math.radians(90 + 90.0 * k / arcseg); pts.append((x0 + 3.0 + 3.0 * math.cos(a), zt - 3.0 + 3.0 * math.sin(a)))
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) > 1e-6: out.append(p)
    return out if math.dist(out[0], out[-1]) > 1e-6 else out[:-1]
def offset(poly, d):                                        # inward offset of a convex CCW polygon (miter)
    n = len(poly); out = []
    for i in range(n):
        p0, p1, p2 = np.array(poly[i - 1]), np.array(poly[i]), np.array(poly[(i + 1) % n])
        e0, e1 = (p1 - p0) / np.linalg.norm(p1 - p0), (p2 - p1) / np.linalg.norm(p2 - p1)
        n0, n1 = np.array([-e0[1], e0[0]]), np.array([-e1[1], e1[0]]); nb = n0 + n1; nb /= np.linalg.norm(nb)
        out.append(tuple(p1 + nb * d / max(nb @ n0, 0.2)))
    return out
GUARD_Y = (-29.8, -20.2, -4.8, 4.8, 20.2, 29.8)             # centre planes of the six old hoops (their legs stand at x 799.0 / 808.0)
def tube(m, path, r, seg, mat):                             # closed swept tube along a polyline in an x-z plane (constant y); end caps
    n = len(path); rings = []
    for i, p in enumerate(path):
        a, b = np.array(path[max(i - 1, 0)]), np.array(path[min(i + 1, n - 1)]); t = b - a; t /= np.linalg.norm(t)
        nrm = np.cross(t, [0.0, 1.0, 0.0]); nrm /= np.linalg.norm(nrm); bi = np.array([0.0, 1.0, 0.0])
        rings.append([m.v(tuple(np.array(p) + r * (math.cos(2 * math.pi * k / seg) * nrm + math.sin(2 * math.pi * k / seg) * bi))) for k in range(seg)])
    c0, c1 = m.v(tuple(path[0])), m.v(tuple(path[-1]))
    for k in range(seg): m.f((c0, rings[0][k], rings[0][(k + 1) % seg]), mat)
    for a, b in zip(rings, rings[1:]): stitch(m, a, b, mat, flip=True)
    for k in range(seg): m.f((c1, rings[-1][(k + 1) % seg], rings[-1][k]), mat)
ROD_R = 0.5                                                  # 1.0 cm rod
def hoop_path(y, arcseg):                                   # rod centreline: legs at x 799.0 / 808.0 from the plate up, 1.0 cm bends, top at 107.62
    x0, x1, zb, zt, R = 799.0, 808.0, 99.95, 108.12 - ROD_R, 1.0; P = [(x0, y, zb), (x0, y, zt - R)]
    P += [(x0 + R + R * math.cos(math.pi - math.pi / 2 * k / arcseg), y, zt - R + R * math.sin(math.pi - math.pi / 2 * k / arcseg)) for k in range(1, arcseg + 1)]
    P += [(x1 - R + R * math.cos(math.pi / 2 - math.pi / 2 * k / arcseg), y, zt - R + R * math.sin(math.pi / 2 - math.pi / 2 * k / arcseg)) for k in range(0, arcseg + 1)]
    return P + [(x1, y, zb)]
def guards(arcseg, seg, cseg, collar_chamfer=True):         # bent 1.0 cm rod hoops on 1.6 cm foot collars set into the plate
    m = Mesh()
    prof = [(0, 99.83), (0.8, 99.83), (0.8, 100.05), (0.7, 100.15), (0, 100.15)] if collar_chamfer else [(0, 99.83), (0.8, 99.83), (0.8, 100.15), (0, 100.15)]
    for y in GUARD_Y:
        tube(m, hoop_path(y, arcseg), ROD_R, seg, "MI_K01_BlackOxideSteel")
        for x in (799.0, 808.0): lathe(m, (x, y), prof, cseg, "MI_K01_BlackOxideSteel")
    return m
LODS = {"Tray": [lambda: tray(6, True, True), lambda: tray(3, True, False), lambda: tray(2, False, False)],
        "FacePlate": [lambda: plate(4, True), lambda: plate(2, False), lambda: plate(1, False)],
        "Screws": [lambda: screws(12), lambda: screws(6)],
        "Mounts": [lambda: mounts(16, True), lambda: mounts(10, False), lambda: mounts(8, False)],
        "Guards": [lambda: guards(4, 8, 12), lambda: guards(3, 8, 8, False), lambda: guards(2, 4, 6, False)]}
SMOOTH = {"Guards": 50}
MATS_OF = {"Tray": ["MI_K01_PanelCoat"], "FacePlate": ["MI_K01_AnodizedPlate"], "Screws": ["MI_K01_BareSteel"], "Mounts": ["MI_K01_BareSteel"], "Guards": ["MI_K01_BlackOxideSteel"]}
OBJ = {}
for kind, fns in LODS.items():
    for li, fn in enumerate(fns):
        name = "SM_K01_SwitchPanel_%s_LOD%d" % (kind, li); o, vol, bad = finish(fn(), name, "KIT_LOD%d" % li, MATS_OF[kind], SMOOTH.get(kind, 30)); OBJ[name] = o
        REP["meshes"][name] = {"triangles": len(o.data.polygons), "volumeCm3": round(vol * 1e6, 3), "nonManifoldEdges": bad}
        if vol <= 0 or bad: raise RuntimeError("%s: volume %.3g, non-manifold edges %d" % (name, vol, bad))
        print("BUILT", name, len(o.data.polygons), "tris volume cm3 %.3f" % (vol * 1e6), flush=True)
# ---------------------------------------------------------------- UVs: per-mesh smart projection, islands at one texel density, packed
for name, o in OBJ.items():
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    o.data.uv_layers.new(name="UVMap")
    with bpy.context.temp_override(active_object=o, selected_objects=[o], object=o):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(40), island_margin=0.004, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
        bpy.ops.object.mode_set(mode='OBJECT')
    sp = o.data.uv_layers.new(name="SourceProjection")         # convert_meshes.py rule (dominant axis of the face normal, Unity axes)
    for poly in o.data.polygons:
        n = poly.normal; a = (abs(n.y), abs(n.z), abs(n.x)); pair = (2, 1) if a[0] > a[1] and a[0] > a[2] else ((0, 1) if a[2] > a[1] else (0, 2))
        for li in poly.loop_indices:
            p = o.data.vertices[o.data.loops[li].vertex_index].co; u = (-p.y, p.z, p.x); sp.data[li].uv = (u[pair[0]], u[pair[1]])
# ---------------------------------------------------------------- export (convert_meshes.py settings, smoothing EDGE) and save
def export(o, path):
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='EDGE', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
for name, o in OBJ.items(): export(o, os.path.join(OUT, "fbx", name + ".fbx"))
for c in ("KIT_LOD1", "KIT_LOD2"): coll(c).hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "K01_CockpitKit_b0_SwitchPanel.blend"), compress=True)
json.dump(REP, open(os.path.join(OUT, "data", "build-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("BUILD_KIT_OK", len(OBJ), flush=True)
