# ART-GP-006C (Claude, MAIN-177): the minimal near r2 pack - ONLY the four terrain chunk FBX with complete-neighbourhood normals, next to
# the untouched r1 (staging-near), its previews and evidence. Everything else of r1 is referenced by its r1 SHA-256, not copied.
#   prep  <batch> <scratch staging> : new folder staging-near-r2 (refuses to overwrite) with fbx/ (4 chunks from the scratch near-r2 run),
#         source/ (the r2 editable .blend + scripts), data/build.json (the 4 terrain pieces only; OBJ fields point at the identical r1 files),
#         data/normals-r1-r2.json (per chunk: interior vertices bit-identical to r1, border vertices changed, angles)
#   seal  <batch> <unreal lab root>   : manifest.json, FILELIST.json, SHA256SUMS.txt (run after the evidence files are in data/)
import sys, os, json, glob, shutil, hashlib, datetime
import numpy as np
MODE, ROOT = sys.argv[1:3]; R1, R2 = os.path.join(ROOT, "staging-near"), os.path.join(ROOT, "staging-near-r2")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coplanar_raw_ref as cr
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, R2).replace("\\", "/")
B1 = json.load(open(os.path.join(R1, "data", "build.json"), encoding="utf-8")); TER = [p for p in B1["pieces"] if "_Terrain_" in p["id"]]
def geo(p):
    top = cr.parse_fbx(p); g = [x for x in cr.find(cr.find(top, "Objects")[0][2], "Geometry") if x[1][2] == b"Mesh"][0][2]; ln = cr.find(g, "LayerElementNormal")[0][2]
    return np.asarray(cr.find(g, "Vertices")[0][1][0]).reshape(-1, 3), np.asarray(cr.find(ln, "Normals")[0][1][0]).reshape(-1, 3)[np.asarray(cr.find(ln, "NormalsIndex")[0][1][0])]
