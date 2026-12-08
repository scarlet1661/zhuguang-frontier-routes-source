# ART-GP-006-NPC engineer v1 r3 (Claude, MAIN216 E216-01): freeze staging-p1-r3. Copies the scripts and the re-run evidence (weight repair,
# r2 -> r3 skin check, raw FBX diff, generator rebuild check, Blender round trip), writes the r3 animation bounds / foot slide report from the
# skin check (clip-only fields carried from r2), copies byte-identical what the weight repair cannot change (the three clip FBX, the texture
# set, the model / texture / transform reports) and checks everything again from the reports (fails loudly, never patches numbers). Then
# manifest.json, FILELIST.txt (path TAB bytes, without the two list files) and SHA256SUMS.txt (every file except itself).
# Usage: python package_g006_r3.py <kit dir> <r3 work dir (work/out/r3)> <contract json>
import sys, os, json, shutil, hashlib, glob
KIT, RUN, CONTRACT = sys.argv[1], sys.argv[2], sys.argv[3]; S1, S2, S = (os.path.join(KIT, d) for d in ("staging-p1", "staging-p1-r2", "staging-p1-r3"))
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def J(p): return json.load(open(p, encoding="utf-8"))
C = J(CONTRACT); r1sums, r2sums = sha(os.path.join(S1, "SHA256SUMS.txt")), sha(os.path.join(S2, "SHA256SUMS.txt"))
assert r1sums == "eb8a2b5cbba1c45e95a446f42b39a0e08b53e19813e9368af117ea585f7302a5", "staging-p1 changed"
assert r2sums == "98739bfbe7c6e3485c3604f408bf32494345d956b2b52adcd98ba91b8694ea4f", "staging-p1-r2 changed"
for f in sorted(glob.glob(os.path.join(KIT, "source", "*.py"))): shutil.copy2(f, os.path.join(S, "source", os.path.basename(f)))
for n in ("skeleton.json", "lods.json", "root-track.json", "fbx-roundtrip.json"): shutil.copy2(os.path.join(RUN, "verify", n), os.path.join(S, "reports", n))
for src, dst in (("r3-weights.json", "weight-repair.json"), ("skin-repair-check.json", "skin-repair-check.json"), ("fbx-diff-r2-r3.json", "fbx-diff-r2-r3.json"),
                 ("generator-rebuild-check.json", "generator-rebuild-check.json")): shutil.copy2(os.path.join(RUN, "data", src), os.path.join(S, "reports", dst))
CARRIED = ["fbx/engineer_idle.fbx", "fbx/engineer_walk.fbx", "fbx/engineer_wait.fbx", "textures/T_Engineer_BaseColor.png", "textures/T_Engineer_Normal.png", "textures/T_Engineer_ORM.png",
           "reports/model-report.json", "reports/texture-report.json", "reports/transform-comparison.json"]
for rel in CARRIED:
    dst = os.path.join(S, rel)
    if not os.path.exists(dst): shutil.copy2(os.path.join(S2, rel), dst)
    assert sha(dst) == sha(os.path.join(S2, rel)), rel
# ---------------------------------------------------------------- r3 animation bounds / foot slide (same field names as r1 / r2)
AN2 = J(os.path.join(S2, "reports", "animation-bounds-footslide.json")); CK = J(os.path.join(S, "reports", "skin-repair-check.json"))
AN3 = {"revision": "r3", "source": "numpy linear blend skinning of the r3 source on every frame (g006_r3check.py, checked against Blender's armature modifier), "
       "definitions of g006_anim.py; clip-only fields (timing, speed, IK, FK, loop) carried from r2 because skeleton and actions are unchanged",
       "fps": AN2["fps"], "walkParams": AN2["walkParams"], "heelContactRestCm": AN2["heelContactRestCm"], "clips": {}}
