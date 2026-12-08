# ART-FUT-DETAIL-01 console-shell handover after MAIN-201 (Claude): read-only. Re-verifies the four frozen packages (v1 / r1 / r2 / r3),
# hashes every file the handover points to (runtime files, Codex evidence, Codex's isolated candidate assets, the production asset that
# stays the rollback) and writes handover.json. Copies nothing, edits nothing outside <out json>. Adds one derived item that no package
# had: LOD screen-size estimates from the existing LOD pixel analysis (MAIN-195) and the B LOD0 bounds; an estimate, not a setting.
# Usage: python build_handover.py <repo root> <out json>
import sys, os, json, hashlib, math
import numpy as np
ROOT, OUTP = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
GA = os.path.join(ROOT, "Starship-Interior", "artifacts", "gameplay-art"); LAB = os.path.join(ROOT, "Starship-Unreal-Lab")
sys.path.insert(0, os.path.join(GA, "ART-FUT-DETAIL-01-console-shell-v1-r3", "staging", "source")); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def rel(p): return os.path.relpath(p, ROOT).replace("\\", "/")
def ref(p): return {"path": rel(p), "sha256": sha(p), "bytes": os.path.getsize(p)}
PK = {k: os.path.join(GA, "ART-FUT-DETAIL-01-console-shell-" + k, "staging") for k in ("v1", "v1-r1", "v1-r2", "v1-r3")}
out = {"task": "ART-FUT-DETAIL-01 console-shell handover after MAIN-201", "author": "Claude", "copiesNothing": True, "frozen": {}}
for k, st in PK.items():
    L = open(os.path.join(st, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines()
    bad = [l[66:] for l in L if sha(os.path.join(st, l[66:])) != l[:64]]
    n = sum(len(fs) for _, _, fs in os.walk(st))
    out["frozen"][k] = {"staging": rel(st), "sha256sums": sha(os.path.join(st, "SHA256SUMS.txt")), "entries": len(L), "filesOnDisk": n, "changed": bad}
    assert not bad and n == len(L) + 1, (k, bad, n, len(L))
# acceptance status (Codex's own records, referenced)
EV = os.path.join(LAB, "Automation", "Evidence"); RUN = os.path.join(EV, "ConsoleR3-20261027", "20261027-194224-d2bae466")
rv = json.load(open(os.path.join(EV, "ConsoleR3-20261027", "review.json"), encoding="utf-8"))
out["acceptance"] = {"stage": rv["stage"], "cpuAccepted": rv["cpuAccepted"], "nativeAccepted": rv["nativeAccepted"], "gpuVerified": rv["gpuVerified"], "installed": rv["installed"],
                     "sourceChecks": rv["sourceChecks"], "nativeChecks": rv["nativeChecks"], "codexNext": rv["next"],
                     "evidence": {k: ref(p) for k, p in (("review", os.path.join(EV, "ConsoleR3-20261027", "review.json")),
                                                          ("payloadReview", os.path.join(EV, "ConsoleR3-20261027", "payload-review.json")),
                                                          ("nativeFaceDiff", os.path.join(EV, "ConsoleR3-20261027", "native-face-diff.json")),
                                                          ("locality", os.path.join(EV, "ConsoleR3-20261027", "locality.json")),
                                                          ("importResult", os.path.join(RUN, "import-result.json")), ("reloadResult", os.path.join(RUN, "reload-result.json")),
                                                          ("runStatus", os.path.join(RUN, "status.json")), ("assets", os.path.join(RUN, "assets.json")),
                                                          ("r3Receipt", os.path.join(EV, "MedicineShipping-20261027", "r3-receipt.json")),
                                                          ("r1NativeRejection", os.path.join(EV, "ConsoleR1-20261027", "review.json")))}}
# install correspondence: runtime file -> Codex isolated candidate asset; the production asset stays the rollback
assets = json.load(open(os.path.join(RUN, "assets.json"), encoding="utf-8")); CAND = os.path.join(LAB, "Staging", "Console201", "20261027-194224-d2bae466")
imp = json.load(open(os.path.join(RUN, "import-result.json"), encoding="utf-8")); impm = {m["name"]: m for m in imp["meshes"]}
RUNTIME = [("SM_ConsoleShell_A", "v1", "fbx/SM_ConsoleShell_A.fbx", "A variant (original geometry, new UV0 / material); alternative, not the B LOD chain"),
           ("SM_ConsoleShell_B_LOD0", "v1-r3", "fbx/SM_ConsoleShell_B_LOD0.fbx", "B LOD0"), ("SM_ConsoleShell_B_LOD1", "v1-r3", "fbx/SM_ConsoleShell_B_LOD1.fbx", "B LOD1"),
           ("SM_ConsoleShell_B_LOD2", "v1", "fbx/SM_ConsoleShell_B_LOD2.fbx", "B LOD2 (original 112-triangle shape)")]
rows = []
for name, pk, f, role in RUNTIME:
    ua = "Content/Console198/Meshes/%s.uasset" % name; up = os.path.join(CAND, ua.replace("/", os.sep))
    rows.append({"name": name, "role": role, "file": ref(os.path.join(PK[pk], f)), "package": pk,
                 "codexCandidateAsset": {"path": ua, "sha256Recorded": assets.get(ua), "sha256Now": sha(up) if os.path.exists(up) else None},
                 "nativeImport": {k: impm[name][k] for k in ("triangles", "uvChannels", "collisions", "material", "recomputeNormals", "recomputeTangents") if k in impm[name]}})
for v in ("A", "B"):
    for t in ("BaseColor", "Normal", "ORM"):
        name = "T_ConsoleShell_%s_%s" % (v, t); ua = "Content/Console198/Textures/%s.uasset" % name; up = os.path.join(CAND, ua.replace("/", os.sep))
        rows.append({"name": name, "role": "%s texture (%s)" % (v, t), "file": ref(os.path.join(PK["v1"], "textures", name + ".png")), "package": "v1",
                     "codexCandidateAsset": {"path": ua, "sha256Recorded": assets.get(ua), "sha256Now": sha(up) if os.path.exists(up) else None}})
con = json.load(open(os.path.join(LAB, "Automation", "Evidence", "Release-20261027", "console-shell-art-contract.json"), encoding="utf-8"))
prod = {k: {"expected": h, "now": sha(os.path.join(LAB, k)), "unchanged": sha(os.path.join(LAB, k)) == h} for k, h in con["referenceHashes"].items()}
out["install"] = {"runtimeSet": rows, "productionTarget": con["nativeAsset"], "productionInstalled": False,
                  "rollback": {"note": "production still uses the original asset; nothing was replaced, so rollback = keep / restore these bytes", "hashes": prod},
                  "existingReferences": {k: ref(p) for k, p in (("textureAndSlotSettings", os.path.join(PK["v1"], "data", "slots-params.json")),
                                                                ("v1Readme", os.path.join(PK["v1"], "README.md")), ("r3Readme", os.path.join(PK["v1-r3"], "README.md")),
                                                                ("r3References", os.path.join(PK["v1-r3"], "data", "references.json")),
                                                                ("r3FaceMapLOD0", os.path.join(PK["v1-r3"], "data", "face-map-LOD0.csv")),
                                                                ("r3FaceMapLOD1", os.path.join(PK["v1-r3"], "data", "face-map-LOD1.csv")),
                                                                ("r3RenderDiff", os.path.join(PK["v1-r3"], "data", "render-diff.json")),
                                                                ("r3EditableSource", os.path.join(PK["v1-r3"], "blend", "ConsoleShell_v1_r3.blend")),
                                                                ("r3BlendReexportCheck", os.path.join(PK["v1-r3"], "data", "controls", "blend-export-check.json")),
                                                                ("lodContinuityV1", os.path.join(GA, "ART-FUT-DETAIL-01-console-shell-v1", "work", "lod-continuity", "lod-continuity.json")),
                                                                ("contract", os.path.join(LAB, "Automation", "Evidence", "Release-20261027", "console-shell-art-contract.json")))},
                  "notForInstall": {"v1-r1": "B LOD0/LOD1 natively rejected (ConsoleR1 review)", "v1-r2": "evidence + LOD1 candidate; its LOD1 is the base of r3, its .blend LOD0 is not a runtime mesh"}}
# LOD screen-size estimate (Unreal ComputeBoundsScreenSize: 2 * max(P00, P11) / 2 * R / d), horizontal FOV 76 deg at 16:9, 1080p
m = model_mesh(os.path.join(PK["v1-r3"], "fbx", "SM_ConsoleShell_B_LOD0.fbx"), "SM_ConsoleShell_B_LOD0")
V = np.array(m["vertices"]) * 100; c = (V.min(0) + V.max(0)) / 2; R = float(np.linalg.norm(V - c, axis=1).max())
p00 = 1 / math.tan(math.radians(38)); p11 = p00 * 16 / 9; k = max(p00, p11) * R      # screen size = k / d (d in cm)
px = lambda d: d * math.tan(math.radians(76.0) / 1920)     # cm per pixel at distance d: MAIN-195's model (1 px = d x 0.000691), ~18 % more conservative than the screen-centre pinhole pixel
feat = {"wing groove width 0.3 cm (geometry on LOD0 only)": 0.3, "bevel offset 0.25 cm (LOD0 2 segments, LOD1 1, LOD2 none)": 0.25, "groove depth 0.2 cm": 0.2}
out["lodScreenSizeEstimate"] = {
    "status": "estimate only, not a setting; Codex decides and verifies dynamic LOD on GPU",
    "assumptions": "horizontal FOV 76 deg (ArtRequests seat camera), 16:9, 1920 x 1080; bounds sphere of B LOD0 from its vertices; 1 px = distance x 0.000691 as in MAIN-195",
    "sphereRadiusCm": round(R, 2), "screenSizeTimesDistanceCm": round(k, 1),
    "seatEyeDistanceCm": round(float(np.linalg.norm(np.array([725, 0, 187]) - c * [1, -1, 1])), 1),
    "seatEyeScreenSize": round(k / float(np.linalg.norm(np.array([725, 0, 187]) - c * [1, -1, 1])), 2),
    "featureOnePixelDistanceCm": {f: round(w / px(1), 1) for f, w in feat.items()},
    "suggestedStart": {"LOD1": {"screenSize": 1.0, "distanceCm": round(k / 1.0, 0), "why": "wing grooves (LOD0-only geometry) under 1 px beyond ~4.3 m"},
                       "LOD2": {"screenSize": 0.5, "distanceCm": round(k / 0.5, 0), "why": "LOD2 drops grooves and bevels; at 0.5 the 0.3 cm groove is ~0.5 px"}},
    "derivedFrom": ["MAIN-195 LOD pre-analysis (v1 work/lod-continuity)", "r2/r3 LOD1-vs-LOD0 seam renders (r3 data/render-diff.json)"]}
json.dump(out, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("HANDOVER", {k: (v["sha256sums"][:16], v["entries"], v["changed"]) for k, v in out["frozen"].items()}, "production unchanged", all(x["unchanged"] for x in prod.values()),
      "candidate assets match", all(r["codexCandidateAsset"]["sha256Recorded"] == r["codexCandidateAsset"]["sha256Now"] for r in rows), out["lodScreenSizeEstimate"]["sphereRadiusCm"],
      out["lodScreenSizeEstimate"]["screenSizeTimesDistanceCm"], out["lodScreenSizeEstimate"]["seatEyeScreenSize"], out["lodScreenSizeEstimate"]["featureOnePixelDistanceCm"])
