# ART-OPT-01 cargo surfaces, candidate-p0 (Claude; MAIN382 contract Docs/ArtContracts/ART-OPT-01-cargo-surfaces-main382.json).
# CPU stills of the 1U supplies cases at Codex's F12 hold camera: original MI values vs the candidate PRIVATE MIs of cg_params.json.
# Scene: freight-art-v132 ext5 hold (read-only, never saved) with its Unreal-converted work lights, black world, AgX Medium High Contrast,
#   exposure 0.5 - the scene, camera and grading of the NEED-06 study (n06_still.py).
# Cases: FWayfarerCargo::Plan bay layout (cargo-label-proposal crate-faces.json, as n06_still.py) but with the REAL meshes of
#   SourceData/RuntimeCargo FBX (fbx_raw, float64): prototype-local UE cm = raw x (100, -100, 100) + part origin (asserted against the manifest
#   bounds); scene = (UE y, UE x, UE z) / 100, a proper rotation of the raw frame, so winding and the file's per-corner normals carry over;
#   UVMap -> UV0, SourceProjection -> UV1. Lower level supplies_S1_secured (six straps), upper level and the upper bay supplies_S1_loose;
#   pallets from batch_000; the starboard bay keeps its two equipment_L4_secured cases as context. Comparison arrangement, not a real manifest.
# Materials: every cargo slot is rebuilt from import_ship.py industrial_code (hash value noise, Detail / Fabric on UV1, Family branches and
#   roughness clamps); tints fed raw as linear exactly like install_runtime_cargo.py col(). The shader's uv is (P.x, 1-P.y) of Unreal's V-flipped
#   UV1, i.e. the FBX UV1 as stored; texture lookups use (s*u, -s*v) so Blender (image origin bottom-left) reads the texel Unreal reads (top-left).
# Labels: GP-002 P2 / P3 quads on the CargoLabels163 rev 1 mounts, 0.1 cm proud, delivered atlas + uv-table cells; runtime text is not drawn.
# Masks: role colours by contract scope slot on the supplies_S1 cases (shell cmat_0002 red, rim cmat_0000 green, strap cmat_0004 blue), label
#   white, other case parts yellow, everything else held out; 1 sample, no AA. Mode "mask" renders only the masks (beauty frames untouched).
# Usage: blender -b scene-after-EXT.blend --python cg_render.py -- <Starship-Unreal-Lab> <fbx_raw dir> <params json> <crate-faces.json>
#        <GP-002 staging> <out dir> <probe|full|mask> <variants,comma,list> [samples]
import bpy, sys, os, json, math, time, hashlib
import numpy as np
from mathutils import Vector
# ---- 红隼货舱收紧扣样件 (Claude, 2026-11-21): derived from ART-OPT-01 cg_render.py. Changes: the straps of every secured case use the INSTALLED
# MAIN384 private MID values (cg_params STRAP = Review384 scope); the starboard bay B3 is secured on both levels as in the Review384 F12 capture;
# ONE case (B3, lower level, aisle column, nearest the F12 camera) can swap its six strap boxes for the tensioner sample mesh (GEOM npz, UE cm);
# two cameras: Codex's F12 aisle camera and an oblique view from normal walking distance at the same eye height; variants before / after.
# Usage: blender -b scene-after-EXT.blend --python s6_render.py -- <LAB> <fbx_raw dir> <cg_params.json> <crate-faces.json> <GP-002 staging> <out dir>
#        <geom npz> <probe|full> [samples]
a = sys.argv[sys.argv.index("--") + 1:]
LAB, FBXRAW, PARAMS, FACES, GP, OUT, GEOM, MODE = a[:8]; SAMPLES = int(a[8]) if len(a) > 8 else 32; VLIST = ["before", "after"]
os.makedirs(OUT, exist_ok=True); sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
RC = os.path.join(LAB, "SourceData", "RuntimeCargo"); MANP = os.path.join(RC, "import-manifest.json"); MAN = json.load(open(MANP, encoding="utf-8"))
PARTS = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}
PRM = json.load(open(PARAMS, encoding="utf-8")); D = json.load(open(FACES, encoding="utf-8"))
KP = os.path.join(LAB, "SourceData", "CargoLabels163", "contract.json"); K = json.load(open(KP, encoding="utf-8"))
UVTP = os.path.join(GP, "data", "uv-table.json"); UVT = json.load(open(UVTP, encoding="utf-8")); ATLP = os.path.join(GP, "textures", "T_CargoLabel_Atlas_BC.png")
scn = bpy.context.scene
# ---------------- M_Industrial (import_ship.py industrial_code) ----------------
IMG = {}
def img(rel, cs):
    if rel not in IMG:
        im = bpy.data.images.load(os.path.join(RC, rel)); im.colorspace_settings.name = cs; IMG[rel] = im
    return IMG[rel]