for c, v in AN2["clips"].items():
    e3 = CK["envelope"][c]["r3"]; fs = CK["footSlide"][c]["r3"]
    AN3["clips"][c] = {**{k: v[k] for k in ("frames", "durationS", "loop", "lastFrameEqualsFirstCm", "travelSpeedCmPerS", "strideCm", "ikStretchMaxCm", "fkVsBlenderMaxErrM")},
                       "maxRadialCmLOD0": e3["maxRadialCmPerLOD"][0], "maxRadialCmPerLOD": e3["maxRadialCmPerLOD"], "farthestVertexLOD0": e3["farthestVertexLOD0"],
                       "maxRadialCmByPart": e3["maxRadialCmByPartLOD0"], "boundsMinCm": e3["boundsMinCmPerLOD"][0], "boundsMaxCm": e3["boundsMaxCmPerLOD"][0],
                       "boundsMinCmPerLOD": e3["boundsMinCmPerLOD"], "boundsMaxCmPerLOD": e3["boundsMaxCmPerLOD"], "depthCmPerLOD": e3["depthCmPerLOD"], "widthCmPerLOD": e3["widthCmPerLOD"],
                       "lowestPointCm": e3["lowestPointCmLOD0"], "footSlide": fs, "radialPerFrameCm": e3["radialPerFrameCmPerLOD"][0], "radialPerFrameCmPerLOD": e3["radialPerFrameCmPerLOD"]}
