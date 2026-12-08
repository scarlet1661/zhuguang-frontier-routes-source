# ART-FUT-DETAIL-01 console-shell-v1-r3 (Claude, MAIN-199): assemble and seal the r3 staging (repaired B LOD0 / LOD1).
# Only new files are delivered. Runtime files that did not change are referenced by path and SHA-256 in data/references.json (A FBX,
# B LOD2 FBX and the six textures, v1 bytes); the bases the repair started from are referenced the same way (r1 B LOD0 FBX + r1 .blend,
# r2 B LOD1 FBX + r2 .blend). Writes nothing outside <staging>.
#   python make_package.py assemble <r3 dir> <staging> <v1 staging> <r1 staging> <r2 staging>   (refuses a non-empty staging)
#   python make_package.py seal <staging> <v1 staging> <r1 staging> <r2 staging> <unreal lab dir> (manifest.json, FILELIST.txt, SHA256SUMS.txt)
import sys, os, json, shutil, hashlib, glob, datetime, csv
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
CONTRACT = "Automation/Evidence/Release-20261027/console-shell-art-contract.json"
V1REFS = ["fbx/SM_ConsoleShell_A.fbx", "fbx/SM_ConsoleShell_B_LOD2.fbx"] + ["textures/T_ConsoleShell_%s_%s.png" % (v, k) for v in ("A", "B") for k in ("BaseColor", "Normal", "ORM")]
BASES = {"r1": ["fbx/SM_ConsoleShell_B_LOD0.fbx", "blend/ConsoleShell_v1_r1.blend"], "r2": ["fbx/SM_ConsoleShell_B_LOD1.fbx", "blend/ConsoleShell_v1_r2.blend"]}
PKG = {"v1": "ART-FUT-DETAIL-01-console-shell-v1", "r1": "ART-FUT-DETAIL-01-console-shell-v1-r1", "r2": "ART-FUT-DETAIL-01-console-shell-v1-r2"}
mode = sys.argv[1]
if mode == "assemble":
    R3, ST, V1, R1, R2 = sys.argv[2:7]; W = os.path.join(R3, "work"); P = os.path.join(W, "out", "patch1")
    if os.path.exists(ST) and os.listdir(ST): sys.exit("staging exists and is not empty, refusing to overwrite: " + ST)
    def cp(src, rel): dst = os.path.join(ST, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
    for f in sorted(glob.glob(os.path.join(R3, "source", "*.py"))): cp(f, "source/" + os.path.basename(f))
    for n in ("SM_ConsoleShell_B_LOD0", "SM_ConsoleShell_B_LOD1"): cp(os.path.join(P, "fbx", n + ".fbx"), "fbx/%s.fbx" % n)
    for f in ("patch-report.json", "r3-evidence.json", "face-quality.json", "uv-continuity.json", "export-check.json", "trace-changed.json"): cp(os.path.join(P, "data", f), "data/" + f)
    for f in sorted(glob.glob(os.path.join(P, "cmp", "*.json"))):
        if "arrays-test" not in os.path.basename(f): cp(f, "data/controls/" + os.path.basename(f))
    cp(os.path.join(W, "out", "plan-analysis.json"), "data/plan-from-raw-fbx.json")
    cp(os.path.join(W, "out", "render-diff.json"), "data/render-diff.json")
    for t in ("r1", "r2", "r3"):
        cp(os.path.join(W, "out", "render", t, "render-log.json"), "data/render-log-%s.json" % t)
        for f in sorted(glob.glob(os.path.join(W, "out", "render", t, "*.png"))): cp(f, "previews/raw/%s/%s" % (t, os.path.basename(f)))
    for f in sorted(glob.glob(os.path.join(W, "out", "boards", "*.png"))): cp(f, "previews/" + os.path.basename(f))
    for f in sorted(glob.glob(os.path.join(W, "logs", "*.log"))): cp(f, "data/logs/" + os.path.basename(f))
    ev = json.load(open(os.path.join(P, "data", "r3-evidence.json"), encoding="utf-8"))
    for name, m in ev["meshes"].items():                 # readable face map: old raw FBX face -> new raw FBX face
        with open(os.path.join(ST, "data", "face-map-%s.csv" % name[-4:]), "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n"); w.writerow(["oldFace", "status", "newFace", "site", "uvDiffOnUnchanged", "maxCornerNormalChangeDeg"])
            for i in sorted(m["faceMapRows"], key=int):
                r = m["faceMapRows"][i]; w.writerow([i, r["status"], r.get("new", ""), r.get("site", ""), r.get("uvDiff", ""), r.get("normalChangeDeg", "")])
    refs = {"note": "unchanged runtime bytes are referenced, not copied: A, B LOD2 and the six textures from v1. The repair bases (r1 B LOD0, r2 B LOD1 and their .blend) are referenced too; they are not runtime files of r3.",
            "runtime": {"package": "Starship-Interior/artifacts/gameplay-art/%s/staging" % PKG["v1"], "sha256sums": sha(os.path.join(V1, "SHA256SUMS.txt")),
                        "files": {r: {"sha256": sha(os.path.join(V1, r)), "bytes": os.path.getsize(os.path.join(V1, r))} for r in V1REFS}},
            "bases": {k: {"package": "Starship-Interior/artifacts/gameplay-art/%s/staging" % PKG[k], "sha256sums": sha(os.path.join(base, "SHA256SUMS.txt")),
                          "files": {r: {"sha256": sha(os.path.join(base, r)), "bytes": os.path.getsize(os.path.join(base, r))} for r in BASES[k]}} for k, base in (("r1", R1), ("r2", R2))}}
    json.dump(refs, open(os.path.join(ST, "data", "references.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ASSEMBLED", ST)
elif mode == "seal":
    ST, V1, R1, R2, LAB = sys.argv[2:7]; base = {"v1": V1, "r1": R1, "r2": R2}
    con = json.load(open(os.path.join(LAB, CONTRACT), encoding="utf-8"))
    ref = {k: {"expected": v, "actual": sha(os.path.join(LAB, k)), "match": sha(os.path.join(LAB, k)) == v} for k, v in con["referenceHashes"].items()}
    refs = json.load(open(os.path.join(ST, "data", "references.json"), encoding="utf-8"))
    refs_ok = all(sha(os.path.join(V1, r)) == d["sha256"] for r, d in refs["runtime"]["files"].items()) and sha(os.path.join(V1, "SHA256SUMS.txt")) == refs["runtime"]["sha256sums"] and \
              all(sha(os.path.join(base[k], r)) == d["sha256"] for k, b in refs["bases"].items() for r, d in b["files"].items()) and \
              all(sha(os.path.join(base[k], "SHA256SUMS.txt")) == b["sha256sums"] for k, b in refs["bases"].items())
    ec = json.load(open(os.path.join(ST, "data", "export-check.json"), encoding="utf-8")); fq = json.load(open(os.path.join(ST, "data", "face-quality.json"), encoding="utf-8"))["meshes"]
    ev = json.load(open(os.path.join(ST, "data", "r3-evidence.json"), encoding="utf-8")); be = json.load(open(os.path.join(ST, "data", "controls", "blend-export-check.json"), encoding="utf-8"))
    files = sorted(os.path.relpath(p, ST).replace("\\", "/") for p in glob.glob(os.path.join(ST, "**", "*"), recursive=True)
                   if os.path.isfile(p) and os.path.basename(p) not in ("manifest.json", "FILELIST.txt", "SHA256SUMS.txt"))
    man = {"task": "ART-FUT-DETAIL-01-console-shell-v1-r3", "request": "MAIN-199", "author": "Claude", "createdAt": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
           "basedOn": {"v1": refs["runtime"]["sha256sums"], "r1": refs["bases"]["r1"]["sha256sums"], "r2": refs["bases"]["r2"]["sha256sums"]}, "frozen": ["v1", "r1", "r2"],
           "status": "merged repair of the confirmed micro triangles: B LOD0 (r1 raw faces 233 / 573 / 976 and adjacent bevel ends) and B LOD1 (r2 raw face 294 = r1 face 281); r2 centre seam kept",
           "unrealVerified": False, "installed": False, "gpuVerified": False, "performanceMeasured": False, "nativeInstallAllowed": False, "noGpu": True, "collisionInCandidate": "none",
           "runtimeSet": {"SM_ConsoleShell_A": "v1 (referenced)", "SM_ConsoleShell_B_LOD0": "r3 fbx/", "SM_ConsoleShell_B_LOD1": "r3 fbx/", "SM_ConsoleShell_B_LOD2": "v1 (referenced)", "textures": "v1 (referenced)"},
           "changed": ["fbx/SM_ConsoleShell_B_LOD0.fbx", "fbx/SM_ConsoleShell_B_LOD1.fbx", "blend/ConsoleShell_v1_r3.blend"],
           "unchangedReferenced": {"file": "data/references.json", "allMatch": refs_ok},
           "editableSourceExportsDeliveredFbx": {k: v["allEqual"] for k, v in be.items()},
           "dropSimulation": {n[-4:]: {"old": m["dropSimulation"]["old"]["dropped"], "new": m["dropSimulation"]["new"]["dropped"], "openEdgesNew": m["dropSimulation"]["new"]["openEdgesAfterWeld"]} for n, m in ev["meshes"].items()},
           "dropSimulationCalibration": {k: v["dropped"] for k, v in ev["calibrationOnR1"].items()},
           "contract": {"path": "Starship-Unreal-Lab/" + CONTRACT, "sha256": sha(os.path.join(LAB, CONTRACT))}, "referenceHashes": ref,
           "checks": {"pass": ec["pass"], "failures": ec["failures"], "file": "data/export-check.json"},
           "faceQuality": {k: {x: fq[k][x] for x in ("triangles", "microTrianglesBelow001mm2", "aspectOver1000", "maxAspect")} for k in fq},
           "items": len(files) + 2, "files": files + ["FILELIST.txt", "manifest.json"]}
    json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    allf = files + ["manifest.json"]
    open(os.path.join(ST, "FILELIST.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s\t%d\n" % (f, os.path.getsize(os.path.join(ST, f))) for f in allf))
    allf = sorted(allf + ["FILELIST.txt"])
    open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(os.path.join(ST, f)), f) for f in allf))
    print("SEALED", len(allf), "files +SHA256SUMS", sha(os.path.join(ST, "SHA256SUMS.txt")), "contract refs", all(r["match"] for r in ref.values()), "refs", refs_ok)
