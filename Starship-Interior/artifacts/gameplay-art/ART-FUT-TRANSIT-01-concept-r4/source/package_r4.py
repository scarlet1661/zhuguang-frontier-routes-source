# ART-FUT-TRANSIT-01 r4 (Claude): package the r4 concept revision into ART-FUT-TRANSIT-01-concept-r4/staging - two new boards, the three raw
# perspective frames, machine data, editable sources, the first (failed) board draw, README - with a concept-only manifest and the FULL
# dependency hashes. Re-verifies the frozen packages file by file and never writes them. Refuses to run on a sealed staging.
# Usage: python package_r4.py <gameplay-art dir> <Codex evidence dir TransitR3-20261026> <KestrelExterior.blend> <font>
import sys, os, json, glob, shutil, hashlib, datetime, platform
GA, EV, BLEND, FONT = sys.argv[1:5]; B = os.path.join(GA, "ART-FUT-TRANSIT-01-concept-r4"); ST = os.path.join(B, "staging"); W = os.path.join(B, "work"); O = os.path.join(W, "out")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "r4 staging is sealed - make r5 instead"
D6 = os.path.join(GA, "ART-GP-006D-qinghe-terrain-material")
FROZEN = {"TRANSIT-01 r1": os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "staging"), "TRANSIT-01 r2": os.path.join(GA, "ART-FUT-TRANSIT-01-concept-r2", "staging"),
          "TRANSIT-01 r3": os.path.join(GA, "ART-FUT-TRANSIT-01-concept-r3", "staging"), "ART-GP-007": os.path.join(GA, "ART-GP-007-interceptor-concept", "staging"),
          "006D r5": os.path.join(D6, "staging-r5"), "006D r5-tool-fix": os.path.join(D6, "staging-r5-tool-fix"), "006D r5-tool-fix-r2": os.path.join(D6, "staging-r5-tool-fix-r2")}
packs = {}
for k, d in FROZEN.items():
    rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (k, bad)
    packs[k] = {"path": d.split("artifacts")[-1].replace("\\", "/"), "sha256sumsSha256": sha(os.path.join(d, "SHA256SUMS.txt")), "files": len(rows), "reverifiedAllMatch": True}