json.dump(AN3, open(os.path.join(S, "reports", "animation-bounds-footslide.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
SK, LO, RT, RTR, WR, FD, GR = (J(os.path.join(S, "reports", n)) for n in ("skeleton.json", "lods.json", "fbx-roundtrip.json", "root-track.json", "weight-repair.json", "fbx-diff-r2-r3.json",
                                                                            "generator-rebuild-check.json"))
# ---------------------------------------------------------------- checks
B = C["budgets"]; VE = C["visualEnvelope"]; fails = []
if sorted(b["name"] for b in SK["hierarchy"]) != sorted(C["skeleton"]["requiredBones"]): fails.append("bone set")
if any(abs(SK["rootRestMatrixBlender"][i][j] - (1.0 if i == j else 0.0)) > 1e-6 for i in range(4) for j in range(4)): fails.append("root rest not identity")
for i, n in enumerate(("SK_Engineer_LOD0", "SK_Engineer_LOD1", "SK_Engineer_LOD2")):
    L = LO[n]
    if L["triangles"] > B["lodTrianglesMax"][i] or len(L["materialSlots"]) > B["materialSlotsMax"] or L["maxInfluences"] > 4 or L["verticesWithoutWeights"]: fails.append(n)
    if abs(L["heightCm"] - 174.03) > 0.1: fails.append(n + " height")
    w = WR["lods"][n]
    if not (w["meshUnchanged"] and w["unchangedVerticesBitIdentical"] and w["maxInfluences"] <= 4 and w["diagnosticBackRegion"]["limbWeightSumMaxR3"] <= 1e-4): fails.append(n + " weight repair")
if not (WR["skeletonUnchanged"] and WR["actionsUnchanged"]): fails.append("skeleton / actions")
if not (RT["allFilesSameSkeleton"] and RT["allImportedArmaturesIdentity"]): fails.append("round trip skeleton / armature transform")
for fn, r in RT["files"].items():
    raw = r["raw"]
    if raw["globalSettings"]["UnitScaleFactor"] != 1.0 or raw["lclFileUnits"]["root"] != {"Lcl Translation": [0.0, 0.0, 0.0], "Lcl Rotation": [0.0, 0.0, 0.0], "Lcl Scaling": [1.0, 1.0, 1.0]}: fails.append(fn + " unit / root")
    if not r["rootIsTopBone"]: fails.append(fn + " top bone")
    if fn.startswith("SK_") and (r["vertexMaxErrCm"] > 1e-3 or r["weightMaxDiff"] > 1e-4 or r["restHeadMaxErrCm"] > 1e-3): fails.append(fn + " round trip")
    if not fn.startswith("SK_") and (r["animatedHeadMaxErrCm"] > 1e-2 or not r["frameCountEqual"] or raw["animationStacks"] != 1): fails.append(fn + " animation round trip")
for c, r in RTR.items():
    d = r["rootMaxDeviationFromRest"]
    if d["translationCm"] > 0.01 or d["rotationDeg"] > 0.01 or d["scale"] > 1e-5: fails.append(c + " root track")
if not CK["pass"]: fails.append("skin repair check %s" % [k for k, v in CK["criteria"].items() if not v])
if not FD["pass"]: fails.append("raw FBX diff")
if not GR["pass"]: fails.append("generator rebuild")
for c in ("engineer_idle", "engineer_wait"):
    if max(AN3["clips"][c]["depthCmPerLOD"]) > VE["standingBodyDepthMaxCm"]: fails.append(c + " standing depth")
if any(max(AN3["clips"][c]["maxRadialCmPerLOD"]) > VE["idleWalkRadialExtentMaxCm"] for c in AN3["clips"]): fails.append("radial 30")
if fails: raise SystemExit("PACKAGE R3 CHECK FAILED: %s" % fails)
# ---------------------------------------------------------------- manifest
FILES = sorted(os.path.relpath(p, S).replace("\\", "/") for p in glob.glob(os.path.join(S, "**", "*"), recursive=True) if os.path.isfile(p))
FILES = [f for f in FILES if f not in ("manifest.json", "FILELIST.txt", "SHA256SUMS.txt")]
DEF = {n: {c: {"probeEdgeCm": {k: CK["deformation"][n][c][t]["probeEdgeCm"] for k, t in (("r2", "r2"), ("r3", "r3"))},
               "backRegionEdgesR3": CK["deformation"][n][c]["r3"]["backRegionEdges"],
               "changedAreaEdges": {"r2": CK["deformation"][n][c]["r2"]["changedAreaEdges"], "r3": CK["deformation"][n][c]["r3"]["changedAreaEdges"]},
               "wholeMeshFoldIncreaseMaxDeg": {"r2": CK["deformation"][n][c]["r2"]["wholeMesh"]["foldIncreaseMaxDeg"], "r3": CK["deformation"][n][c]["r3"]["wholeMesh"]["foldIncreaseMaxDeg"]}}
           for c in CK["deformation"][n]} for n in CK["deformation"]}
MAN = {"request": "ART-GP-006-NPC engineer, MAIN216 repair E216-01 only: torso skin weights of the three LODs (back centre followed upperarm / thigh)",
       "author": "Claude", "date": "2026-10-28", "kind": "candidate", "revision": "r3",
       "supersedes": {"package": "staging-p1-r2", "sha256sums": r2sums, "status": "frozen, untouched"}, "earlier": {"package": "staging-p1", "sha256sums": r1sums, "status": "frozen, untouched"},
       "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-006-NPC-engineer-v1.json", "sha256": sha(CONTRACT)},
       "status": "candidate for Codex acceptance; nothing written into Unreal, Unity, saves or frozen packages; no collision or physics asset exported",
       "unrealVerified": False, "gpuVerified": False, "installed": False,
       "fix": {"id": "E216-01",
               "cause": "The body cage is a coarse box; the nearest-bone-segment rule gave its back-side corners (-14.3, +-17.4, 117.7) 100% upperarm and its waist corners 50% thigh, and subdivision "
                        "spread these weights over the whole back (back centre 57% upperarm + 14% thigh, LOD2 vertex 570 100% upperarm). With the arms lowered 37-51 deg from the A pose the back centre followed the arms.",
               "change": "Weights only, on the body shell between the belt and the collar (g006_weights.py via g006_r3.py on the frozen r2 source): trunk on pelvis / spine_01 / spine_02 by height plus a "
                         "clavicle share on the upper sides; harmonic armhole blend from the torso wall to the upper-arm tube; arm tube from 4-12 cm past the shoulder joint keeps its r2 weights.",
               "unchanged": "vertex positions, topology, vertex order, UVs, normals, face zones / shells, materials, textures, 22-bone skeleton, bind pose, root, units, every action and clip FBX, "
                            "47.89 cm/s walk; all weights outside the trunk band bit for bit",
               "generator": "g006_model.py now calls the same correction after limit / normalise; a fresh rebuild reproduces the r3 weights (generator-rebuild-check.json)"},
       "decisionsApplied": {"walkSpeedCmPerS": 47.89, "walkCycleS": 1.0, "walkRadialLimitCm": 30, "walkDepthAccepted": True, "standingDepthLimitAppliesTo": ["engineer_idle", "engineer_wait"],
                            "contactAnimations": "not made (hand_r socket / device contact after 3B)", "fingerBones": False, "bindPoseWarning": "recorded by Codex; no re-export just for it"},
       "weightRepair": {n: {k: WR["lods"][n][k] for k in ("vertices", "bodyVertices", "changedVertices", "maxInfluences", "weightSumAbsErrMax", "diagnosticBackRegion")} for n in WR["lods"]},
       "weightRegions": {n: {k: CK["weights"][n][k] for k in ("changedZRangeCm", "byRegion", "upperArmTube")} for n in CK["weights"]},
       "deformation": DEF, "criteria": CK["criteria"],
       "envelope": {c: {v: {k: CK["envelope"][c][v][k] for k in ("maxRadialCmPerLOD", "depthCmPerLOD", "widthCmPerLOD")} for v in ("r2", "r3")} for c in CK["envelope"]},
       "footSlide": {c: CK["footSlide"][c]["r3"] for c in CK["footSlide"]}, "footSlideBootVerticesMaxDiffR2R3Cm": CK["footSlideBootVerticesMaxDiffR2R3Cm"],
       "fbxDiff": {fn: {"byCategory": v["byCategory"], "onlyAllowedDifferences": v["onlyAllowedDifferences"]} for fn, v in FD["files"].items()},
       "fbxSettings": {"axisForward": "-Y", "axisUp": "Z", "unitScaleFactor": 1.0, "fileToUeCm": [1, -1, 1], "addLeafBones": False, "armatureNodeType": "NULL"},
       "lods": {n: {k: LO[n][k] for k in ("triangles", "vertices", "materialSlots", "heightCm", "boundsMinCm", "boundsMaxCm", "maxInfluences")} for n in LO},
       "carriedOverByteIdentical": CARRIED, "notCarried": {"previews/engineer_threequarter_idle_f000.png, previews/engineer_walk_gait_sheet.png": "show r2 skinning; replaced by the two r3 before / after sheets"},
       "rootTrack": RTR, "notYetAuthorized": C["firstDelivery"]["notYetAuthorized"], "protectedUntouched": C["delivery"]["protected"],
       "files": [{"path": f, "bytes": os.path.getsize(os.path.join(S, f)), "sha256": sha(os.path.join(S, f))} for f in FILES]}
json.dump(MAN, open(os.path.join(S, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ALL = FILES + ["manifest.json"]
with open(os.path.join(S, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL: fh.write("%s\t%d\n" % (f, os.path.getsize(os.path.join(S, f))))
with open(os.path.join(S, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL + ["FILELIST.txt"]: fh.write("%s  %s\n" % (sha(os.path.join(S, f)), f))
bad = [l for l in open(os.path.join(S, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines() if sha(os.path.join(S, l[66:])) != l[:64]]
print("PACKAGE_G006_R3", "files", len(ALL) + 2, "hash mismatches", len(bad), "SHA256SUMS", sha(os.path.join(S, "SHA256SUMS.txt")),
      "r1 untouched", sha(os.path.join(S1, "SHA256SUMS.txt")) == r1sums, "r2 untouched", sha(os.path.join(S2, "SHA256SUMS.txt")) == r2sums)
