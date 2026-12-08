# ART-GP-006-NPC engineer v1 r2 (Claude, MAIN214 E214-01): freeze staging-p1-r2. Copies the scripts, the re-run evidence (verify reports and
# the r1 -> r2 transform comparison) and, byte-identical, the evidence that the unit fix cannot change (animation bounds / foot slide, model and
# texture reports, the two CPU previews, the texture set). Checks everything again from the reports (fails loudly, never patches numbers),
# then writes manifest.json, FILELIST.txt (path TAB bytes, without the two list files) and SHA256SUMS.txt (every file except itself).
# Usage: python package_g006_r2.py <kit dir> <r2 work dir (work/out/r2)> <contract json>
import sys, os, json, shutil, hashlib, glob
KIT, RUN, CONTRACT = sys.argv[1], sys.argv[2], sys.argv[3]; S1 = os.path.join(KIT, "staging-p1"); S = os.path.join(KIT, "staging-p1-r2")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def J(p): return json.load(open(p, encoding="utf-8"))
C = J(CONTRACT); r1sums = sha(os.path.join(S1, "SHA256SUMS.txt"))
assert r1sums == "eb8a2b5cbba1c45e95a446f42b39a0e08b53e19813e9368af117ea585f7302a5", "staging-p1 changed"
for f in sorted(glob.glob(os.path.join(KIT, "source", "*.py"))): shutil.copy2(f, os.path.join(S, "source", os.path.basename(f)))
for n in ("skeleton.json", "lods.json", "root-track.json", "fbx-roundtrip.json"): shutil.copy2(os.path.join(RUN, "verify", n), os.path.join(S, "reports", n))
shutil.copy2(os.path.join(RUN, "transform-comparison.json"), os.path.join(S, "reports", "transform-comparison.json"))
CARRIED = ["reports/animation-bounds-footslide.json", "reports/model-report.json", "reports/texture-report.json", "previews/engineer_threequarter_idle_f000.png",
           "previews/engineer_walk_gait_sheet.png", "textures/T_Engineer_BaseColor.png", "textures/T_Engineer_Normal.png", "textures/T_Engineer_ORM.png"]
for rel in CARRIED:
    dst = os.path.join(S, rel)
    if not os.path.exists(dst): shutil.copy2(os.path.join(S1, rel), dst)
    assert sha(dst) == sha(os.path.join(S1, rel)), rel
SK, LO, RT, RTR, TC, AN = (J(os.path.join(S, "reports", n)) for n in ("skeleton.json", "lods.json", "fbx-roundtrip.json", "root-track.json", "transform-comparison.json",
                                                                     "animation-bounds-footslide.json"))
# ---------------------------------------------------------------- checks
B = C["budgets"]; ENV = C["visualEnvelope"]; fails = []
names = [b["name"] for b in SK["hierarchy"]]
if sorted(names) != sorted(C["skeleton"]["requiredBones"]): fails.append("bone set")
if any(abs(SK["rootRestMatrixBlender"][i][j] - (1.0 if i == j else 0.0)) > 1e-6 for i in range(4) for j in range(4)): fails.append("root rest not identity")
for i, n in enumerate(("SK_Engineer_LOD0", "SK_Engineer_LOD1", "SK_Engineer_LOD2")):
    L = LO[n]
    if L["triangles"] > B["lodTrianglesMax"][i] or len(L["materialSlots"]) > B["materialSlotsMax"] or L["maxInfluences"] > 4 or L["verticesWithoutWeights"]: fails.append(n)
    if abs(L["heightCm"] - 174.03) > 0.1: fails.append(n + " height")
if not (RT["allFilesSameSkeleton"] and RT["allImportedArmaturesIdentity"]): fails.append("round trip skeleton / armature transform")
for fn, r in RT["files"].items():
    raw = r["raw"]
    if raw["globalSettings"]["UnitScaleFactor"] != 1.0 or raw["lclFileUnits"]["root"] != {"Lcl Translation": [0.0, 0.0, 0.0], "Lcl Rotation": [0.0, 0.0, 0.0], "Lcl Scaling": [1.0, 1.0, 1.0]}: fails.append(fn + " unit / root")
    if not r["rootIsTopBone"]: fails.append(fn + " top bone")
    if fn.startswith("SK_") and (r["vertexMaxErrCm"] > 1e-3 or r["weightMaxDiff"] > 1e-4 or r["restHeadMaxErrCm"] > 1e-3): fails.append(fn + " round trip")
    if not fn.startswith("SK_"):
        if r["animatedHeadMaxErrCm"] > 1e-2 or not r["frameCountEqual"] or raw["animationStacks"] != 1: fails.append(fn + " animation round trip")
        for k, mm in raw["rootAnimationCurvesMinMaxCount"].items():
            if mm[:2] != ([1.0, 1.0] if "Scaling" in k else [0.0, 0.0]): fails.append(fn + " root curve " + k)
for c, r in RTR.items():
    d = r["rootMaxDeviationFromRest"]
    if d["translationCm"] > 0.01 or d["rotationDeg"] > 0.01 or d["scale"] > 1e-5 or r["pelvisTravelXMaxCm"] > 1e-6: fails.append(c + " root track")
