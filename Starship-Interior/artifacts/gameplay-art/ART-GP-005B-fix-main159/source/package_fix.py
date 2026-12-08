# MAIN-159 fixes (Claude): package a fix batch next to its delivered base without touching the base. Keeps only the FBX whose
# geometry changed (vertex arrays compared with the delivered build's arrays), records the unchanged pieces by the base manifest's
# file + SHA, copies the generator scripts, writes manifest.json and SHA256SUMS.txt.
# Usage: python package_fix.py <base dir (ART-GP-005 / ART-GP-005B)> <fix dir> <batch id> <notes json>
import os, sys, json, glob, shutil, hashlib, datetime
import numpy as np
BASE, FIX, BID, NOTES = sys.argv[1:5]; BST, FST = os.path.join(BASE, "staging"), os.path.join(FIX, "staging")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
bman = json.load(open(os.path.join(BST, "manifest.json"), encoding="utf-8")); fb = json.load(open(os.path.join(FST, "data", "build.json"), encoding="utf-8"))
V = json.load(open(os.path.join(FST, "data", "fbx-verify.json"), encoding="utf-8")); notes = json.load(open(NOTES, encoding="utf-8"))
bpieces = {p["name"]: p for p in bman["pieces"]}; changed, same = [], []
for p in fb["pieces"]:
    a, b = os.path.join(BASE, "work", "base-delivered", "verts_%s.npy" % p["name"]), os.path.join(FIX, "work", "verts_%s.npy" % p["name"])
    A, B = np.load(a), np.load(b); ident = A.shape == B.shape and np.array_equal(A, B)
    if ident and p["slots"] == bpieces[p["name"]]["slots"] and p["name"] not in notes.get("forceChanged", []):
        same.append({"name": p["name"], "useBaseFbx": bpieces[p["name"]]["fbx"], "baseSha256": bpieces[p["name"]]["sha256"], "geometryIdenticalToBase": True})
        if os.path.exists(os.path.join(FST, p["fbx"])): os.remove(os.path.join(FST, p["fbx"]))     # safe to re-run
    else:
        b0 = bpieces[p["name"]]
        changed.append(dict(p, replacesBaseFbx=b0["fbx"], baseSha256=b0["sha256"], baseTriangles=b0["triangles"], baseSlots=b0["slots"],
                            fbxReadBack={k: V["pieces"][p["name"]][k] for k in ("maxErrorRefToFbx_m", "maxErrorFbxToRef_m", "tolerance_m", "slotsMatch")}))
os.makedirs(os.path.join(FST, "source", "scripts"), exist_ok=True)
for d in (os.path.join(BASE, "source"), os.path.join(FIX, "source")):
    for f in sorted(glob.glob(os.path.join(d, "*.py"))): shutil.copy2(f, os.path.join(FST, "source", "scripts", os.path.basename(f)))
man = {"task": notes["task"], "batch": BID, "status": "staged for Codex check; NOT installed; base batch untouched",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
       "base": {"path": os.path.relpath(BST, os.path.dirname(BASE)).replace("\\", "/"), "manifestSha256": sha(os.path.join(BST, "manifest.json"))},
       "replacesInBase": changed, "unchangedUseBase": same,
       "textures": "unchanged: use the base batch's textures/ (the fix .blend references them by relative path)",
       "materialChanges": notes["materialChanges"], "notes": notes["notes"],
       "checks": {"interface": {k: v for k, v in fb["checks"].items() if k in [c["name"] for c in changed] + ["envelopeColumn", "boardingReserve"]},
                  "fbxReadBack": {"passed": V["passed"], "file": "data/fbx-verify.json"}},
       "materials": {k: v for k, v in fb["materials"].items() if any(k in c["slots"] for c in changed)},
       "previews": sorted("previews/" + f for f in os.listdir(os.path.join(FST, "previews")))}
json.dump({"changed": [c["name"] for c in changed], "unchanged": [s["name"] for s in same]}, open(os.path.join(FST, "data", "geometry-compare.json"), "w"), indent=1)
files = {}
for dp, dn, fn in os.walk(FST):
    for f in fn:
        rel = os.path.relpath(os.path.join(dp, f), FST).replace("\\", "/")
        if rel not in ("manifest.json", "SHA256SUMS.txt"): files[rel] = sha(os.path.join(dp, f))
man["files"] = dict(sorted(files.items()))
json.dump(man, open(os.path.join(FST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files["manifest.json"] = sha(os.path.join(FST, "manifest.json"))
open(os.path.join(FST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (h, r) for r, h in sorted(files.items())))
print("FIX_PACKAGE_OK", BID, "changed", [c["name"] for c in changed], "unchanged", len(same), "files", len(files), "manifest", files["manifest.json"][:8])
