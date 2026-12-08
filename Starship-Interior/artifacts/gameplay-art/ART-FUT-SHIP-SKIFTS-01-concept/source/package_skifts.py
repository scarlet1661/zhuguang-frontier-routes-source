# ART-FUT-SHIP-SKIFTS-01 (Claude): package the port / transfer boat concept - boards, data, sources (incl. the frozen shared modules), the first
# role-board draw, README - with a concept-only manifest and full dependency hashes. Re-verifies SHIP-ROLES-01 and GP-007 r1 (read-only inputs).
# Usage: python package_skifts.py <batch dir> <game root> <font>
import sys, os, json, glob, shutil, hashlib, datetime, platform
B, ROOT, FONT = sys.argv[1:4]; ST = os.path.join(B, "staging"); W = os.path.join(B, "work"); O = os.path.join(W, "out"); GA = os.path.join(ROOT, "Starship-Interior", "artifacts", "gameplay-art")
SR = os.path.join(GA, "ART-FUT-SHIP-ROLES-01-concept"); G7 = os.path.join(GA, "ART-GP-007-interceptor-concept", "staging"); T1W = os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "work")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging sealed - make r2 instead"
packs = {}
for k, d in (("ART-FUT-SHIP-ROLES-01", os.path.join(SR, "staging")), ("ART-GP-007 r1", G7)):
    rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (k, bad)
    packs[k] = {"sha256sumsSha256": sha(os.path.join(d, "SHA256SUMS.txt")), "files": len(rows), "reverifiedAllMatch": True}
for f in ("gp007_common.py", "ship_roles_common.py", "ship_roles_models.py"): assert sha(os.path.join(B, "source", f)) == sha(os.path.join(SR, "staging", "source", f)), f
for sub in ("boards", "data", "source", "history"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in glob.glob(os.path.join(O, "boards", "*.png")): shutil.copy2(f, os.path.join(ST, "boards", os.path.basename(f)))
for f in glob.glob(os.path.join(O, "data", "*.json")): shutil.copy2(f, os.path.join(ST, "data", os.path.basename(f)))
for f in glob.glob(os.path.join(W, "history", "*")): shutil.copy2(f, os.path.join(ST, "history", os.path.basename(f)))
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
SK = json.load(open(os.path.join(ST, "data", "skifts.json"), encoding="utf-8")); RD = json.load(open(os.path.join(ST, "data", "readability-skifts.json"), encoding="utf-8"))
docs = os.path.join(ROOT, "Starship-Unreal-Lab", "Docs")
deps = {"design (read)": {"Starship-Unreal-Lab/Docs/ArtRequests.md (ship table row ART-FUT-SHIP-SKIFTS; rolling document)": sha(os.path.join(docs, "ArtRequests.md")),
                          "Starship-Unreal-Lab/Docs/总体策划.md": sha(os.path.join(docs, "总体策划.md")),
                          "Starship-Interior/artifacts/ship-class-proposal/飞船分级策划提案.md (蜂鸟 / 啄木鸟 names, 艇级 0-4U candidate)": sha(os.path.join(ROOT, "Starship-Interior", "artifacts", "ship-class-proposal", "飞船分级策划提案.md"))},
        "geometry (read-only)": {"ART-FUT-TRANSIT-01-concept/work/k01_tris.npz": sha(os.path.join(T1W, "k01_tris.npz")), "ART-FUT-TRANSIT-01-concept/work/k01.json": sha(os.path.join(T1W, "k01.json")),
                                 "ART-FUT-SHIP-ROLES-01-concept/work/s02_tris.npz": sha(os.path.join(SR, "work", "s02_tris.npz")), "ART-FUT-SHIP-ROLES-01-concept/work/s02.json": sha(os.path.join(SR, "work", "s02.json")),
                                 "ART-FUT-SHIP-ROLES-01-concept/work/c03v21_tris.npz": sha(os.path.join(SR, "work", "c03v21_tris.npz")), "ART-FUT-SHIP-ROLES-01-concept/work/c03v21.json": sha(os.path.join(SR, "work", "c03v21.json"))},
        "frozen shared modules (byte-identical to SHIP-ROLES-01 staging/source)": {f: sha(os.path.join(B, "source", f)) for f in ("gp007_common.py", "ship_roles_common.py", "ship_roles_models.py")},
        "packages re-verified (not written)": packs, "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}}
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-FUT-SHIP-SKIFTS-01-concept", "status": "concept - awaiting Codex review (row status: 等实际任务)", "conceptOnly": True, "installable": False, "unrealVerified": False,
       "state": "parked display", "generated": now, "artRequestsRow": SK["artRequestsRow"], "boats": SK["boats"], "rules": SK["rules"], "notFrozen": SK["notFrozen"],
       "readability": {"allPass": RD["allPass"], "baseline": RD["baseline"], "checks": len(RD["checks"]), "note": RD["note"]}, "dependencies": deps,
       "files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and "__pycache__" not in f),
       "failures": ["first role board: the closed side door (HB) and the tool bays (WP) had numbers but no drawn zone - dashed outlines added (history/)",
                    "two script runs stopped before any output (interceptor taken from the wrong module; the figure's triangle list passed unconverted) - fixed"],
       "notVerified": ["any in-engine look", "placement, collision and the 005 / 005B pad protection zones", "hover / turn poses and the tool-beak reach", "fit as a medium carrier's craft", "livery, numbering, markings", "the actual task (no resource ticket before it)"],
       "tools": {"python": platform.python_version(), "numpy / PIL": "CPU only, no window, no GPU"}}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_SKIFTS_OK", len(allf))
