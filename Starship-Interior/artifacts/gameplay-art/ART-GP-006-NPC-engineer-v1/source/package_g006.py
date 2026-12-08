# ART-GP-006-NPC engineer v1 (Claude): freeze staging-p1 - copy the scripts, reports and the two CPU previews into the package, check the
# contract facts again from the reports (fail loudly, never patch numbers), write manifest.json, FILELIST.txt (path TAB bytes, without the
# two list files) and SHA256SUMS.txt (every file except itself), then re-read every hash.
# Usage: python package_g006.py <kit dir (ART-GP-006-NPC-engineer-v1)> <work run dir (work/out/m2)> <contract json>
import sys, os, json, shutil, hashlib, glob
KIT, RUN, CONTRACT = sys.argv[1], sys.argv[2], sys.argv[3]; S = os.path.join(KIT, "staging-p1")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def J(p): return json.load(open(p, encoding="utf-8"))
C = J(CONTRACT); csha = sha(CONTRACT)
for f in sorted(glob.glob(os.path.join(KIT, "source", "*.py"))): shutil.copy2(f, os.path.join(S, "source", os.path.basename(f)))
COPY = {"reports/skeleton.json": "verify/skeleton.json", "reports/lods.json": "verify/lods.json", "reports/root-track.json": "verify/root-track.json",
        "reports/fbx-roundtrip.json": "verify/fbx-roundtrip.json", "reports/model-report.json": "data/model-report.json",
        "reports/animation-bounds-footslide.json": "data/anim-report.json", "reports/texture-report.json": "tex/texture-report.json",
        "previews/engineer_threequarter_idle_f000.png": "prev/tq_idle0.png", "previews/engineer_walk_gait_sheet.png": "prev/gait_sheet.png"}
for dst, src in COPY.items(): shutil.copy2(os.path.join(RUN, src), os.path.join(S, dst))
SK, LO, RT, AN, RTR, TX, MD = (J(os.path.join(S, "reports", n)) for n in ("skeleton.json", "lods.json", "fbx-roundtrip.json", "animation-bounds-footslide.json", "root-track.json",
                                                                         "texture-report.json", "model-report.json"))
# ---------------------------------------------------------------- contract checks (from the reports)
B = C["budgets"]; ENV = C["visualEnvelope"]; req = C["skeleton"]["requiredBones"]; fails = []
names = [b["name"] for b in SK["hierarchy"]]
if sorted(names) != sorted(req): fails.append("bone set differs from requiredBones")
if len(names) > C["skeleton"]["maxTotalBones"]: fails.append("too many bones")
for i, n in enumerate(("SK_Engineer_LOD0", "SK_Engineer_LOD1", "SK_Engineer_LOD2")):
    L = LO[n]
    if L["triangles"] > B["lodTrianglesMax"][i]: fails.append(n + " triangles")
    if len(L["materialSlots"]) > B["materialSlotsMax"]: fails.append(n + " slots")
    if L["maxInfluences"] > C["skeleton"]["maxInfluencesPerVertex"] or L["verticesWithoutWeights"] or abs(L["weightSumMin"] - 1) > 1e-4 or abs(L["weightSumMax"] - 1) > 1e-4: fails.append(n + " weights")
for c, a in AN["clips"].items():
    if max(a["maxRadialCmPerLOD"]) > ENV["idleWalkRadialExtentMaxCm"]: fails.append(c + " radial")
    if a["boundsMaxCm"][1] - a["boundsMinCm"][1] > ENV["standingBodyWidthMaxCm"]: fails.append(c + " width")
    if c != "engineer_walk" and a["boundsMaxCm"][0] - a["boundsMinCm"][0] > ENV["standingBodyDepthMaxCm"]: fails.append(c + " depth")   # standing depth: idle / wait; the walk is held by the radial limit
    if a["lastFrameEqualsFirstCm"] > 1e-6 or a["ikStretchMaxCm"] > 1e-6 or a["lowestPointCm"] < -0.05: fails.append(c + " loop / ik / ground")
