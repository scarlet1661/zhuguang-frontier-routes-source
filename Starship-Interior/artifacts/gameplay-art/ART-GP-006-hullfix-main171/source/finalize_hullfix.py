# ART-GP-006 hull fix (Claude, MAIN-171): new manifests for the two r2 packages (same schema as r1; only collision-proposal
# references / hashes / element coverage / checks / source hashes change, every FBX / OBJ hash is re-verified against the copied
# files), per-package SHA256SUMS, a complete FILELIST.json for the whole staging (status per file: new / replaced / copied
# unchanged from a baseline) and the top-level SHA256SUMS.txt.
# Usage: python finalize_hullfix.py <hullfix root> <artifacts dir> <unreal lab root>
import sys, os, json, glob, hashlib, datetime, shutil
H, ART, LAB = sys.argv[1:4]; ST = os.path.join(H, "staging")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
VA = json.load(open(os.path.join(ST, "verification", "verify-after.json"), encoding="utf-8")); ID = json.load(open(os.path.join(ST, "verification", "identity.json"), encoding="utf-8"))
NOW = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
for tag, base_dir, new_dir, new_id, chk in (("006A", "ART-GP-006A-haven", "ART-GP-006A-haven-r2", "ART-GP-006A-haven-near-r2", "check-006a.json"),
                                            ("006B", "ART-GP-006B-haven-ring", "ART-GP-006B-haven-ring-r2", "ART-GP-006B-haven-ring-r2", "check-006b.json")):
    B = os.path.join(ART, "gameplay-art", base_dir, "staging"); N = os.path.join(ST, new_dir)
    for f in ("verify-after.json", "identity.json"): shutil.copy2(os.path.join(ST, "verification", f), os.path.join(N, "data", "hullfix-" + f))
    man = json.load(open(os.path.join(B, "manifest.json"), encoding="utf-8")); bm = json.load(open(os.path.join(N, "data", "build.json"), encoding="utf-8"))
    PX = json.load(open(os.path.join(N, "data", "collision_proposals.json"))); CK = json.load(open(os.path.join(N, "data", chk), encoding="utf-8"))
    man["supersedes"] = {"deliveryId": man["deliveryId"], "path": "artifacts/gameplay-art/%s/staging" % base_dir, "manifestSha256": sha(os.path.join(B, "manifest.json"))}
    man["deliveryId"] = new_id; man["generated"] = NOW
    man["statusNote"] = "MAIN-171 hull-fix repair of the collision proposals only; render meshes, LODs, FBX, review OBJ, materials, previews unchanged; NOT installed"
    for p in man["parts"]:
        for l in p["lods"]:
            assert sha(os.path.join(N, l["fbxFile"])) == l["fbxSha256"] and sha(os.path.join(N, l["reviewObjFile"])) == l["reviewObjSha256"], (p["id"], l["lod"])
        mp = next(m for m in bm["collisionMap"] if m["part"] == p["id"])
        p["elements"] = [{k: e[k] for k in ("id", "collisionRole", "strategy", "collisionIds", "boundsSiteM") if k in e} | ({"noCollisionReason": e["noCollisionReason"], "parent": e["parent"],
                         "maxProudOfSolidProxiesM": e["maxProudOfSolidProxiesM"]} if e["collisionRole"] == "decoration" else {"coverage": e.get("coverage")}) for e in mp["elements"]]
        p["collisionIds"] = sorted({c for e in mp["elements"] for c in e["collisionIds"]}); p["lodCoverage"] = mp["lodCoverage"]
    cp_ = man["collisionProposals"]
    cp_.update(sha256=sha(os.path.join(N, "data", "collision_proposals.json")), objSha256=sha(os.path.join(N, "data", "collision_proposals.obj")), count=len(PX),
               byShape={s: sum(1 for r in PX if r["shape"] == s) for s in ("box", "convex")},
               format="id, name, partIds, elementId, shape box (centre / half / axisX / axisZ) or convex (pointsSiteM + hullFaces [vertex index triples into pointsSiteM, "
                      "counter-clockwise from outside] + hullVertexIndices + hullCheck), units m, sourceFrame station165; every number full float64 (exact repr)")
    cp_["rules"] = cp_["rules"] + ["MAIN-171: convex hulls are exact for pointsSiteM (float64 + rational orientation fallback, exact_hull.py); the proposal OBJ holds exactly pointsSiteM[hullFaces]; "
                                   "no face plane is shifted; Unreal may cook its own hull from pointsSiteM"]
    man["sourceFiles"] = [{"file": os.path.relpath(f, N).replace("\\", "/"), "sha256": sha(f)} for f in sorted(glob.glob(os.path.join(N, "source", "**", "*"), recursive=True)) if os.path.isfile(f)]
    sv = VA["sets"][tag]
    man["checks"]["deliveredFiles"] = {"passed": CK["passed"], "file": "data/" + chk, "r1Report": "data/" + chk.replace(".json", "-r1-baseline.json")}
    man["checks"]["vertexCoverage"] = CK["vertexCoverageAllLods"]
    man["checks"]["hullFix"] = {"file": "data/hullfix-verify-after.json", "convexAllExactClosedConvex": sv["convexAllOk"], "codexResidualBeforeM": sv["maxCodexResidualBeforeM"], "worstBefore": sv["worstBefore"],
                                "codexResidualAfterM": sv["maxCodexResidualAfterM"], "completeTriangleCoverage": {k: sv["coverage"][k] for k in ("triangles", "uncovered", "maxViolationM")},
                                "coverageToleranceM": sv["coverageToleranceM"], "geometryIdentityFile": "data/hullfix-identity.json"}
    json.dump(man, open(os.path.join(N, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    files = sorted(f for f in glob.glob(os.path.join(N, "**", "*"), recursive=True) if os.path.isfile(f) and not f.endswith("SHA256SUMS.txt"))
    open(os.path.join(N, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), os.path.relpath(f, N).replace("\\", "/")) for f in files))
    print("MANIFEST", new_id, len(files))
# complete file list + top-level SHA256SUMS
base_index = {}
for root in (os.path.join(ART, "stellar-concepts-main165-r4"), os.path.join(ART, "gameplay-art", "ART-GP-006A-haven", "staging"), os.path.join(ART, "gameplay-art", "ART-GP-006B-haven-ring", "staging")):
    for f in glob.glob(os.path.join(root, "**", "*"), recursive=True):
        if os.path.isfile(f) and "work" not in os.path.relpath(f, root).split(os.sep)[:1]: base_index.setdefault(sha(f), os.path.relpath(f, ART).replace("\\", "/"))
rows = []
for f in sorted(glob.glob(os.path.join(ST, "**", "*"), recursive=True)):
    if not os.path.isfile(f) or os.path.basename(f) in ("SHA256SUMS.txt", "FILELIST.json") and os.path.dirname(f) == ST: continue
    h = sha(f); rel = os.path.relpath(f, ST).replace("\\", "/")
    rows.append({"file": rel, "sha256": h, "bytes": os.path.getsize(f), "status": ("copied unchanged from " + base_index[h]) if h in base_index else "new or replaced in this repair"})
json.dump({"repair": "ART-GP-006 hull fix (MAIN-171)", "generated": NOW, "files": rows, "count": len(rows)}, open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and not (os.path.basename(f) == "SHA256SUMS.txt" and os.path.dirname(f) == ST))
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), os.path.relpath(f, ST).replace("\\", "/")) for f in files))
print("FINALIZE_OK files", len(files), "new/replaced", sum(1 for r in rows if r["status"].startswith("new")), "copied", sum(1 for r in rows if r["status"].startswith("copied")))