def industrial(name, p, texfiles):
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; N = nt.nodes; L = nt.links; bs = N["Principled BSDF"]
    def put(src, dst):
        if isinstance(src, (int, float)): dst.default_value = src
        else: L.new(src, dst)
    def m(op, x, y=None):
        n = N.new("ShaderNodeMath"); n.operation = op; put(x, n.inputs[0])
        if y is not None: put(y, n.inputs[1])
        return n.outputs[0]
    clamp = lambda x, lo, hi: m("MINIMUM", m("MAXIMUM", x, lo), hi)
    uvn = N.new("ShaderNodeUVMap"); uvn.uv_map = "UV1"; sep = N.new("ShaderNodeSeparateXYZ"); L.new(uvn.outputs["UV"], sep.inputs[0]); U, V = sep.outputs["X"], sep.outputs["Y"]
    def h(x, y): return m("FRACT", m("MULTIPLY", m("SINE", m("ADD", m("MULTIPLY", x, 127.1), m("MULTIPLY", y, 311.7))), 43758.5453))
    def vnoise(s):                                                                  # Noise.n(uv * s): bilinear value noise, smoothstep weights
        x, y = m("MULTIPLY", U, s), m("MULTIPLY", V, s); ix, iy = m("FLOOR", x), m("FLOOR", y); fx, fy = m("SUBTRACT", x, ix), m("SUBTRACT", y, iy)
        sx = m("MULTIPLY", m("MULTIPLY", fx, fx), m("SUBTRACT", 3.0, m("MULTIPLY", fx, 2.0))); sy = m("MULTIPLY", m("MULTIPLY", fy, fy), m("SUBTRACT", 3.0, m("MULTIPLY", fy, 2.0)))
        ix1, iy1 = m("ADD", ix, 1.0), m("ADD", iy, 1.0); a0, a1, b0, b1 = h(ix, iy), h(ix1, iy), h(ix, iy1), h(ix1, iy1)
        l0 = m("ADD", a0, m("MULTIPLY", m("SUBTRACT", a1, a0), sx)); l1 = m("ADD", b0, m("MULTIPLY", m("SUBTRACT", b1, b0), sx))
        return m("ADD", l0, m("MULTIPLY", m("SUBTRACT", l1, l0), sy))
    def red(rel, cs, su, sv):                                                       # Texture2DSample(tex, uv * (su, sv)).r
        cmb = N.new("ShaderNodeCombineXYZ"); L.new(m("MULTIPLY", U, su), cmb.inputs["X"]); L.new(m("MULTIPLY", V, -sv), cmb.inputs["Y"])
        t = N.new("ShaderNodeTexImage"); t.image = img(rel, cs); t.interpolation = "Linear"; t.extension = "REPEAT"; L.new(cmb.outputs[0], t.inputs["Vector"])
        s = N.new("ShaderNodeSeparateColor"); L.new(t.outputs["Color"], s.inputs[0]); return s.outputs[0]
    micro = red(texfiles["_Detail"], "Non-Color", 2.1, 2.1); broad = vnoise(3.2)
    rough = clamp(m("ADD", p["Roughness"], m("MULTIPLY", m("SUBTRACT", micro, 0.5), p["Variation"])), 0.18, 0.98)
    fac = m("ADD", 1 - p["Broad"] * 0.5, m("MULTIPLY", broad, p["Broad"])); F = p["Family"]
    if F < 0.5:
        if p["Stain"] > 0:
            mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.clamp = True; L.new(vnoise(9.0), mr.inputs["Value"])
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.56, 0.83; fac = m("MULTIPLY", fac, m("SUBTRACT", 1.0, m("MULTIPLY", mr.outputs[0], p["Stain"])))
        rough = clamp(m("ADD", rough, m("MULTIPLY", m("SUBTRACT", 0.5, broad), 0.06)), 0.33, 0.82)
    elif F < 1.5:
        grain = red(texfiles["_Detail"], "Non-Color", 0.45, 15.0); fac = m("MULTIPLY", fac, m("ADD", 0.94, m("MULTIPLY", grain, 0.12)))
        rough = clamp(m("ADD", m("ADD", p["Roughness"], m("MULTIPLY", m("SUBTRACT", grain, 0.5), 0.23)), m("MULTIPLY", m("SUBTRACT", micro, 0.5), 0.1)), 0.35, 0.65)
    elif F < 2.5:
        if p["Patterned"] > 0.5: raise ValueError("Patterned fabric is not used by these slots")
        weave = red(texfiles["_Fabric"], "Non-Color", 2.4, 2.4); fac = m("MULTIPLY", fac, m("ADD", 0.85, m("MULTIPLY", weave, 0.24)))
        rough = m("ADD", 0.88, m("MULTIPLY", weave, 0.1))
    elif F < 3.5: raise ValueError("Family 3 (tread) is not used by these slots")
    else: rough = 0.88
    vm = N.new("ShaderNodeVectorMath"); vm.operation = "SCALE"; vm.inputs[0].default_value = tuple(p["Tint"]); L.new(fac, vm.inputs["Scale"])
    L.new(vm.outputs[0], bs.inputs["Base Color"]); put(rough, bs.inputs["Roughness"]); bs.inputs["Metallic"].default_value = p["Metallic"]
    return mat