for c, r in RTR.items():
    if r["rootMaxDeviationFromRestM"] > 1e-9 or r["pelvisTravelXMaxCm"] > 1e-6: fails.append(c + " root motion")
if not RT["allFilesSameSkeleton"]: fails.append("FBX skeletons differ")
for fn, r in RT["files"].items():
    if not r["rootIsTopBone"] or r["raw"]["globalSettings"].get("UnitScaleFactor") != 100.0: fails.append(fn + " root / unit")
    if fn.startswith("SK_") and (r["vertexMaxErrCm"] > 1e-3 or r["weightMaxDiff"] > 1e-4 or r["restHeadMaxErrCm"] > 1e-3): fails.append(fn + " round trip")
    if not fn.startswith("SK_") and (r["animatedHeadMaxErrCm"] > 1e-2 or not r["frameCountEqual"] or r["raw"]["animationStacks"] != 1): fails.append(fn + " animation round trip")
from PIL import Image
for t in ("T_Engineer_BaseColor.png", "T_Engineer_Normal.png", "T_Engineer_ORM.png"):
    im = Image.open(os.path.join(S, "textures", t))
    if max(im.size) > B["textureSizeMax"] or im.mode != "RGB": fails.append(t + " size / mode")
if fails: raise SystemExit("PACKAGE CHECK FAILED: %s" % fails)
# ---------------------------------------------------------------- manifest
FILES = sorted(os.path.relpath(p, S).replace("\\", "/") for p in glob.glob(os.path.join(S, "**", "*"), recursive=True) if os.path.isfile(p))
FILES = [f for f in FILES if f not in ("manifest.json", "FILELIST.txt", "SHA256SUMS.txt")]
w = AN["clips"]["engineer_walk"]
MAN = {"request": "ART-GP-006-NPC first engineer: character model, shared skeleton, three LODs, engineer_idle / engineer_walk / engineer_wait (MAIN212)",
       "author": "Claude", "date": "2026-10-28", "kind": "candidate", "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-006-NPC-engineer-v1.json", "sha256": csha},
       "status": "candidate for Codex acceptance; nothing written into Unreal, Unity, saves or frozen packages; no collision or physics asset exported",
       "unrealVerified": False, "gpuVerified": False, "installed": False,
       "boundaryIssues": [
           {"id": "walk-speed-vs-radial", "detail": "Inside the 30 cm radial envelope the walk is a short-step gait: 1.000 s cycle (120 steps/min), stride %.2f cm, matching speed %.2f cm/s, max radial %s cm (LOD0/1/2). 80 cm/s needs 1.67x play rate (~200 steps/min) or a natural stride whose feet reach ~40 cm from the centre (estimated radial 45-50 cm, not produced). Codex to choose: accept ~48 cm/s or widen the walk radial." % (w["strideCm"], w["travelSpeedCmPerS"], w["maxRadialCmPerLOD"])},
           {"id": "walk-depth-reading", "detail": "Walk fore-aft extent %.2f cm (feet apart) is above standingBodyDepthMaxCm 42; read as a standing limit (idle %.2f / wait %.2f cm) while the walk is held by the 30 cm radial. Codex to confirm the reading." % tuple(
               AN["clips"][c]["boundsMaxCm"][0] - AN["clips"][c]["boundsMinCm"][0] for c in ("engineer_walk", "engineer_idle", "engineer_wait"))},
           {"id": "standing-width-margin", "detail": "Idle full-cycle width %.2f cm against the 54 cm limit." % (AN["clips"]["engineer_idle"]["boundsMaxCm"][1] - AN["clips"]["engineer_idle"]["boundsMinCm"][1])},
           {"id": "bind-pose-arms", "detail": "A-pose arms reach %.2f cm radial; allowed by poseException; animation bounds reported separately." % max(abs(LO["SK_Engineer_LOD0"]["boundsMinCm"][1]), LO["SK_Engineer_LOD0"]["boundsMaxCm"][1])},
           {"id": "armature-node", "detail": "FBX armature node is a Null named 'Armature' with 'root' as the first bone; whether Unreal drops that node without adding a bone is not verified."},
           {"id": "clip-rest-pose", "detail": "Armature-only clip FBX carry no bind pose (importer rest = frame 0); curves match the source per frame; import onto the SK_Engineer skeleton."}],
       "coordinateSystem": C["coordinateSystem"], "fbxSettings": {"axisForward": "-Y", "axisUp": "Z", "applyScale": "FBX_SCALE_UNITS", "unitScaleFactor": 100.0, "fileToUeCm": [100, -100, 100],
                                                               "addLeafBones": False, "armatureNodeType": "NULL", "meshSmoothing": "EDGE", "tangents": True},
       "skeleton": {"bones": names, "count": len(names), "parents": {b["name"]: b["parent"] for b in SK["hierarchy"]}, "bindPose": SK["bindPose"], "report": "reports/skeleton.json"},
       "lods": {n: {k: LO[n][k] for k in ("triangles", "vertices", "materialSlots", "uvLayers", "boundsMinCm", "boundsMaxCm", "heightCm", "maxInfluences", "weightSumMin", "weightSumMax",
                                          "verticesWithoutWeights", "weightedBones")} for n in LO},
       "budgets": {"lodTrianglesMax": B["lodTrianglesMax"], "textureSets": 1, "textureSize": 2048, "materialSlots": 1},
       "material": {"slot": "MI_Engineer", "opaque": True, "oneSided": True, "emissive": False, "textures": {"BaseColor": "textures/T_Engineer_BaseColor.png (sRGB)",
                    "Normal": "textures/T_Engineer_Normal.png (DirectX tangent, linear)", "ORM": "textures/T_Engineer_ORM.png (R AO, G roughness, B metallic; linear)"}},
       "clips": {c: {"fbx": "fbx/%s.fbx" % c, "frames": a["frames"], "fps": AN["fps"], "durationS": a["durationS"], "loop": True, "lastFrameEqualsFirstCm": a["lastFrameEqualsFirstCm"],
                     "rootMotion": False, "travelSpeedCmPerS": a["travelSpeedCmPerS"], "strideCm": a["strideCm"], "maxRadialCmPerLOD": a["maxRadialCmPerLOD"],
                     "boundsMinCm": a["boundsMinCm"], "boundsMaxCm": a["boundsMaxCm"], "footSlide": a["footSlide"]} for c, a in AN["clips"].items()},
       "walkParameters": AN["walkParams"], "rootTrack": RTR,
       "textures": {k: TX[k] for k in ("coverage", "uvOverlapTexels", "cmPerTexelMedian", "roughnessRange", "metallicTexels")},
       "model": {k: MD["parts"][k] for k in ("hullBoundaryEdgesRaw", "hullMirrorErrorCm", "cage", "cageNonManifoldEdgesByShell", "cageDegenerateFaces")},
       "notYetAuthorized": C["firstDelivery"]["notYetAuthorized"], "protectedUntouched": C["delivery"]["protected"],
       "files": [{"path": f, "bytes": os.path.getsize(os.path.join(S, f)), "sha256": sha(os.path.join(S, f))} for f in FILES]}
json.dump(MAN, open(os.path.join(S, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ALL = FILES + ["manifest.json"]
with open(os.path.join(S, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL: fh.write("%s\t%d\n" % (f, os.path.getsize(os.path.join(S, f))))
with open(os.path.join(S, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL + ["FILELIST.txt"]: fh.write("%s  %s\n" % (sha(os.path.join(S, f)), f))
bad = [l for l in open(os.path.join(S, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines() if sha(os.path.join(S, l[66:])) != l[:64]]
print("PACKAGE_G006", "files", len(ALL) + 2, "hash mismatches", len(bad), "SHA256SUMS", sha(os.path.join(S, "SHA256SUMS.txt")))
