# ART-GP-007-P1 interceptor greybox v1 (Claude): assemble staging-p1 from work/out and the sources, refuse if any check failed or the
# package already exists, write manifest.json, FILELIST.txt (path TAB bytes, without the two list files) and SHA256SUMS.txt (every file
# except itself), then re-verify.  The frozen concept package and the K-01 dump are only hashed (before and after), never written.
# Usage: python package_g007.py <kit dir> <contract json> <concept staging dir> <k01 work dir>
import sys, os, json, shutil, hashlib, glob
KIT, CONTRACT, CONCEPT, K01 = sys.argv[1:5]; S = os.path.join(KIT, "staging-p1"); OUT = os.path.join(KIT, "work", "out")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def J(p): return json.load(open(p, encoding="utf-8"))
if os.path.exists(S): raise SystemExit("staging-p1 exists - delivered packages are frozen; refusing")
con_sums = sha(os.path.join(CONCEPT, "SHA256SUMS.txt")); k01 = {f: sha(os.path.join(K01, f)) for f in ("k01_tris.npz", "k01.json")}
SUM, RB = J(os.path.join(OUT, "reports", "summary.json")), J(os.path.join(OUT, "reports", "roundtrip-blender.json"))
if not SUM["allPass"] or not RB["pass"]: raise SystemExit("checks failed: %s" % [k for k, v in SUM["criteria"].items() if not v["pass"]] + ([] if RB["pass"] else ["blender reimport"]))
COPY = {"README.md": os.path.join(KIT, "work", "README.md"), "assembly.json": os.path.join(OUT, "data", "assembly.json"), "markers.json": os.path.join(OUT, "data", "markers.json"),
        "collision-proposal.json": os.path.join(OUT, "data", "collision-proposal.json"), "source/GP007_interceptor_grey.blend": os.path.join(OUT, "blend", "GP007_interceptor_grey.blend"),
        "reports/build-report.json": os.path.join(OUT, "data", "build-report.json"), "reports/design-vertices.npz": os.path.join(OUT, "data", "design.npz")}
for f in ("g007_geom.py", "g007_build.py", "g007_fbx.py", "g007_check.py", "g007_reimport.py", "g007_raster.py", "g007_sheets.py", "package_g007.py"): COPY["source/" + f] = os.path.join(KIT, "source", f)
for f in ("units-mesh.json", "bounds.json", "connections.json", "roundtrip-raw.json", "roundtrip-blender.json", "data-checks.json", "summary.json"): COPY["reports/" + f] = os.path.join(OUT, "reports", f)
for f in ("build.log", "check.log", "reimport.log"): COPY["reports/logs/" + f] = os.path.join(OUT, "logs", f)
for p in glob.glob(os.path.join(OUT, "fbx", "*.fbx")): COPY["fbx/" + os.path.basename(p)] = p
for p in glob.glob(os.path.join(OUT, "previews", "*.png")): COPY["previews/" + os.path.basename(p)] = p
for rel, src in COPY.items(): os.makedirs(os.path.dirname(os.path.join(S, rel)), exist_ok=True); shutil.copy2(src, os.path.join(S, rel))
C, A, UM, BO, DC, CN = J(CONTRACT), J(os.path.join(S, "assembly.json")), J(os.path.join(S, "reports", "units-mesh.json")), J(os.path.join(S, "reports", "bounds.json")), \
    J(os.path.join(S, "reports", "data-checks.json")), J(os.path.join(S, "reports", "connections.json"))
FILES = sorted(os.path.relpath(p, S).replace("\\", "/") for p in glob.glob(os.path.join(S, "**", "*"), recursive=True) if os.path.isfile(p))
MAN = {"request": "MAIN220 ART-GP-007-P1: importable component greybox of the stage-4 interceptor opponent, 12 m proportional scale sample", "author": "Claude", "date": "2026-10-29",
       "kind": "prototype greybox", "revision": "p1", **C["delivery"]["manifestFlags"],
       "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-007-interceptor-grey-v1.json", "sha256": sha(CONTRACT)},
       "reference": {"conceptPackage": "Starship-Interior/artifacts/gameplay-art/ART-GP-007-interceptor-concept/staging", "conceptSha256sums": con_sums, "status": "frozen, read only",
                     "k01Dump": {"dir": "Starship-Interior/artifacts/gameplay-art/ART-FUT-TRANSIT-01-concept/work", "sha256": k01, "use": "three-view sheet only, read only, not rescaled"}},
       "status": "prototype for Codex scale / part-boundary review; nothing written into Unreal, Unity, saves or any frozen package; no engine collision, sockets, LODs or textures",
       "coordinates": A["coordinates"], "scale": A["scale"], "closedBoundsCm": BO["closedPose"], "contractMaxClosedBoundsCm": C["scaleSample"]["maxClosedBoundsCm"],
       "fbxSettings": {"exporter": "Blender 5.2 export_scene.fbx", "axisForward": "-Y", "axisUp": "Z", "unitScaleFactor": 1.0, "fileToUeCm": [1, -1, 1], "modelNode": "Lcl T 0 / R (0,0,180) / S 1 = Blender's -Y-forward axis convention",
                       "triangulated": True, "smoothing": "EDGE (sharp above 35 deg)", "tangents": False, "uv": "UVMap box projection, 1 UV = 1 m (import hygiene only, no textures)"},
       "components": {cid: {"fbx": c["fbx"], "triangles": UM["components"][cid]["triangles"], "shells": len(UM["components"][cid]["shells"]), "translationCm": c["localTransform"]["translationCm"],
                            "pivot": c["pivot"], "materials": c["materials"], "attachedTo": c["attachedTo"]} for cid, c in A["components"].items()},
       "totals": UM["totals"], "trianglesLimit": C["deliverable"]["maxTotalTrianglesLOD0"], "hinges": A["hinges"], "openCandidate": DC["openCandidate"],
       "checks": {"cpu": {k: v["pass"] for k, v in SUM["criteria"].items()}, "cpuPassed": "%d/%d" % (SUM["passed"], SUM["total"]), "blenderReimport": RB["pass"],
                  "coplanarPairsChecked": CN["coplanar"]["coplanarPairs"], "coplanarHits": len(CN["coplanar"]["hits"])},
       "notAuthorizedRespected": C["deliverable"]["notAuthorized"], "deferredToCodex": C["validation"]["deferred"],
       "files": [{"path": f, "bytes": os.path.getsize(os.path.join(S, f)), "sha256": sha(os.path.join(S, f))} for f in FILES]}
json.dump(MAN, open(os.path.join(S, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ALL = FILES + ["manifest.json"]
with open(os.path.join(S, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL: fh.write("%s\t%d\n" % (f, os.path.getsize(os.path.join(S, f))))
with open(os.path.join(S, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL + ["FILELIST.txt"]: fh.write("%s  %s\n" % (sha(os.path.join(S, f)), f))
bad = [l for l in open(os.path.join(S, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines() if sha(os.path.join(S, l[66:])) != l[:64]]
print("PACKAGE_G007", "files", len(ALL) + 2, "hash mismatches", len(bad), "SHA256SUMS", sha(os.path.join(S, "SHA256SUMS.txt")),
      "concept untouched", sha(os.path.join(CONCEPT, "SHA256SUMS.txt")) == con_sums, "k01 untouched", all(sha(os.path.join(K01, f)) == h for f, h in k01.items()))