for sub in ("boards/persp", "data", "source", "history"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in ("TRANSIT-01-r4-seat-closure.png", "TRANSIT-01-r4-perspective.png"): shutil.copy2(os.path.join(O, f), os.path.join(ST, "boards", f))
for f in ("persp-default-orbit.png", "persp-pilot-seat.png", "persp-rear-reference.png"): shutil.copy2(os.path.join(O, f), os.path.join(ST, "boards", "persp", f))
for f in ("clearance-r4.json", "sat-crosscheck-r4.json", "perspective-r4.json", "measurements-r4.csv"): shutil.copy2(os.path.join(O, f), os.path.join(ST, "data", f))
shutil.copy2(os.path.join(W, "closure-r4.npz"), os.path.join(ST, "data", "closure-r4.npz"))
for f in glob.glob(os.path.join(W, "history", "*")): shutil.copy2(f, os.path.join(ST, "history", os.path.basename(f)))
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
CL = json.load(open(os.path.join(ST, "data", "clearance-r4.json"), encoding="utf-8")); PE = json.load(open(os.path.join(ST, "data", "perspective-r4.json"), encoding="utf-8")); XC = json.load(open(os.path.join(ST, "data", "sat-crosscheck-r4.json"), encoding="utf-8"))
assert XC["intersectingAllEqual"] and all(x["explainedByExactly2cmBoundary"] for x in XC["within2cmDifferences"])
T1 = os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "work")
deps = {"geometry (read-only dump of KestrelExterior.blend, made by TRANSIT-01 r1 source/dump_k01.py)": {"ART-FUT-TRANSIT-01-concept/work/k01_tris.npz": sha(os.path.join(T1, "k01_tris.npz")),
                                                                                                        "ART-FUT-TRANSIT-01-concept/work/k01.json": sha(os.path.join(T1, "k01.json")), "KestrelExterior.blend": sha(BLEND)},
        "Codex MAIN-185 engineering data (read)": {p: sha(os.path.join(EV, p)) for p in ("engineering-data.json", "reference-membership.json", "review.json")},
        "ART-GP-007 turret candidates (read)": {"ART-GP-007-interceptor-concept/staging/data/gp007-spec.json": sha(os.path.join(GA, "ART-GP-007-interceptor-concept", "staging", "data", "gp007-spec.json"))},
        "TRANSIT-01 r3 boxes (read)": {"ART-FUT-TRANSIT-01-concept-r3/staging/data/clearance-r3.json": sha(os.path.join(GA, "ART-FUT-TRANSIT-01-concept-r3", "staging", "data", "clearance-r3.json"))},
        "frozen packages (re-verified, not written)": packs, "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}}
cand = {k: {"status": v["status"], "boxM": v["boxM"], "exactSurfaceIntersection": {s: {kk: vv for kk, vv in d.items() if kk != "objects"} for s, d in v["exactSurfaceIntersection"].items()}} for k, v in CL["candidates"].items()}
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-FUT-TRANSIT-01-concept-r4", "task": "MAIN-185 TRANSIT r4 concept revision", "status": "awaiting Codex review",
       "conceptOnly": True, "unrealVerified": False, "installable": False, "runtimeKeysStage6": None, "main183ContractChanged": False, "stage6Started": False,
       "decision": {"preferred": "JC-C2 尾部收纳（不加长） (provisional)", "alternate": "JC-A2 低矮背脊整流罩 (A2f = its height-capped variant)", "notRecommended": ["JC-B (history)", "JC-A1", "JC-C1"], "installationApproved": False},
       "generated": now, "dependencies": deps,
       "fixes": {"1 reference sets": "exact collection identity + per-object membership; counts asserted equal to Codex (E 41876 / currentImportMatched 275300 / fullReferenceUnion 326346); 01c included only to catch interior entry",
                 "2 retired shells": "n01763, n01815-n01825, n01829-n01831 excluded (n01828 is a meshless parent); never a seat, datum or service hatch",
                 "3 A2 seat / closure": "exact current-import top 3.750 m (flat over the footprint); floor 3.770, A2 top 4.220 (+0.107 over 4.11286), A2f usable 0.343; closure 0.020 m, C2 closure 0.020-0.022 m; mounts " + CL["tbd"],
                 "4 wording": CL["wordingFixes"], "4b intersection": "exact triangle / box SAT per set; intersecting counts equal Codex's on every set",
                 "5 cameras": "default orbit / pilot seat from source (D6) + a non-preset rear reference; depth-buffer pixels; FOV read as horizontal, 16:9 frame"},
       "candidates": cand, "perspective": {k: {c: {"visible": v["candidates"][c]["visiblePixels"], "projected": v["candidates"][c]["projectedPixels"]} for c in ("C2", "A2", "A2f")} for k, v in PE["cameras"].items()},
       "codexRepliesD1toD7": "copied unchanged into data/clearance-r4.json; D5 plume / thermal and D7 service / mounting stay null - no numbers invented",
       "supersedes": {"ART-FUT-TRANSIT-01-concept-r3/staging/data/clearance-r3.json": "A2 / A2f seat, intersection method and the wording listed under fixes.4 -> data/clearance-r4.json (r3 kept unchanged)",
                      "ART-FUT-TRANSIT-01-concept-r3/staging/data/visibility-r3.json": "orthographic percentages -> data/perspective-r4.json"},
       "files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and "__pycache__" not in f),
       "failures": ["first clearance run stopped at an assertion: n01828 in Codex's absent list is a meshless parent node - the check now requires every meshed absent source to be excluded and the only meshless one to be n01828",
                    "first '2 cm' count used a closed box: two boxes with the same exact 2 cm margin split on float noise (C2 40, A2 0) - now +-1 um inclusive and strict counts",
                    "first seat / closure board: unclipped section lines, text over panel titles, panel D too small - panels drawn on their own canvases at true scale (first draw in history/)",
                    "MAIN-185 findings on r3: collection name mismatch, retired shell used as seat, over-stated wording - fixed here, r3 untouched"],
       "notVerified": ["landing / approach", "continuous mechanism sweeps (D2)", "plume and heat (D5)", "mounting structure / load path and service access (D7)", "orbit camera collision shortening in hangars",
                       "real aspect / DPI / HUD layering", "byte equality of reference meshes with current native meshes"],
       "suggestions": ["choose between C2 and A2 only after D5 / D7 exist: C2 is hidden in the default orbit view, A2 rises 0.107 m above the current top - both are product trade-offs",
                       "re-check on native meshes at the same section planes (x = 0, y = -6.65, z = 1.2)"],
       "tools": {"python": platform.python_version(), "numpy / PIL": "CPU only, no window, no GPU"}}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_R4_OK", len(allf))