def params_of(mid):
    mm = MATS[mid]
    return {"Tint": [mm["color"][k] for k in "rgb"], "Metallic": mm["metallic"], "Roughness": mm["roughness"], "Family": mm.get("family", 0), "Broad": mm.get("broad", 0),
            "Stain": mm.get("stain", 0), "Variation": mm.get("roughVariation", 0), "Patterned": mm.get("patterned", 0)}
def texfiles_of(mid): return {t["property"]: t["file"] for t in MATS[mid]["textures"]}
ORIG = {}
def mat_orig(mid):
    if mid not in ORIG:
        assert "Industrial" in MATS[mid]["shader"], mid
        ORIG[mid] = industrial("ORIG_" + mid, params_of(mid), texfiles_of(mid))
    return ORIG[mid]
CAND = {r: industrial("CAND_" + r, c, texfiles_of(c["slot"])) for r, c in PRM["candidates"].items()}
ROLE = {pid: r for r, c in PRM["candidates"].items() for pid in c["parts"]}
# mask roles follow the contract scope by slot (supplies_S1 loose / secured), whatever the params file recommends
MROLE = {q: {"cmat_0002": "SHELL", "cmat_0000": "RIM", "cmat_0004": "STRAP"}[p["slots"][0]] for q, p in PARTS.items()
         if p["sourcePath"].startswith(("CasePrototypes/supplies_S1_loose/", "CasePrototypes/supplies_S1_secured/")) and p.get("slots") and p["slots"][0] in ("cmat_0002", "cmat_0000", "cmat_0004")}
for r, c in PRM["candidates"].items():                                              # whitelist sanity: each candidate part really uses that slot
    for pid in c["parts"]: assert PARTS[pid]["slots"] == [c["slot"]], (pid, PARTS[pid]["slots"], c["slot"])