if MODE == "prep":
    SCR = sys.argv[3]; assert not os.path.exists(R2), "staging-near-r2 exists - never overwritten"
    for d in ("fbx", "data", os.path.join("source", "scripts")): os.makedirs(os.path.join(R2, d))
    BS = json.load(open(os.path.join(SCR, "data", "build.json"), encoding="utf-8")); pieces, stats = [], {}
    for p1 in TER:
        ps = next(p for p in BS["pieces"] if p["id"] == p1["id"]); l1, ls = p1["lods"][0], ps["lods"][0]
        assert ls["reviewObjSha256"] == l1["reviewObjSha256"] and ls["triangleCount"] == l1["triangleCount"] and ls["boundsSiteM"] == l1["boundsSiteM"], p1["id"]   # OBJ / geometry unchanged
        shutil.copy2(os.path.join(SCR, ls["fbxFile"]), os.path.join(R2, ls["fbxFile"]))
        (Va, a), (Vb, b) = geo(os.path.join(R1, l1["fbxFile"])), geo(os.path.join(R2, ls["fbxFile"])); assert np.array_equal(Va, Vb), p1["id"]
        i0, i1, j0, j1 = p1["terrainGrid"]["lines"]; n0, n1 = i1 - i0 + 1, j1 - j0 + 1
        a, b, Vb = a.reshape(n0, n1, 3), b.reshape(n0, n1, 3), Vb.reshape(n0, n1, 3); edge = np.zeros((n0, n1), bool); edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
        eq = np.all(a == b, 2); an = np.degrees(np.arccos(np.clip((a * b).sum(2) / np.linalg.norm(a, axis=2) / np.linalg.norm(b, axis=2), -1, 1)))
        k = np.unravel_index(np.argmax(np.where(edge, an, -1)), an.shape); v = Vb[k]
        stats[p1["id"]] = {"interiorVertices": int((~edge).sum()), "interiorBitIdenticalToR1": int(eq[~edge].sum()), "borderVertices": int(edge.sum()), "borderUnchanged": int(eq[edge].sum()),
                           "borderChanged": int((~eq[edge]).sum()), "borderChangeMaxDeg": round(float(an[edge].max()), 4), "borderChangeMeanDeg": round(float(an[edge].mean()), 4),
                           "borderMaxAtSiteM": [round(float(-v[1]), 3), round(float(v[0]), 3), round(float(v[2]), 3)]}
        q = {k_: ps[k_] for k_ in ps if k_ != "lods"}; q["lods"] = [dict(ls, fbxSha256=sha(os.path.join(R2, ls["fbxFile"])), reviewObjNote="unchanged: the r1 file staging-near/%s (same SHA-256)" % ls["reviewObjFile"])]
        pieces.append(q)
    json.dump({"pack": "near-r2", "pieces": pieces, "terrain": BS["terrain"], "materials": {"MI_AGP006_QingheTerrain": BS["materials"]["MI_AGP006_QingheTerrain"]},
               "collisionMap": [m for m in BS["collisionMap"] if m["part"] in {p["id"] for p in TER}], "contract": BS["contract"],
               "note": "build record of the near-r2 run reduced to the 4 delivered terrain chunks; the other r1 pieces were rebuilt in the same run and proved unchanged (data/fbx-diff.json) but are not re-delivered"},
              open(os.path.join(R2, "data", "build.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"rule": "complete-neighbourhood angle-weighted normals: chunk-interior vertices keep Blender's own value (bit-identical to r1), chunk-border vertices take the value computed over the whole grid",
               "chunks": stats}, open(os.path.join(R2, "data", "normals-r1-r2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    shutil.copy2(os.path.join(SCR, "source", "ART-GP-006C_qinghe.blend"), os.path.join(R2, "source", "ART-GP-006C_qinghe.blend"))
    for f in glob.glob(os.path.join(ROOT, "source", "*.py")): shutil.copy2(f, os.path.join(R2, "source", "scripts"))
    print("NEAR_R2_PREP", json.dumps(stats))
elif MODE == "seal":
    LAB = sys.argv[3]; CTP = os.path.join(LAB, "SourceData", "StellarEnvironment168", "contract.json"); HOP = os.path.join(LAB, "SourceData", "StellarEnvironment168", "production-handoff.json")
    B2 = json.load(open(os.path.join(R2, "data", "build.json"), encoding="utf-8")); M1 = json.load(open(os.path.join(R1, "manifest.json"), encoding="utf-8"))
    S1 = {f.strip(): h for h, f in (ln.split(None, 1) for ln in open(os.path.join(R1, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip())}
    bad = [f for f, h in S1.items() if sha(os.path.join(R1, f)) != h]; assert not bad, bad
    new = {l["fbxFile"]: l["fbxSha256"] for p in B2["pieces"] for l in p["lods"]}
    D = json.load(open(os.path.join(R2, "data", "fbx-diff.json"), encoding="utf-8")); SR = json.load(open(os.path.join(R2, "data", "seam-near", "seam-report.json"), encoding="utf-8"))
    FV = json.load(open(os.path.join(R2, "data", "fbx-verify.json"), encoding="utf-8")); NS = json.load(open(os.path.join(R2, "data", "normals-r1-r2.json"), encoding="utf-8"))
    man = {"schemaVersion": 1, "deliveryId": "ART-GP-006C-qinghe-near-r2", "task": "MAIN-177: minimal near r2 - terrain normals continuous across every chunk seam",
           "status": "review-only", "statusNote": "staged for Codex review; NOT installed; nothing written to Unreal Content, Unity or saves; CPU checks only, no GPU",
           "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
           "coordinateContract": "Starship-Unreal-Lab/SourceData/StellarEnvironment168/contract.json", "coordinateContractRevision": B2["contract"]["revision"], "coordinateContractSha256": sha(CTP),
           "productionHandoff": "Starship-Unreal-Lab/SourceData/StellarEnvironment168/production-handoff.json", "productionHandoffSha256": sha(HOP),
           "baseline": {"staging": "staging-near", "deliveryId": M1["deliveryId"], "manifestSha256": sha(os.path.join(R1, "manifest.json")), "sha256sumsSha256": sha(os.path.join(R1, "SHA256SUMS.txt")),
                        "files": len(S1), "reverifiedAllMatch": True, "kept": "r1 stays as delivered; previews-near and evidence-near stay valid (no geometry / collision change)"},
           "replaces": [{"file": f, "r1Sha256": S1[f], "r2Sha256": h} for f, h in sorted(new.items())],
           "unchangedFromR1": [{"file": f, "sha256": h} for f, h in sorted(S1.items()) if f not in new and not f.startswith(("source/", "previews/", "boards/")) and f not in ("manifest.json", "FILELIST.json")],
           "unchangedNote": "everything listed is used from staging-near as is (same SHA-256): the 4 terrain OBJ, every facility FBX / OBJ, collision proposals (the terrain triangleSurface rows name the unchanged OBJ), build / verify data",
           "parts": [{"id": p["id"], "siteId": p["siteId"], "sourceFrame": p["sourceFrame"], "fbxFile": p["lods"][0]["fbxFile"], "fbxSha256": p["lods"][0]["fbxSha256"],
                      "reviewObjFile": "staging-near/" + p["lods"][0]["reviewObjFile"], "reviewObjSha256": p["lods"][0]["reviewObjSha256"], "pivotSiteM": p["pivotSiteM"], "pivotUeCm": p["pivotUeCm"],
                      "fbxConvention": p["fbxConvention"], "boundsSiteM": p["lods"][0]["boundsSiteM"], "triangleCount": p["lods"][0]["triangleCount"], "vertexCount": p["lods"][0]["vertexCount"],
                      "materialSlots": p["materialSlots"], "terrainGrid": p["terrainGrid"], "collisionRole": "surface", "collisionIds": [p["id"].replace("SM_AGP006_Qinghe_", "") + "__surface"],
                      "collisionNote": "unchanged r1 triangleSurface row (staging-near/data/collision_proposals.json)", "lods": [{"lod": 0}], "lodNote": "terrain single LOD, as r1"} for p in B2["pieces"]],
           "normals": {"rule": B2["terrain"]["normalsNote"], "fbxLayer": "LayerElementNormal ByVertice / IndexToDirect (as r1)", "perChunk": NS["chunks"],
                       "importNote": "the engine must import the FBX normals (not recompute them per mesh), or the seams return"},
           "checks": {"fbxTreeDiff": {"file": "data/fbx-diff.json", "onlyNormalsAndMetadata": D["onlyNormalsAndMetadata"]}, "seamsNear": {"file": "data/seam-near/seam-report.json", "passed": SR["passed"]},
                      "fbxReadBack": {"file": "data/fbx-verify.json", "passed": FV["passed"]}},
           "acceptanceState": "normals-only fix self-checked on the raw FBX - awaiting Codex review"}
    json.dump(man, open(os.path.join(R2, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    files = sorted(f for f in glob.glob(os.path.join(R2, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f and not f.endswith(".blend1"))
    json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
              open(os.path.join(R2, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    allf = files + [os.path.join(R2, "FILELIST.json")]
    open(os.path.join(R2, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf))
    print("NEAR_R2_SEALED", len(allf))
