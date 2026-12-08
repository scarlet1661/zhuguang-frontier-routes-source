# ART-FUT-WORLD-01 (Claude): package the far-future visual-language placeholder - boards, proposal data, history, sources, README - with a
# concept-only manifest and full dependency hashes. Nothing installable. Usage: python package_world01.py <batch dir> <game root> <font ttf>
import sys, os, json, glob, shutil, hashlib, datetime
B, ROOT, FONT = sys.argv[1:4]; ST = os.path.join(B, "staging"); W = os.path.join(B, "work")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging sealed - make r2 instead"
for sub in ("boards", "data", "history", "source"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in glob.glob(os.path.join(W, "out", "boards", "*.png")): shutil.copy2(f, os.path.join(ST, "boards", os.path.basename(f)))
shutil.copy2(os.path.join(W, "out", "data", "world-01-proposal.json"), os.path.join(ST, "data", "world-01-proposal.json"))
for f in glob.glob(os.path.join(W, "history", "*")): shutil.copy2(f, os.path.join(ST, "history", os.path.basename(f)))
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
GA = os.path.join(ROOT, "Starship-Interior", "artifacts", "gameplay-art", "ART-GP-006D-qinghe-terrain-material")
deps = {"design (read)": {"Starship-Unreal-Lab/Docs/总体策划.md": sha(os.path.join(ROOT, "Starship-Unreal-Lab", "Docs", "总体策划.md")), "Starship-Unreal-Lab/Docs/ArtRequests.md": sha(os.path.join(ROOT, "Starship-Unreal-Lab", "Docs", "ArtRequests.md"))},
        "start-system reference colours": {"ART-GP-006D .../staging/data/texture-stats.json": sha(os.path.join(GA, "staging", "data", "texture-stats.json")),
                                           "ART-GP-006D .../staging-r4/data/glass-water-params.json (G1)": sha(os.path.join(GA, "staging-r4", "data", "glass-water-params.json")),
                                           "ART-GP-006D .../staging-r4/SHA256SUMS.txt": sha(os.path.join(GA, "staging-r4", "SHA256SUMS.txt"))},
        "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}}
P = json.load(open(os.path.join(ST, "data", "world-01-proposal.json"), encoding="utf-8"))
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-FUT-WORLD-01-proposal", "status": "远期储备 (far-future reserve)", "conceptOnly": True, "installable": False, "unrealVerified": False,
       "scope": "visual-language / far-silhouette proposal PLACEHOLDER for future regions; no model, texture, location, faction or story is created or frozen",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "dependencies": deps, "regions": [{"id": r["id"], "name": r["name"], "stage": r["stage"], "status": r["status"]} for r in P["regions"]],
       "files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f)),
       "notToDo": P["notToDo"], "splitConditions": P["splitConditions"], "openQuestions": P["openQuestions"],
       "failures": ["first far-silhouette set: start system and border colony read alike at 64 px (same blue sky, brown ground; luminance metric 0.103) - border got pale dust ground and a deeper thin-air sky, start a warmer sky; metric changed to RGB (min pair now 0.176); first set in history/",
                    "first start-system palette was picked by eye - replaced by colours measured from the delivered 006D data"],
       "notVerified": ["any in-engine look; far-layer budgets; whether the regions keep these roles once names, factions and the truth table are decided"]}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_WORLD01_OK", len(allf))