if not TC["pass"]: fails.append("transform comparison")
if fails: raise SystemExit("PACKAGE R2 CHECK FAILED: %s" % fails)
# ---------------------------------------------------------------- manifest
FILES = sorted(os.path.relpath(p, S).replace("\\", "/") for p in glob.glob(os.path.join(S, "**", "*"), recursive=True) if os.path.isfile(p))
FILES = [f for f in FILES if f not in ("manifest.json", "FILELIST.txt", "SHA256SUMS.txt")]
r1man = J(os.path.join(S1, "manifest.json"))
fbxT = {fn: {"unitScaleFactor": {"r1": v["r1"]["UnitScaleFactor"], "r2": v["r2"]["UnitScaleFactor"]}, "rootLcl": {"r1": v["r1"]["root"], "r2": v["r2"]["root"]},
             "armatureLcl": v["r2"]["Armature"], "pelvisRestHeightCm": {"r1": v["r1"]["pelvisRestHeightCm"], "r2": v["r2"]["pelvisRestHeightCm"]}} for fn, v in TC["fbx"].items()}
MAN = {"request": "ART-GP-006-NPC engineer, MAIN214 repair E214-01 only: FBX units and root consistency (shared 22-bone skeleton, import scale 1, root T0 R0 S1)",
       "author": "Claude", "date": "2026-10-28", "kind": "candidate", "revision": "r2",
       "supersedes": {"package": "staging-p1", "sha256sums": r1sums, "status": "frozen, untouched"},
       "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-006-NPC-engineer-v1.json", "sha256": sha(CONTRACT)},
       "status": "candidate for Codex acceptance; nothing written into Unreal, Unity, saves or frozen packages; no collision or physics asset exported",
       "unrealVerified": False, "gpuVerified": False, "installed": False,
       "fix": {"id": "E214-01", "cause": "r1 exported metre data with FBX UnitScaleFactor 100 and a root bone pointing up (+90 deg X); Unreal put the x100 conversion and the root orientation into the skeletal mesh root but not into the clip roots.",
               "change": "Mechanical re-expression only (g006_cm.py): native centimetres in the source (scene unit scale 0.01; bone heads/tails, vertices and location keys x100), root bone rest = identity; export with unit factor exactly 1 (g006_export.py).",
               "unchanged": "bone orientations except root, hierarchy and names, weights, UVs, textures, materials, rotation keys, timing, 47.89 cm/s gait, envelopes"},
       "decisionsApplied": {"walkSpeedCmPerS": 47.89, "walkCycleS": 1.0, "walkRadialLimitCm": 30, "walkDepthCm54Accepted": True, "standingDepthLimitAppliesTo": ["engineer_idle", "engineer_wait"],
                            "contactAnimations": "not made (hand targets after 3B)", "fingerBones": False},
       "fbxSettings": {"axisForward": "-Y", "axisUp": "Z", "unitScaleFactor": 1.0, "fileToUeCm": [1, -1, 1], "addLeafBones": False, "armatureNodeType": "NULL",
                       "armatureNodeNote": "Null 'Armature' keeps Lcl Rotation Z 180 (axis conversion), as in r1 where Unreal showed no extra bone and root as top bone"},
       "fbxTransformTable": fbxT,
       "transformComparison": {k: TC[k] for k in ("restHeadMaxDiffCm", "restAxesMaxDiffNonRoot", "lodRestVertexMaxDiffCm", "lodRestHeightCm", "criteria", "pass")},
       "clipsUnchanged": {c: {k: v for k, v in r1man["clips"][c].items() if k in ("frames", "durationS", "travelSpeedCmPerS", "maxRadialCmPerLOD", "boundsMinCm", "boundsMaxCm")} for c in r1man["clips"]},
       "lods": {n: {k: LO[n][k] for k in ("triangles", "vertices", "materialSlots", "heightCm", "boundsMinCm", "boundsMaxCm", "maxInfluences")} for n in LO},
       "carriedOverByteIdentical": CARRIED, "rootTrack": RTR, "notYetAuthorized": C["firstDelivery"]["notYetAuthorized"], "protectedUntouched": C["delivery"]["protected"],
       "files": [{"path": f, "bytes": os.path.getsize(os.path.join(S, f)), "sha256": sha(os.path.join(S, f))} for f in FILES]}
json.dump(MAN, open(os.path.join(S, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ALL = FILES + ["manifest.json"]
with open(os.path.join(S, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL: fh.write("%s\t%d\n" % (f, os.path.getsize(os.path.join(S, f))))
with open(os.path.join(S, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL + ["FILELIST.txt"]: fh.write("%s  %s\n" % (sha(os.path.join(S, f)), f))
bad = [l for l in open(os.path.join(S, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines() if sha(os.path.join(S, l[66:])) != l[:64]]
print("PACKAGE_G006_R2", "files", len(ALL) + 2, "hash mismatches", len(bad), "SHA256SUMS", sha(os.path.join(S, "SHA256SUMS.txt")), "r1 untouched", sha(os.path.join(S1, "SHA256SUMS.txt")) == r1sums)
