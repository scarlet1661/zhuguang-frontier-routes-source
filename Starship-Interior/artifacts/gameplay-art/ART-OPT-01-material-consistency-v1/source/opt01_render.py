# ART-OPT-01 (Claude): CPU reconstruction stills of the 系统诊断台 (MissionFixtures/_Node3D_51) - original material values vs one candidate set.
# Geometry, UVs and per-corner normals come straight from SourceData/FBX/batch_013.fbx (fbx_raw, float64; UE cm = file x (100, -100, 100) + origin,
# checked against the manifest bounds), nothing is moved or re-meshed. The console's 4 slots are rebuilt as the in-game M_Industrial /
# M_PBR maths (import_ship.py industrial_code: broad noise, tex_011 detail on UV1, Family branches, roughness clamps), tints fed raw as linear
# exactly like import_ship.py col(). Neighbouring cabin parts (box around the console) are drawn with their manifest colour / metal / roughness
# so the console sits against its real wall. Lights: the two map lights next to the console (ServiceOmniLight_1652, ServiceSpotLight_1022) at
# their UE positions + a dim cabin ambient; one energy scale for every frame (calibrated once on the original). Same cameras, same exposure
# (AgX, 0) for both variants. The runtime screen widget is not drawn (its slab mat_0248 is unchanged). CPU Cycles only - not Unreal, not GPU.
# Usage: blender -b --factory-startup --python opt01_render.py -- <Starship-Unreal-Lab> <fbx_raw dir> <variants json> <out dir> <test|full> [energy scale]
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, FBXRAW, VARP, OUT, MODE = argv[:5]; ESCALE = float(argv[5]) if len(argv) > 5 else 1.0
os.makedirs(OUT, exist_ok=True); sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
SD = os.path.join(LAB, "SourceData"); MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
PARTS = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}; LIGHTS = {l["id"]: l for l in MAN["lights"]}
VAR = json.load(open(VARP, encoding="utf-8")); CONSOLE = list(VAR["parts"])
C = np.array([-835.0, 177.645, 186.87])                                                         # screen centre (runtime-cabin-bindings terminal_engineering)
SC = bpy.context.scene; bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.view_settings.gamma = 1.0
SC.render.resolution_x, SC.render.resolution_y = (640, 360) if MODE == "test" else (1280, 720); SC.cycles.samples = 16 if MODE == "test" else 64
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_depth = '8'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
DET = bpy.data.images.load(os.path.join(SD, "Textures", "tex_011.png")); DET.colorspace_settings.name = 'Non-Color'
def industrial(name, p):
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; N = nt.nodes; Lk = nt.links; bs = N["Principled BSDF"]
    def put(src, dst):
        if isinstance(src, (int, float)): dst.default_value = src
        else: Lk.new(src, dst)
    def m(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op; put(a, n.inputs[0])
        if b is not None: put(b, n.inputs[1])
        return n.outputs[0]
    clamp = lambda x, lo, hi: m("MINIMUM", m("MAXIMUM", x, lo), hi)
    uvn = N.new("ShaderNodeUVMap"); uvn.uv_map = "UV1"; sep = N.new("ShaderNodeSeparateXYZ"); Lk.new(uvn.outputs["UV"], sep.inputs[0])
    comb = N.new("ShaderNodeCombineXYZ"); Lk.new(sep.outputs["X"], comb.inputs["X"]); Lk.new(m("SUBTRACT", 1.0, sep.outputs["Y"]), comb.inputs["Y"]); uv = comb.outputs[0]
    def sc(v, s):
        n = N.new("ShaderNodeVectorMath"); n.operation = 'MULTIPLY'; Lk.new(v, n.inputs[0]); n.inputs[1].default_value = s; return n.outputs[0]
    def noise(v):
        n = N.new("ShaderNodeTexNoise"); n.noise_dimensions = '2D'; n.inputs["Scale"].default_value = 1.0; n.inputs["Detail"].default_value = 0.0
        n.inputs["Roughness"].default_value = 0.0; Lk.new(v, n.inputs["Vector"]); return n.outputs["Fac"]
    def tex(v):
        n = N.new("ShaderNodeTexImage"); n.image = DET; n.interpolation = 'Linear'; Lk.new(v, n.inputs["Vector"])
        s = N.new("ShaderNodeSeparateColor"); Lk.new(n.outputs["Color"], s.inputs[0]); return s.outputs[0]
    broad = noise(sc(uv, (3.2, 3.2, 0))); micro = tex(sc(uv, (2.1, 2.1, 0)))
    rough = clamp(m("ADD", p["Roughness"], m("MULTIPLY", m("SUBTRACT", micro, 0.5), p["Variation"])), 0.18, 0.98)
    fac = m("ADD", 1 - p["Broad"] * 0.5, m("MULTIPLY", broad, p["Broad"])); F = p["Family"]
    if F < 0.5:
        if p["Stain"] > 0:
            mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = 'SMOOTHSTEP'; mr.clamp = True; Lk.new(noise(sc(uv, (9, 9, 0))), mr.inputs["Value"])
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.56, 0.83; fac = m("MULTIPLY", fac, m("SUBTRACT", 1.0, m("MULTIPLY", mr.outputs[0], p["Stain"])))
        rough = clamp(m("ADD", rough, m("MULTIPLY", m("SUBTRACT", 0.5, broad), 0.06)), 0.33, 0.82)
    elif F < 1.5:
        grain = tex(sc(uv, (0.45, 15, 0))); fac = m("MULTIPLY", fac, m("ADD", 0.94, m("MULTIPLY", grain, 0.12)))
        rough = clamp(m("ADD", m("ADD", p["Roughness"], m("MULTIPLY", m("SUBTRACT", grain, 0.5), 0.23)), m("MULTIPLY", m("SUBTRACT", micro, 0.5), 0.1)), 0.35, 0.65)
    elif F >= 3.5: rough = 0.88
    else: raise ValueError("family %s not used here" % F)
    vm = N.new("ShaderNodeVectorMath"); vm.operation = 'SCALE'; vm.inputs[0].default_value = tuple(p["Tint"]); Lk.new(fac, vm.inputs["Scale"])
    Lk.new(vm.outputs[0], bs.inputs["Base Color"]); put(rough, bs.inputs["Roughness"]); bs.inputs["Metallic"].default_value = p["Metallic"]
    return mat
def pbr(name, mm):
    mat = bpy.data.materials.new(name); mat.use_nodes = True; bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = tuple(mm["color"][k] for k in "rgb") + (1,); bs.inputs["Metallic"].default_value = mm["metallic"]; bs.inputs["Roughness"].default_value = mm["roughness"]
    e = mm.get("emission", {}); bs.inputs["Emission Color"].default_value = tuple(e.get(k, 0) for k in "rgb") + (1,); bs.inputs["Emission Strength"].default_value = 1.0 if any(e.get(k, 0) for k in "rgb") else 0.0
    return mat
def from_manifest(mid):
    mm = MATS[mid]
    if "Industrial" in mm["shader"] and mm.get("family", 0) in (0, 1, 4):
        return industrial("SRC_" + mid, {"Tint": [mm["color"][k] for k in "rgb"], "Metallic": mm["metallic"], "Roughness": mm["roughness"], "Family": mm.get("family", 0),
                                         "Broad": mm.get("broad", 0), "Stain": mm.get("stain", 0), "Variation": mm.get("roughVariation", 0)})
    return pbr("SRC_" + mid, mm)
MC = {}
def mat_for(mid):
    if mid not in MC: MC[mid] = from_manifest(mid)
    return MC[mid]
lo, hi = C - [75, 75, 95], C + [75, 60, 95]
CTX = [q for q, p in PARTS.items() if p.get("kind") != "label" and p.get("fbx") and q not in CONSOLE and (np.array(p["boundsMax"]) >= lo).all() and (np.array(p["boundsMin"]) <= hi).all()
       and not p["sourcePath"].startswith(("Kestrel/ExteriorP2", "Kestrel/HullArmor", "Kestrel/Canopy")) and p.get("slots") and "Glass" not in MATS[p["slots"][0]]["shader"]]
OBJ = {}
for q in CONSOLE + sorted(CTX):
    p = PARTS[q]; mm = model_mesh(os.path.join(SD, "FBX", p["fbx"]), q); V = np.array(mm["vertices"], float) * [100, -100, 100] + p["origin"]
    me = bpy.data.meshes.new("%s_%s" % (q, p["name"])); me.from_pydata([tuple(B(v)) for v in V], [], [tuple(t) for t in mm["polygons"]]); me.update()
    for nm, key in (("UV0", "UVMap"), ("UV1", "SourceProjection")):
        if key in mm["uvs"]: L = me.uv_layers.new(name=nm); L.data.foreach_set("uv", [c for uvv in mm["uvs"][key] for c in uvv])
    nr = mm["normals"].get("")
    if nr and len(nr) == len(me.loops): me.normals_split_custom_set([tuple(n) for n in nr])
    me.materials.append(mat_for(p["slots"][0])); o = bpy.data.objects.new(me.name, me); SC.collection.objects.link(o); OBJ[q] = o
# the runtime screen widget (UWidgetComponent 1024x512, background #08141A, drawn unlit) is not part of the study: a flat placeholder of its
# size at its binding point (31.37 x 16.07 cm at UE (-835, 177.645, 186.87), facing -Y) so the slab shows only its visible rim, as in game
WS = bpy.data.meshes.new("WIDGET_placeholder"); hw, hh = 31.37 / 2, 16.07 / 2
WS.from_pydata([tuple(B(C + d)) for d in ([-hw, 0, -hh], [hw, 0, -hh], [hw, 0, hh], [-hw, 0, hh])], [], [(0, 3, 2, 1)]); WS.update()
wm = bpy.data.materials.new("WIDGET_bg"); wm.use_nodes = True; wn = wm.node_tree.nodes; wn.remove(wn["Principled BSDF"]); we = wn.new("ShaderNodeEmission")
we.inputs[0].default_value = tuple(((c / 255 + 0.055) / 1.055) ** 2.4 for c in (8, 20, 26)) + (1,); wm.node_tree.links.new(we.outputs[0], wn["Material Output"].inputs["Surface"])
WS.materials.append(wm); WO = bpy.data.objects.new("WIDGET_placeholder", WS); SC.collection.objects.link(WO)
ORIG = {q: OBJ[q].material_slots[0].material for q in CONSOLE}
CAND = {}
for q, r in VAR["parts"].items():
    if r["candidate"]:
        if r["candidate"] not in CAND: CAND[r["candidate"]] = industrial(r["candidate"], VAR["candidates"][r["candidate"]])
w = SC.world or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (0.030, 0.034, 0.040, 1); bg.inputs[1].default_value = 1.0
lc = lambda i: tuple(LIGHTS[i]["color"][k] for k in "rgb")
RIG = [("ServiceOmniLight_1652", 'POINT', (-870, 140, 210), None, lc("part_01646"), 60.0), ("ServiceSpotLight_1022", 'SPOT', (-850, 0, 219), (-850, 0, 0), lc("part_00995"), 260.0)]
for nm, kind, ue, tgt, col, pw in RIG:
    ld = bpy.data.lights.new(nm, kind); ld.energy = pw * ESCALE; ld.color = col; ld.shadow_soft_size = 0.05
    if kind == 'SPOT': ld.spot_size = math.radians(LIGHTS["part_00995"]["spotAngle"]); ld.spot_blend = 0.6
    o = bpy.data.objects.new(nm, ld); SC.collection.objects.link(o); o.location = B(ue)
    if tgt: o.rotation_euler = (B(tgt) - o.location).to_track_quat('-Z', 'Y').to_euler()
CAMS = {"front": (C + [0, -95, 8], C, 40), "oblique": (C + [-70, -70, 15], C + [0, 4, 0], 40), "work": (C + [6, -42, 20], C + [0, 0, -3], 64)}
if MODE == "test": CAMS = {"work": CAMS["work"]}
MASK = {"part_02610": (1, 0, 0), "part_02611": (0, 1, 0), "part_02612": (1, 1, 1), "part_02619": (0, 0, 1), "part_02620": (0, 0, 1)}
def emit(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; N.remove(N["Principled BSDF"]); e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = rgb + (1,)
    m.node_tree.links.new(e.outputs[0], N["Material Output"].inputs["Surface"]); return m
HOLD = bpy.data.materials.new("HOLDOUT"); HOLD.use_nodes = True; hn = HOLD.node_tree.nodes; hn.remove(hn["Principled BSDF"]); hh = hn.new("ShaderNodeHoldout")
HOLD.node_tree.links.new(hh.outputs[0], hn["Material Output"].inputs["Surface"]); EM = {q: emit("MASK_" + q, rgb) for q, rgb in MASK.items()}
log = {"mode": MODE, "energyScale": ESCALE, "rig": RIG, "cameras": {k: [list(v[0]), list(v[1]), v[2]] for k, v in CAMS.items()}, "contextParts": len(CTX), "frames": []}
for cam, (eye, tgt, fov) in CAMS.items():
    cd = bpy.data.cameras.new(cam); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 0.01; cd.clip_end = 40
    c = bpy.data.objects.new(cam, cd); SC.collection.objects.link(c); c.location = B(eye); c.rotation_euler = (B(tgt) - c.location).to_track_quat('-Z', 'Y').to_euler(); SC.camera = c
    for variant in (("original",) if MODE == "test" else ("original", "c1")):
        for q in CONSOLE:
            r = VAR["parts"][q]; OBJ[q].material_slots[0].material = CAND[r["candidate"]] if variant == "c1" and r["candidate"] else ORIG[q]
        t0 = time.time(); SC.render.filepath = os.path.join(OUT, "%s_%s.png" % (variant, cam)); bpy.ops.render.render(write_still=True)
        log["frames"].append({"camera": cam, "variant": variant, "seconds": round(time.time() - t0, 1)}); print("OPT01", cam, variant, round(time.time() - t0, 1), flush=True)
    if MODE != "test":                                                                            # role mask (same geometry for both variants), 1 sample, no AA filter
        keep = {q: [s.material for s in o.material_slots] for q, o in OBJ.items()}; samples, den, filt = SC.cycles.samples, SC.cycles.use_denoising, SC.cycles.filter_width
        SC.cycles.samples, SC.cycles.use_denoising, SC.cycles.filter_width = 1, False, 0.01; vt = SC.view_settings.view_transform; SC.view_settings.view_transform = 'Standard'
        for q, o in OBJ.items(): o.material_slots[0].material = EM[q] if q in EM else HOLD
        WO.material_slots[0].material = HOLD; SC.render.filepath = os.path.join(OUT, "mask_%s.png" % cam); bpy.ops.render.render(write_still=True)
        for q, o in OBJ.items(): o.material_slots[0].material = keep[q][0]
        WO.material_slots[0].material = wm
        SC.cycles.samples, SC.cycles.use_denoising, SC.cycles.filter_width = samples, den, filt; SC.view_settings.view_transform = vt
json.dump(log, open(os.path.join(OUT, "render-log.json"), "w"), indent=1)
print("OPT01_OK", flush=True)
