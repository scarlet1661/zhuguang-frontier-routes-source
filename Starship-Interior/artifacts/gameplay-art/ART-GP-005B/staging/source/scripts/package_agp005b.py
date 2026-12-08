# ART-GP-005B (Claude): assemble the staging package: copy the scripts and the K-01 probe, write manifest.json and SHA256SUMS.txt.
# Usage: python package_agp005b.py <ART-GP-005B dir>
import os, sys, json, shutil, hashlib, subprocess, datetime
ROOT = os.path.abspath(sys.argv[1]); ST = os.path.join(ROOT, "staging"); GAME = os.path.abspath(os.path.join(ROOT, "..", "..", "..", ".."))
LAB = os.path.join(GAME, "Starship-Unreal-Lab")
GIT = r"C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\git\cmd\git.exe"
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
os.makedirs(os.path.join(ST, "source", "scripts"), exist_ok=True)
for f in sorted(os.listdir(os.path.join(ROOT, "source"))):
    if f.endswith(".py"): shutil.copy2(os.path.join(ROOT, "source", f), os.path.join(ST, "source", "scripts", f))
shutil.copy2(os.path.join(ROOT, "work", "k01-landed-probe.json"), os.path.join(ST, "data", "k01-landed-probe.json"))
B = json.load(open(os.path.join(ST, "data", "build.json"), encoding="utf-8"))
V = json.load(open(os.path.join(ST, "data", "fbx-verify.json"), encoding="utf-8")); T = json.load(open(os.path.join(ST, "data", "texture-check.json"), encoding="utf-8"))
head = subprocess.run([GIT, "-C", GAME, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
base = {"git": head + " (+ uncommitted Codex work preserved)"}
for k, p in (("surfacePortCpp", os.path.join(LAB, "Plugins", "WayfarerRuntime", "Source", "WayfarerRuntime", "Private", "WayfarerSurfacePort.cpp")),
             ("artRequests", os.path.join(LAB, "Docs", "ArtRequests.md")),
             ("miningPortEvidence", os.path.join(LAB, "Automation", "Evidence", "MiningPort-20261025", "mining-port-verification.json")),
             ("k01ExteriorScene", os.path.join(GAME, "Starship-Interior", "artifacts", "freight-art-v132", "work", "ext5-build", "scene-after-EXT.blend"))):
    base[k] = {"path": os.path.relpath(p, GAME).replace("\\", "/"), "sha256": sha(p), "use": "read only"}
TEX = {"T_AGP005B_Concrete_BC.png": ("sRGB", "Default", "4 m cast slab (mine variant), joints on all edges; floor UV0 one tile per slab"),
       "T_AGP005B_Concrete_N.png": ("linear", "Normalmap", "DirectX / Unreal green convention"),
       "T_AGP005B_Concrete_ORM.png": ("linear", "Masks", "R AO, G roughness, B metallic 0"),
       "T_AGP005B_PaintMask.png": ("linear", "Masks", "2 m tile (UV0*2): R paint coverage, G grime multiplier, B paint roughness")}
man = {"task": "ART-GP-005B (Claude): mine surface port mine_surface (石脊矿港), gap items 1-3 - floor and guidance, freight service desk shell "
               "with a blank status-display face (MAIN-157), outer ore-stockyard / equipment silhouettes; same port-local interface as ART-GP-005",
       "status": "staged for Codex check and incremental install; NOT installed; not GPU / player accepted",
       "notInThisBatch": "gap item 4 (replaceable labels for packaged ore): waits for Codex's crate mounting face and near / far camera positions",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "baseline": base,
       "units": {"fbx": "metres in file, Unreal import with convert_scene_unit -> cm; axis_forward -Y, axis_up Z (Tools/convert_meshes.py convention)",
                 "placement": "attach to the port's SurfaceRoot (mine_surface_greybox) at pivot_ue_cm, rotation 0, scale 1 (orientation baked)",
                 "space": "port-local Unreal cm: X to K-01 nose, Y to the boarding side, Z up; origin = landed ship reference origin"},
       "collision": "every mesh NoCollision; no UCX / auto convex; Codex's six runtime UBoxComponents stay authoritative",
       "interface_ue_cm": B["interface_ue_cm"], "pieces": B["pieces"], "materials": B["materials"],
       "textures": [{"file": "textures/" + f, "sha256": sha(os.path.join(ST, "textures", f)), "colourSpace": c, "compression": z, "use": u,
                     "wrapCheck": T.get(f)} for f, (c, z, u) in TEX.items()],
       "checks": {"interface": B["checks"], "fbxReadBack": {"passed": V["passed"], "file": "data/fbx-verify.json"},
                  "textureWrap": {"paintWornFraction": T["paintWornFraction"], "jointWidthMm": T["jointWidthMm"], "file": "data/texture-check.json"}},
       "notDone": ["no change to collision, navigation, waypoints, interaction anchors, floor height, contracts, production rules or prices",
                   "no mining buttons, trade / repair / recruit hall, fake buttons, moving machinery, vehicle logic or enterable mine; vista is static",
                   "no numbers, states or Chinese baked into textures; nameplate and status display are blank for Codex's runtime text "
                   "(the texts in GP5B_desk_front.png are preview mocks)",
                   "no sky, fog or port lighting; previews use a sun + sky rig in Blender Cycles on CPU",
                   "vista ground / ridges are optional and only ~1.4 km; edge masking by fog to be judged on GPU",
                   "ART-GP-005 farm-port files untouched"],
       "previews": sorted("previews/" + f for f in os.listdir(os.path.join(ST, "previews")))}
files = {}
for dp, dn, fn in os.walk(ST):
    for f in fn:
        rel = os.path.relpath(os.path.join(dp, f), ST).replace("\\", "/")
        if rel not in ("manifest.json", "SHA256SUMS.txt"): files[rel] = sha(os.path.join(dp, f))
man["files"] = dict(sorted(files.items()))
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files["manifest.json"] = sha(os.path.join(ST, "manifest.json"))
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (h, r) for r, h in sorted(files.items())))
print("PACKAGE_OK", len(files), "files; manifest", files["manifest.json"][:8])
