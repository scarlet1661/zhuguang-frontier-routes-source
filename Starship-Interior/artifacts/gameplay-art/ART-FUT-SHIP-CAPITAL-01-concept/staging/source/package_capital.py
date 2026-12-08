# ART-FUT-SHIP-CAPITAL-01 (Claude): package the capital / giant narrative-ship concept - boards, data, sources (incl. the frozen shared modules),
# the first role-board draw, README - with a concept-only manifest and full dependency hashes. Re-verifies PARTNER-01 and SHIP-ROLES-01 (read-only).
# Usage: python package_capital.py <batch dir> <game root> <font>
import sys, os, json, glob, shutil, hashlib, datetime, platform
B, ROOT, FONT = sys.argv[1:4]; ST = os.path.join(B, "staging"); W = os.path.join(B, "work"); O = os.path.join(W, "out"); GA = os.path.join(ROOT, "Starship-Interior", "artifacts", "gameplay-art")
PT = os.path.join(GA, "ART-FUT-SHIP-PARTNER-01-concept"); SR = os.path.join(GA, "ART-FUT-SHIP-ROLES-01-concept"); T1W = os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "work")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging sealed - make r2 instead"
packs = {}
for k, d, want in (("ART-FUT-SHIP-PARTNER-01", PT, "0f9b92c5aa2d7d45abeece7ad02f04dc3a84295ff59b26128a2b8dc0de3dc5aa"), ("ART-FUT-SHIP-ROLES-01", SR, "12529294fbe8af8723d3668a2c230cc4acda060e11ea9e6b31f73726bbcf44fe")):
    rows = [ln.split(None, 1) for ln in open(os.path.join(d, "staging", "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, "staging", f.strip())) != h]; assert not bad, (k, bad)
    s = sha(os.path.join(d, "staging", "SHA256SUMS.txt")); assert s == want, (k, s); packs[k] = {"sha256sumsSha256": s, "files": len(rows), "reverifiedAllMatch": True}
SHARED = ("gp007_common.py", "ship_roles_common.py", "ship_roles_models.py", "partner_models.py")
for f in SHARED: assert sha(os.path.join(B, "source", f)) == sha(os.path.join(PT, "staging", "source", f)), f
RD = json.load(open(os.path.join(O, "data", "readability-capital.json"), encoding="utf-8")); assert RD["allPass"]
for sub in ("boards", "data", "source", "history"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in glob.glob(os.path.join(O, "boards", "*.png")): shutil.copy2(f, os.path.join(ST, "boards", os.path.basename(f)))
for f in glob.glob(os.path.join(O, "data", "*.json")): shutil.copy2(f, os.path.join(ST, "data", os.path.basename(f)))
for f in glob.glob(os.path.join(W, "history", "*")): shutil.copy2(f, os.path.join(ST, "history", os.path.basename(f)))
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
CJ = json.load(open(os.path.join(ST, "data", "capital.json"), encoding="utf-8")); docs = os.path.join(ROOT, "Starship-Unreal-Lab", "Docs")
deps = {"design (read)": {"Starship-Unreal-Lab/Docs/ArtRequests.md (ship table row ART-FUT-SHIP-CAPITAL; rolling document)": sha(os.path.join(docs, "ArtRequests.md")),
                          "Starship-Unreal-Lab/Docs/总体策划.md (6.1 / 6.2)": sha(os.path.join(docs, "总体策划.md")),
                          "Starship-Interior/artifacts/ship-class-proposal/飞船分级策划提案.md (sections 5, 9)": sha(os.path.join(ROOT, "Starship-Interior", "artifacts", "ship-class-proposal", "飞船分级策划提案.md"))},
        "geometry (read-only)": {"ART-FUT-TRANSIT-01-concept/work/k01_tris.npz": sha(os.path.join(T1W, "k01_tris.npz")), "ART-FUT-TRANSIT-01-concept/work/k01.json": sha(os.path.join(T1W, "k01.json")),
                                 **{"ART-FUT-SHIP-ROLES-01-concept/work/" + f + " (readability baseline only)": sha(os.path.join(SR, "work", f)) for f in ("s02_tris.npz", "s02.json", "c03v21_tris.npz", "c03v21.json")}},
        "frozen shared modules (byte-identical to PARTNER-01 staging/source; 鹳 from ship_roles_models.stork, 大宗货轮 / 矿业母船 from partner_models)": {f: sha(os.path.join(B, "source", f)) for f in SHARED},
        "packages re-verified (not written)": packs, "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}}
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-FUT-SHIP-CAPITAL-01-concept", "status": "远期叙事，只登记 - concept placeholder, awaiting Codex review", "conceptOnly": True, "installable": False,
       "unrealVerified": False, "ownable": False, "boardable": False, "walkable": False, "runtimeKeys": None, "main183Changed": False, "generated": now,
       "artRequestsRow": CJ["artRequestsRow"], "design": CJ["design"], "ships": CJ["ships"], "notDrawn": CJ["notDrawn"], "rules": CJ["rules"], "distanceBands": CJ["distanceBands"],
       "readability": {"allPass": RD["allPass"], "baseline": RD["baseline"], "checks": len(RD["checks"]), "closest": min(RD["checks"], key=lambda c: c["value"]), "note": RD["note"]}, "notFrozen": CJ["notFrozen"],
       "dependencies": deps, "files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and "__pycache__" not in f),
       "failures": ["first role board: canvas 2600 px tall for 2690 px of content - the last three rules fell off and the bottom went black; canvas enlarged, first draw kept in history/",
                    "first distance-board LOD text said '> 50 km only ring + line'; the board shows the spine gone and a 4 px square front view at 100 km - rewritten as four bands from the board"],
       "notVerified": ["any in-engine look, far-layer effect, lights / window glow", "world-view identity, faction, names, tech generation", "whether / where / how big a local access segment is (needs a story task)",
                       "collision, berthing and transfer flows", "LOD budgets and switch distances", "whether a military strategic-support ship is needed"],
       "tools": {"python": platform.python_version(), "numpy / PIL": "CPU only, no window, no GPU"}}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_CAPITAL_OK", len(allf))
