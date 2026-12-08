# ART-FUT-DETAIL-01 console-shell-v1-r2 (Claude): assemble and seal the r2 staging (MAIN-198 evidence + LOD1 centre-seam candidate).
# Only new files are delivered; unchanged files are referenced by path and SHA-256 in data/references.json: A FBX, B LOD2 FBX and the six
# textures from v1, B LOD0 from r1. Writes nothing outside <staging>.
#   python make_package.py assemble <work out dir> <staging> <batch dir> <v1 staging> <r1 staging>   (refuses an existing staging)
#   python make_package.py seal <staging> <v1 staging> <r1 staging> <unreal lab dir>                  (manifest.json, FILELIST.txt, SHA256SUMS.txt)
import sys, os, json, shutil, hashlib, glob, datetime
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
CONTRACT = "Automation/Evidence/Release-20261027/console-shell-art-contract.json"
V1REFS = ["fbx/SM_ConsoleShell_A.fbx", "fbx/SM_ConsoleShell_B_LOD2.fbx"] + ["textures/T_ConsoleShell_%s_%s.png" % (v, k) for v in ("A", "B") for k in ("BaseColor", "Normal", "ORM")]
R1REFS = ["fbx/SM_ConsoleShell_B_LOD0.fbx"]
mode = sys.argv[1]
if mode == "assemble":
    WORK, ST, BATCH, V1, R1 = sys.argv[2:7]
    if os.path.exists(ST) and os.listdir(ST): sys.exit("staging exists and is not empty, refusing to overwrite: " + ST)
    def cp(src, rel): dst = os.path.join(ST, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
    for f in sorted(glob.glob(os.path.join(BATCH, "source", "*.py"))): cp(f, "source/" + os.path.basename(f))
    cp(os.path.join(WORK, "fbx", "SM_ConsoleShell_B_LOD1.fbx"), "fbx/SM_ConsoleShell_B_LOD1.fbx")
    for f in ("build-report.json", "face-quality.json", "uv-continuity.json", "export-check.json", "render-diff.json", "lod0-same-as-r1.json"): cp(os.path.join(WORK, "data", f), "data/" + f)
    for f in ("trace-r1.json", "pair-r1.json"): cp(os.path.join(BATCH, "work", "out", f), "data/item1-uv/" + f)
    cp(os.path.join(BATCH, "work", "out", "drop-candidates.json"), "data/native-drop/drop-candidates.json")
    cp(os.path.join(WORK, "previews", "render-log.json"), "data/render-log.json")
    for f in sorted(glob.glob(os.path.join(WORK, "previews", "*.png"))): cp(f, "previews/raw/" + os.path.basename(f))
    for f in sorted(glob.glob(os.path.join(WORK, "boards", "*.png"))): cp(f, "previews/" + os.path.basename(f))
    for f in ("final1.log", "final1-render-r1.log", "final1-render-r2.log"): cp(os.path.join(BATCH, "work", "logs", f), "data/logs/" + f)
    refs = {"note": "unchanged bytes, not copied: A, B LOD2 and the six textures from v1; B LOD0 from r1 (the r2 build rebuilt it identically, see data/lod0-same-as-r1.json)",
            "v1": {"staging": "Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-01-console-shell-v1/staging", "sha256sums": sha(os.path.join(V1, "SHA256SUMS.txt")),
                   "files": {r: {"sha256": sha(os.path.join(V1, r)), "bytes": os.path.getsize(os.path.join(V1, r))} for r in V1REFS}},
            "r1": {"staging": "Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-01-console-shell-v1-r1/staging", "sha256sums": sha(os.path.join(R1, "SHA256SUMS.txt")),
                   "files": {r: {"sha256": sha(os.path.join(R1, r)), "bytes": os.path.getsize(os.path.join(R1, r))} for r in R1REFS}}}
    json.dump(refs, open(os.path.join(ST, "data", "references.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ASSEMBLED", ST)
elif mode == "seal":
    ST, V1, R1, LAB = sys.argv[2:6]
    con = json.load(open(os.path.join(LAB, CONTRACT), encoding="utf-8"))
    ref = {k: {"expected": v, "actual": sha(os.path.join(LAB, k)), "match": sha(os.path.join(LAB, k)) == v} for k, v in con["referenceHashes"].items()}
    refs = json.load(open(os.path.join(ST, "data", "references.json"), encoding="utf-8"))
    refs_ok = all(sha(os.path.join(base, r)) == d["sha256"] for base, key in ((V1, "v1"), (R1, "r1")) for r, d in refs[key]["files"].items()) and \
              sha(os.path.join(V1, "SHA256SUMS.txt")) == refs["v1"]["sha256sums"] and sha(os.path.join(R1, "SHA256SUMS.txt")) == refs["r1"]["sha256sums"]
    ec = json.load(open(os.path.join(ST, "data", "export-check.json"), encoding="utf-8")); fq = json.load(open(os.path.join(ST, "data", "face-quality.json"), encoding="utf-8"))["meshes"]
    files = sorted(os.path.relpath(p, ST).replace("\\", "/") for p in glob.glob(os.path.join(ST, "**", "*"), recursive=True)
                   if os.path.isfile(p) and os.path.basename(p) not in ("manifest.json", "FILELIST.txt", "SHA256SUMS.txt"))
    man = {"task": "ART-FUT-DETAIL-01-console-shell-v1-r2", "author": "Claude", "createdAt": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
           "basedOn": {"v1": refs["v1"]["sha256sums"], "r1": refs["r1"]["sha256sums"], "bothFrozen": True},
           "status": "MAIN-198 evidence and LOD1 centre-seam candidate; not merged: waiting for Codex's native r1 result before a merged delivery",
           "unrealVerified": False, "installed": False, "gpuVerified": False, "performanceMeasured": False, "nativeInstallAllowed": False, "noGpu": True, "collisionInCandidate": "none",
           "changed": ["fbx/SM_ConsoleShell_B_LOD1.fbx (candidate)", "blend/ConsoleShell_v1_r2.blend"], "unchangedReferenced": {"file": "data/references.json", "allMatch": refs_ok},
           "contract": {"path": "Starship-Unreal-Lab/" + CONTRACT, "sha256": sha(os.path.join(LAB, CONTRACT))}, "referenceHashes": ref,
           "checks": {"pass": ec["pass"], "failures": ec["failures"], "file": "data/export-check.json"},
           "faceQuality": {k: {x: fq[k][x] for x in ("triangles", "microTrianglesBelow001mm2", "aspectOver1000", "maxAspect")} for k in fq},
           "items": len(files) + 2, "files": files + ["FILELIST.txt", "manifest.json"]}
    json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    allf = files + ["manifest.json"]
    open(os.path.join(ST, "FILELIST.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s\t%d\n" % (f, os.path.getsize(os.path.join(ST, f))) for f in allf))
    allf = sorted(allf + ["FILELIST.txt"])
    open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(os.path.join(ST, f)), f) for f in allf))
    print("SEALED", len(allf), "files +SHA256SUMS", sha(os.path.join(ST, "SHA256SUMS.txt")), "contract refs", all(r["match"] for r in ref.values()), "v1/r1 refs", refs_ok)
