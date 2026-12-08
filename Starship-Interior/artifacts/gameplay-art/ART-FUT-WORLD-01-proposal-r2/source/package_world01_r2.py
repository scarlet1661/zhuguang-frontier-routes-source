# ART-FUT-WORLD-01 r2 (Claude, MAIN-186): package the low-priority main-form evidence - board, per-place colour images and main-form masks,
# metrics, the frozen r1 source copy and the new script, README - with a concept-only manifest and full dependency hashes (incl. the task
# section and the rolling-document hash at read time). r1 is re-verified file by file and never written. Refuses a sealed staging.
# Usage: python package_world01_r2.py <gameplay-art dir> <ArtRequests.md> <总体策划.md> <MAIN-186 review.json> <font>
import sys, os, json, glob, shutil, hashlib, datetime, platform
GA, AR, PLAN, REV, FONT = sys.argv[1:6]; B = os.path.join(GA, "ART-FUT-WORLD-01-proposal-r2"); ST = os.path.join(B, "staging"); W = os.path.join(B, "work"); O = os.path.join(W, "out")
R1 = os.path.join(GA, "ART-FUT-WORLD-01-proposal", "staging")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "WORLD-01 r2 staging is sealed - make r3 instead"
rows = [ln.split(None, 1) for ln in open(os.path.join(R1, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
bad = [f.strip() for h, f in rows if sha(os.path.join(R1, f.strip())) != h]; assert not bad, bad
r1sums = sha(os.path.join(R1, "SHA256SUMS.txt")); assert r1sums == "5f6a0f451141e3154e3d0d78f3f71cfbf144dd3882120255107e91da51814f60"
for sub in ("boards", "data", "colour", "masks", "source"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
shutil.copy2(os.path.join(O, "WORLD-01-r2-main-form.png"), os.path.join(ST, "boards", "WORLD-01-r2-main-form.png"))
shutil.copy2(os.path.join(O, "world-01-r2-mainform.json"), os.path.join(ST, "data", "world-01-r2-mainform.json"))
for f in glob.glob(os.path.join(O, "colour-*.png")): shutil.copy2(f, os.path.join(ST, "colour", os.path.basename(f)))
for f in glob.glob(os.path.join(O, "mainform-*.png")): shutil.copy2(f, os.path.join(ST, "masks", os.path.basename(f)))
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
srcdiff = {os.path.basename(f): {"r1": sha(f), "r2": sha(os.path.join(ST, "source", os.path.basename(f)))} for f in glob.glob(os.path.join(R1, "source", "*.py"))}
assert all(v["r1"] == v["r2"] for v in srcdiff.values()), srcdiff
M = json.load(open(os.path.join(ST, "data", "world-01-r2-mainform.json"), encoding="utf-8")); assert all(v == 0 for v in M["r1ColourReproducedBitExact"].values())
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-FUT-WORLD-01-proposal-r2", "supplementOf": "ART-FUT-WORLD-01-proposal (r1, 893c8ad)", "task": "MAIN-186 WORLD01 low-priority concept evidence",
       "status": "远期储备 (far-future reserve) - awaiting Codex review", "conceptOnly": True, "installable": False, "unrealVerified": False, "generated": now,
       "provenance": {"ArtRequests.md section": "MAIN-186 (rolling document; hash at read time below - a later change is not package corruption)", "Starship-Unreal-Lab/Docs/ArtRequests.md": sha(AR),
                      "Starship-Unreal-Lab/Docs/总体策划.md": sha(PLAN), "Automation/Evidence/ConceptReview186-20261026/review.json": sha(REV)},
       "dependencies": {"r1 package (re-verified, not written)": {"path": "/gameplay-art/ART-FUT-WORLD-01-proposal/staging", "sha256sumsSha256": r1sums, "files": len(rows)},
                        "r1 inputs read": {"boards/WORLD-01-far-silhouettes.png": sha(os.path.join(R1, "boards", "WORLD-01-far-silhouettes.png")), "data/world-01-proposal.json": sha(os.path.join(R1, "data", "world-01-proposal.json"))},
                        "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}},
       "localDiff": {"r1 kept as delivered": ["boards/WORLD-01-visual-language.png", "boards/WORLD-01-far-silhouettes.png", "data/world-01-proposal.json"], "source (frozen r1 copy, unchanged)": srcdiff,
                     "added": ["boards/WORLD-01-r2-main-form.png", "colour/*.png", "masks/*.png", "data/world-01-r2-mainform.json", "source/world01_r2_mainform.py", "source/package_world01_r2.py"],
                     "r2 colour variants": M["r2Changes"]},
       "metrics": {"names": M["metricNames"], "noThreshold": True, "r1": M["r1"], "r2": M["r2"]},
       "files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and "__pycache__" not in f),
       "failures": [], "notVerified": ["any in-engine look", "far-layer budgets, real framing and distance", "whether the regions keep these roles once names, factions and the truth table are decided"],
       "suggestions": ["start and border stay closest in main form (low skylines); if the border colony becomes a formal place, separate it by its dome cluster + mast landmark within Codex's far-layer budget, not by clutter"],
       "tools": {"python": platform.python_version(), "numpy / PIL": "CPU only, no window, no GPU"}}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_WORLD01_R2_OK", len(allf))
