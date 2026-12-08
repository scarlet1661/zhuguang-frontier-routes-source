# ART-GP-006D (Claude, MAIN-181 follow-up): r3 SUPPLEMENT - the site-anchored recipe (supersedes the r1 recipe file, which stays on disk)
# and the vertex-colour probe. r1 / r2 are re-verified and referenced by SHA, never modified. Usage: python package_006d_r3.py <006D dir>
import sys, os, json, glob, shutil, hashlib, datetime
D = sys.argv[1]; R3 = os.path.join(D, "staging-r3")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, R3).replace("\\", "/")
deps = []
for name, did in (("staging", "ART-GP-006D-qinghe-terrain-material-r1"), ("staging-r2", "ART-GP-006D-qinghe-terrain-material-r2-supplement")):
    d = os.path.join(D, name); rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (name, bad)
    deps.append({"staging": name, "deliveryId": did, "manifestSha256": sha(os.path.join(d, "manifest.json")), "sha256sumsSha256": sha(os.path.join(d, "SHA256SUMS.txt")), "files": len(rows), "reverifiedAllMatch": True})
os.makedirs(os.path.join(R3, "source", "scripts"), exist_ok=True)
for f in ("build_vc_probe.py", "verify_vc_probe.py", "coplanar_raw_ref.py", "package_006d_r3.py"): shutil.copy2(os.path.join(D, "source", f), os.path.join(R3, "source", "scripts", f))
VV = json.load(open(os.path.join(R3, "data", "vc-probe-verify.json"), encoding="utf-8"))
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006D-qinghe-terrain-material-r3-supplement", "task": "MAIN-181 follow-up: site-anchored terrain material recipe (moving / rotating port) and a vertex-colour probe for measuring the engine's read-back",
       "status": "review-only", "statusNote": "supplement only - textures, material parameters, swatch and previews of r1 unchanged; nothing installed; CPU / text checks only",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "dependsOn": deps,
       "supersedes": {"staging/data/material-recipe.json": "by data/material-recipe.json (site-anchored coordinates and normals; vertex colour measured with the probe instead of a blind gamma)"},
       "probe": {"id": "SM_QH_VertexColourProbe", "fbxFile": "fbx/SM_QH_VertexColourProbe.fbx", "fbxSha256": sha(os.path.join(R3, "fbx", "SM_QH_VertexColourProbe.fbx")), "reviewObjFile": "obj/SM_QH_VertexColourProbe.obj",
                 "reviewObjSha256": sha(os.path.join(R3, "obj", "SM_QH_VertexColourProbe.obj")), "triangleCount": 88, "materialSlots": ["M_QH_VertexColourProbe"], "collisionRole": "none - measurement asset",
                 "expected": "data/vc-probe-expected.json", "readBack": {"file": "data/vc-probe-verify.json", "passed": VV["passed"]}, "editableSource": "source/ART-GP-006D_vc_probe.blend"},
       "acceptanceState": "awaiting Codex: build the site-anchored recipe in an isolated host and read the probe"}
json.dump(man, open(os.path.join(R3, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(R3, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f and not f.endswith(".blend1"))
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(R3, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(R3, "FILELIST.json")]
open(os.path.join(R3, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf))
print("PACKAGE_006D_R3_OK", len(allf))