# ---------------- meshes (shared per part) and instances ----------------
MESH = {}
def part_mesh(pid):
    if pid in MESH: return MESH[pid]
    p = PARTS[pid]; mm = model_mesh(os.path.join(RC, "FBX", p["fbx"]), pid)
    ue = np.array(mm["vertices"], float) * [100.0, -100.0, 100.0] + np.array(p["origin"], float)
    assert np.allclose(ue.min(0), p["boundsMin"], atol=0.05) and np.allclose(ue.max(0), p["boundsMax"], atol=0.05), (pid, ue.min(0).tolist(), p["boundsMin"])
    S = np.stack([ue[:, 1], ue[:, 0], ue[:, 2]], 1) / 100.0
    assert all(len(f) == 3 for f in mm["polygons"]), pid
    me = bpy.data.meshes.new(pid); me.from_pydata([tuple(v) for v in S], [], [tuple(f) for f in mm["polygons"]]); me.update()
    for nm, key in (("UV0", "UVMap"), ("UV1", "SourceProjection")):
        Ly = me.uv_layers.new(name=nm); Ly.data.foreach_set("uv", [c for uvv in mm["uvs"][key] for c in uvv])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    n = np.array(mm["normals"][""], float); n = np.stack([-n[:, 1], n[:, 0], n[:, 2]], 1); assert len(n) == len(me.loops), pid
    me.normals_split_custom_set([tuple(v) for v in n])
    me.materials.append(mat_orig(p["slots"][0])); MESH[pid] = me; return me
colC = bpy.data.collections.new("CG_Cases"); scn.collection.children.link(colC)
OBJROLE = {}
def inst(pid, loc, tag, role):
    o = bpy.data.objects.new("%s_%s" % (tag, pid), part_mesh(pid)); colC.objects.link(o); o.location = loc; OBJROLE[o.name] = role; return o
PROTO = {}
def proto_parts(proto):
    if proto not in PROTO: PROTO[proto] = sorted(q for q, p in PARTS.items() if p["sourcePath"].startswith("CasePrototypes/%s/" % proto))
    assert PROTO[proto], proto
    return PROTO[proto]
ATLAS = bpy.data.images.load(ATLP); ATLAS.colorspace_settings.name = "sRGB"
G = bpy.data.materials.new("MI_CargoLabel_Graphic"); G.use_nodes = True; gt = G.node_tree; gb = gt.nodes["Principled BSDF"]
gb.inputs["Roughness"].default_value = .62; gb.inputs["Metallic"].default_value = 0.0
gx = gt.nodes.new("ShaderNodeTexImage"); gx.image = ATLAS; gx.interpolation = "Linear"; gx.extension = "EXTEND"; gt.links.new(gx.outputs["Color"], gb.inputs["Base Color"])
gg = gt.nodes.new("ShaderNodeNewGeometry"); gtr = gt.nodes.new("ShaderNodeBsdfTransparent"); gm = gt.nodes.new("ShaderNodeMixShader")
gt.links.new(gg.outputs["Backfacing"], gm.inputs[0]); gt.links.new(gb.outputs["BSDF"], gm.inputs[1]); gt.links.new(gtr.outputs[0], gm.inputs[2]); gt.links.new(gm.outputs[0], gt.nodes["Material Output"].inputs["Surface"])
UE2B = lambda v: Vector((v[1], v[0], v[2]))
def label(root, proto, face, good, tag):
    f = K["prototypes"][proto][face]; kind = f["kind"]; w, hh = f["size_cm"]; c = Vector(f["labelCentre_cm"]) + Vector(f["normal"]) * K["graphicOffsetCm"]
    u, v = Vector(f["uAxis"]), Vector(f["vAxis"]); P = [c - u * w / 2 + v * hh / 2, c - u * w / 2 - v * hh / 2, c + u * w / 2 - v * hh / 2, c + u * w / 2 + v * hh / 2]
    UV0 = [(0, 0), (0, 1), (1, 1), (1, 0)]; u0, v0, u1, v1 = UVT["cells"]["%s.%s" % (kind, good)]["uv"]
    me = bpy.data.meshes.new("%s_%s" % (tag, face)); me.from_pydata([(UE2B(p) / 100)[:] for p in P], [], [(0, 1, 2, 3)]); me.update()
    if me.polygons[0].normal.dot(UE2B(Vector(f["normal"])).normalized()) < 0: me.flip_normals()
    uvl = me.uv_layers.new()
    for li in me.polygons[0].loop_indices:
        vi = me.loops[li].vertex_index; Uq, Vq = UV0[vi]; uvl.data[li].uv = (u0 + Uq * (u1 - u0), 1 - (v0 + Vq * (v1 - v0)))
    me.materials.append(G); lo = bpy.data.objects.new("LBL_%s_%s" % (tag, face), me); colC.objects.link(lo); lo.location = root; OBJROLE[lo.name] = "label"
