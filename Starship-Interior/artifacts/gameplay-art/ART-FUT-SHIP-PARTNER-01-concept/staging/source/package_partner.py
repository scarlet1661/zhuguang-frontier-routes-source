# ART-FUT-SHIP-PARTNER-01 (Claude): package the heavy contract-partner concept - boards, data, sources (incl. the frozen shared modules), the first
# lineup draw, README - with a concept-only manifest and full dependency hashes. Re-verifies SHIP-ROLES-01 (read-only input).
# Usage: python package_partner.py <batch dir> <game root> <font>
import sys, os, json, glob, shutil, hashlib, datetime, platform
B, ROOT, FONT = sys.argv[1:4]; ST = os.path.join(B, "staging"); W = os.path.join(B, "work"); O = os.path.join(W, "out"); GA = os.path.join(ROOT, "Starship-Interior", "artifacts", "gameplay-art")
SR = os.path.join(GA, "ART-FUT-SHIP-ROLES-01-concept"); T1W = os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "work")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging sealed - make r2 instead"
rows = [ln.split(None, 1) for ln in open(os.path.join(SR, "staging", "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
bad = [f.strip() for h, f in rows if sha(os.path.join(SR, "staging", f.strip())) != h]; assert not bad, bad
for f in ("gp007_common.py", "ship_roles_common.py", "ship_roles_models.py"): assert sha(os.path.join(B, "source", f)) == sha(os.path.join(SR, "staging", "source", f)), f
for sub in ("boards", "data", "source", "history"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in glob.glob(os.path.join(O, "boards", "*.png")): shutil.copy2(f, os.path.join(ST, "boards", os.path.basename(f)))
for f in glob.glob(os.path.join(O, "data", "*.json")): shutil.copy2(f, os.path.join(ST, "data", os.path.basename(f)))
for f in glob.glob(os.path.join(W, "history", "*")): shutil.copy2(f, os.path.join(ST, "history", os.path.basename(f)))
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
PJ = json.load(open(os.path.join(ST, "data", "partner.json"), encoding="utf-8")); docs = os.path.join(ROOT, "Starship-Unreal-Lab", "Docs")
deps = {"design (read)": {"Starship-Unreal-Lab/Docs/ArtRequests.md (ship table row ART-FUT-SHIP-PARTNER; rolling document)": sha(os.path.join(docs, "ArtRequests.md")),
                          "Starship-Unreal-Lab/Docs/总体策划.md": sha(os.path.join(docs, "总体策划.md")),
                          "Starship-Interior/artifacts/ship-class-proposal/飞船分级策划提案.md (heavy partners, section 5)": sha(os.path.join(ROOT, "Starship-Interior", "artifacts", "ship-class-proposal", "飞船分级策划提案.md"))},
        "geometry (read-only)": {"ART-FUT-TRANSIT-01-concept/work/k01_tris.npz": sha(os.path.join(T1W, "k01_tris.npz")), "ART-FUT-TRANSIT-01-concept/work/k01.json": sha(os.path.join(T1W, "k01.json"))},
        "frozen shared modules (byte-identical to SHIP-ROLES-01 staging/source; 鹳 M-12 model from ship_roles_models.stork)": {f: sha(os.path.join(B, "source", f)) for f in ("gp007_common.py", "ship_roles_common.py", "ship_roles_models.py")},
        "packages re-verified (not written)": {"ART-FUT-SHIP-ROLES-01": {"sha256sumsSha256": sha(os.path.join(SR, "staging", "SHA256SUMS.txt")), "files": len(rows), "reverifiedAllMatch": True}},
        "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}}
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-FUT-SHIP-PARTNER-01-concept", "status": "远期储备 - concept placeholder, awaiting Codex review", "conceptOnly": True, "installable": False, "unrealVerified": False,
       "ownable": False, "boardable": False, "generated": now, "artRequestsRow": PJ["artRequestsRow"], "partners": PJ["partners"], "rules": PJ["rules"], "distanceBands": PJ["distanceBands"], "notFrozen": PJ["notFrozen"],
       "dependencies": deps, "files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and "__pycache__" not in f),
       "failures": ["first lineup draw labelled a 50 m bar (5 x 10 m) as '5 m' - own 50 m bar drawn (history/)", "the mothership's starboard resupply port floated outside the hull in the first preview - moved onto the side",
                    "distance-band labels first used the freighter's pixels only - both ships now listed", "a dead conditional left in the radiator line was removed before any board was drawn"],
       "notVerified": ["any in-engine look", "escort / resupply task scope and contract flows", "berth, resupply and transfer interfaces and collision", "LOD budgets and switch distances", "names, factions, livery",
                       "whether a third partner (mobile factory) is needed - after WORLD-01's industrial system is placed"],
       "tools": {"python": platform.python_version(), "numpy / PIL": "CPU only, no window, no GPU"}}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_PARTNER_OK", len(allf))