def crate(proto, loc, good, tag):
    for q in proto_parts(proto): inst(q, loc, tag, MROLE.get(q, "case"))
    for face in K["prototypes"][proto]: label(loc, proto, face, good, tag)
CRATES = []                                                                         # (tag, proto, location, level, col, row)
def bay(home_unity, goods, upper, tag, all_secured=False):                         # n06_still.py bay(), real meshes
    root = Vector((home_unity[0], -home_unity[2], home_unity[1]))
    for pid in ("cpart_00002", "cpart_00003", "cpart_00004", "cpart_00005"): inst(pid, root, tag, "other")
    J = 0
    for good, units in goods:
        large = units == 4; col, level = J % 2, (0 if upper else (J // 2) % 2); row = J // 2 if upper else J // 4
        pos = (0 if large else (col - .5) * .575, .18 + level * .535, -(row - .5) * .525)
        proto = "equipment_L4_secured" if large else ("supplies_S1_secured" if ((level == 0 or all_secured) and not upper) else "supplies_S1_loose")
        loc = root + Vector((pos[0], pos[2], pos[1])); crate(proto, loc, good, "%s_J%d" % (tag, J)); CRATES.append(("%s_J%d" % (tag, J), proto, loc.copy(), level, col, row)); J += 4 if large else 1
H = [s["unity"] for s in D["layout"]["homes"]]
bay(H[0], [("food", 1), ("water", 1), ("food", 1), ("water", 1), ("medicine", 1), ("parts", 1), ("medicine", 1), ("parts", 1)], False, "B0")
bay(H[1], [("parts", 4), ("parts", 4)], False, "B1")
bay(H[2], [("water", 1), ("food", 1), ("water", 1), ("food", 1)], True, "B2")
bay(H[3], [("food", 1), ("ore", 1), ("neutral", 1), ("parts", 1), ("food", 1), ("water", 1), ("neutral", 1), ("medicine", 1)], False, "B3", all_secured=True)
bpy.context.view_layer.update()
# ---------------- the sample case: B3, lower level, the aisle column (larger scene x: the aisle is at x ~ +0.3), nearest the F12 camera ----------------
cand = [c for c in CRATES if c[0].startswith("B3_") and c[1] == "supplies_S1_secured" and c[3] == 0]
for c in CRATES:
    if c[0].startswith("B3_"): print("CRATE", c[0], c[1], "level", c[3], "col", c[4], "row", c[5], "loc", [round(v, 3) for v in c[2]], flush=True)
SEL = max(cand, key=lambda c: (round(c[2].x, 3), c[2].y)); print("SAMPLE_CASE", SEL[0], [round(v, 4) for v in SEL[2]], flush=True)
STRAP_OBJS = [bpy.data.objects["%s_cpart_%05d" % (SEL[0], i)] for i in range(470, 476)]
Gz = np.load(GEOM); GV, GF, GM = Gz["V"], Gz["F"], Gz["MAT"]
Sv = np.stack([GV[:, 1], GV[:, 0], GV[:, 2]], 1) / 100.0                               # UE local cm -> scene (UE y, UE x, z) / 100: a reflection,
GFr = GF[:, ::-1]                                                                   # so the winding is reversed to keep outward normals
sme = bpy.data.meshes.new("SM_TensionerSample"); sme.from_pydata([tuple(v) for v in Sv], [], [tuple(int(i) for i in f) for f in GFr]); sme.update()
for nm, key in (("UV0", "UV0"), ("UV1", "UV1")):
    Ly = sme.uv_layers.new(name=nm); arr = Gz[key][:, ::-1, :].reshape(-1, 2)
    Ly.data.foreach_set("uv", [float(c) for c in arr.ravel()])
sme.materials.append(CAND["STRAP"]); sme.materials.append(mat_orig("cmat_0000")); sme.materials.append(mat_orig("cmat_0001"))
# slots: 0 webbing = installed MAIN384 strap MID values, 1 lever / pin / cam = rim steel cmat_0000, 2 frame = dark label-plate cmat_0001
sme.polygons.foreach_set("material_index", [int(m) for m in GM]); sme.polygons.foreach_set("use_smooth", [False] * len(GF))
SAMPLE = bpy.data.objects.new("SAMPLE_tensioner", sme); colC.objects.link(SAMPLE); SAMPLE.location = SEL[2]; OBJROLE[SAMPLE.name] = "other"
bpy.context.view_layer.update()
# ---------------- lights, grading, camera (n06_still.py) ----------------
for l in [o for o in bpy.data.objects if o.type == "LIGHT"]: l.hide_render = False
w = scn.world or bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value = (0, 0, 0, 1); bg.inputs[1].default_value = 0
cd = bpy.data.cameras.new("CAM_hold_F12"); cd.sensor_fit = "HORIZONTAL"; cd.angle = math.radians(76.0); cd.clip_start = .02; cd.clip_end = 3000
cam = bpy.data.objects.new("CAM_hold_F12", cd); scn.collection.objects.link(cam); cam.location = (30 / 100, -200 / 100, 166 / 100)
p_, y_ = math.radians(-2.7261769), math.radians(-176.0995062); dvec = Vector((math.sin(y_) * math.cos(p_), math.cos(y_) * math.cos(p_), math.sin(p_)))
cam.rotation_euler = dvec.to_track_quat("-Z", "Y").to_euler(); scn.camera = cam
# oblique view from normal walking distance: same eye height 1.66 m and FOV as the crew camera, standing in the aisle in front of and beside
# the sample case, aimed at the buckle (UE local (16, 27.9, 24) cm -> scene offset (0.279, 0.16, 0.24) m)
BK = SEL[2] + Vector((0.279, 0.16, 0.24)); EYE = Vector((BK.x + 0.95, BK.y + 0.80, 1.66))
cd2 = bpy.data.cameras.new("CAM_walk_oblique"); cd2.sensor_fit = "HORIZONTAL"; cd2.angle = math.radians(76.0); cd2.clip_start = .02; cd2.clip_end = 3000
cam2 = bpy.data.objects.new("CAM_walk_oblique", cd2); scn.collection.objects.link(cam2); cam2.location = EYE
cam2.rotation_euler = (BK - EYE).to_track_quat("-Z", "Y").to_euler()
print("CAM_OBLIQUE eye", [round(v, 3) for v in EYE], "target", [round(v, 3) for v in BK], "distance %.2f m" % (BK - EYE).length,
      "pitch %.1f deg" % math.degrees(math.asin((BK - EYE).normalized().z)), flush=True)
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.use_adaptive_sampling = True; scn.cycles.use_denoising = True; scn.cycles.denoiser = "OPENIMAGEDENOISE"
scn.cycles.max_bounces = 6
if hasattr(scn.cycles, "denoising_use_gpu"): scn.cycles.denoising_use_gpu = False
scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Medium High Contrast"; scn.view_settings.exposure = .5; scn.render.image_settings.file_format = "PNG"
# ---------------- variants and masks ----------------
SCOPE = {pid: MESH[pid] for pid in ROLE}
def apply(variant):
    use = set(PRM["variants"][variant])
    for pid, me in SCOPE.items(): me.materials[0] = CAND[ROLE[pid]] if ROLE[pid] in use else mat_orig(PARTS[pid]["slots"][0])
def emit(name, rgb):
    mt = bpy.data.materials.new(name); mt.use_nodes = True; nn = mt.node_tree.nodes; nn.remove(nn["Principled BSDF"]); e = nn.new("ShaderNodeEmission"); e.inputs[0].default_value = rgb + (1,)
    mt.node_tree.links.new(e.outputs[0], nn["Material Output"].inputs["Surface"]); return mt
EMR = {"SHELL": emit("M_SHELL", (1, 0, 0)), "RIM": emit("M_RIM", (0, 1, 0)), "STRAP": emit("M_STRAP", (0, 0, 1)), "label": emit("M_LABEL", (1, 1, 1)), "case": emit("M_CASE", (1, 1, 0))}
HOLD = bpy.data.materials.new("HOLDOUT"); HOLD.use_nodes = True; hn = HOLD.node_tree.nodes; hn.remove(hn["Principled BSDF"]); hh_ = hn.new("ShaderNodeHoldout")
HOLD.node_tree.links.new(hh_.outputs[0], hn["Material Output"].inputs["Surface"])
def render_mask(path):
    added, linked = [], []
    for o in scn.objects:
        if o.type not in ("MESH", "CURVE", "FONT", "SURFACE", "META") or not hasattr(o.data, "materials"): continue
        if len(o.material_slots) == 0: o.data.materials.append(HOLD); added.append(o)
        tgt = EMR.get(OBJROLE.get(o.name)) if o.name in OBJROLE and OBJROLE[o.name] != "other" else HOLD
        for s in o.material_slots: s.link = "OBJECT"; s.material = tgt
        linked.append(o)
    keep = (scn.cycles.samples, scn.cycles.use_denoising, scn.cycles.filter_width, scn.view_settings.view_transform, scn.view_settings.look, scn.view_settings.exposure)
    scn.cycles.samples, scn.cycles.use_denoising, scn.cycles.filter_width = 1, False, 0.01; scn.view_settings.view_transform = "Standard"; scn.view_settings.look = "None"; scn.view_settings.exposure = 0
    scn.render.filepath = path; bpy.ops.render.render(write_still=True)
    scn.cycles.samples, scn.cycles.use_denoising, scn.cycles.filter_width, scn.view_settings.view_transform, scn.view_settings.look, scn.view_settings.exposure = keep
    for o in linked:
        for s in o.material_slots: s.link = "DATA"
    for o in added: o.data.materials.pop()
RES = [(960, 540)] if MODE == "probe" else [(1920, 1080), (1280, 720)]
scn.cycles.samples = SAMPLES
apply("strap")                                                                      # installed state: MAIN384 strap MID on all secured straps
def setv(variant):
    for o in STRAP_OBJS: o.hide_render = (variant == "after")
    SAMPLE.hide_render = (variant != "after")
log = {"mode": MODE, "samples": SAMPLES, "variants": VLIST, "params": {"path": PARAMS, "sha256": sha(PARAMS)}, "scene": bpy.data.filepath,
       "inputs": {"import-manifest.json": sha(MANP), "batch_004.fbx": sha(os.path.join(RC, "FBX", "batch_004.fbx")), "batch_000.fbx": sha(os.path.join(RC, "FBX", "batch_000.fbx")),
                  "crate-faces.json": sha(FACES), "CargoLabels163 contract": sha(KP), "uv-table.json": sha(UVTP), "atlas": sha(ATLP),
                  **{rel: sha(os.path.join(RC, rel)) for rel in sorted(IMG)}},
       "parts": {"instances": len(OBJROLE), "meshes": len(MESH)}, "frames": [], "geom": {"path": GEOM, "sha256": sha(GEOM)},
       "sampleCase": {"tag": SEL[0], "proto": SEL[1], "sceneLocation": [round(v, 4) for v in SEL[2]], "level": SEL[3], "col": SEL[4], "row": SEL[5]},
       "cameras": {"F12": {"scene": [0.30, -2.00, 1.66], "pitch": -2.7261769, "yaw": -176.0995062, "hfov": 76},
                   "walk_oblique": {"eye": [round(v, 4) for v in EYE], "target": [round(v, 4) for v in BK], "hfov": 76}}}
for cname, cobj in (("F12", cam), ("oblique", cam2)):
    scn.camera = cobj
    for res in RES:
        scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = res[0], res[1], 100
        for v in VLIST:
            setv(v); t0 = time.time(); scn.render.filepath = os.path.join(OUT, "%s_%s_%d.png" % (cname, v, res[1])); bpy.ops.render.render(write_still=True)
            log["frames"].append({"camera": cname, "variant": v, "height": res[1], "seconds": round(time.time() - t0, 1)}); print("CG_RENDER", cname, v, res, round(time.time() - t0, 1), flush=True)
json.dump(log, open(os.path.join(OUT, "render-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("CG_RENDER_OK", flush=True)
