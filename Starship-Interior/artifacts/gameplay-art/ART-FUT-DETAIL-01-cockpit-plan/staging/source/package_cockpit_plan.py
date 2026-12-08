# ART-FUT-DETAIL-01 (Claude, plan only): package the cockpit main-console refinement plan - README, interface checklist, annotated screenshots,
# measured data, scripts, first draw - with a plan-only manifest. Screenshots and Unreal data are referenced read-only by path + SHA-256; the earlier
# console-plan draft is re-verified and left frozen. Nothing is modelled or rendered.
# Usage: python package_cockpit_plan.py <gameplay-art dir> <game root> <font>
import sys, os, json, glob, shutil, hashlib, datetime, platform
GA, ROOT, FONT = sys.argv[1:4]; B = os.path.join(GA, "ART-FUT-DETAIL-01-cockpit-plan"); ST = os.path.join(B, "staging"); W = os.path.join(B, "work"); O = os.path.join(W, "out")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging sealed - make r2 instead"
OLD = os.path.join(GA, "ART-FUT-DETAIL-01-console-plan", "staging"); rows = [l.split(None, 1) for l in open(os.path.join(OLD, "SHA256SUMS.txt"), encoding="utf-8") if l.strip()]
assert not [f for h, f in rows if sha(os.path.join(OLD, f.strip())) != h] and sha(os.path.join(OLD, "SHA256SUMS.txt")) == "33d83b7d39a8c344b644518474b98934a2e8a14d7cb0a0d6895bae0b84a9d627"
for sub in ("source", "data", "history"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in ("README.md", "INTERFACES.md"): shutil.copy2(os.path.join(W, f), os.path.join(ST, f))
shutil.copy2(os.path.join(O, "DETAIL-01-cockpit-shots.png"), os.path.join(ST, "DETAIL-01-cockpit-shots.png")); shutil.copy2(os.path.join(O, "data", "console-measure.json"), os.path.join(ST, "data", "console-measure.json"))
for f in glob.glob(os.path.join(W, "history", "*")): shutil.copy2(f, os.path.join(ST, "history", os.path.basename(f)))
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
P = lambda r: os.path.join(ROOT, *r.split("/"))
refs = {r: sha(P(r)) for r in ("Starship-Unreal-Lab/Automation/Evidence/LightingPreview/20261024-163441-751-Candidate/cockpit.png",
                               "Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/20261026-160235-7b448f62/stellar-10-03.png",
                               "Starship-Interior/artifacts/freight-art-v132/staging/signage/evidence/renders/after_W3_console_L.png",
                               "Starship-Unreal-Lab/SourceData/import-manifest.json", "Starship-Unreal-Lab/SourceData/runtime-cabin-bindings.json",
                               "Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerInteraction.cpp",
                               "Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerFlight.cpp")}
docs = {r + " (rolling, hash at read time)": sha(P(r)) for r in ("Starship-Unreal-Lab/Docs/ArtRequests.md", "Starship-Unreal-Lab/Docs/总体策划.md", "Starship-Interior/docs/并行开发.md")}
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-FUT-DETAIL-01-cockpit-plan", "status": "plan only - not made, not verified in engine; awaiting Codex interface answers",
       "planOnly": True, "made": False, "rendered": False, "unrealVerified": False, "installable": False, "projectChanged": False,
       "unchanged": ["layout", "driving view", "collision", "interaction", "mechanism animation", "project files"], "frozenDimensionsOrBudgets": None,
       "issues": {"model": ["M1 scale", "M2 thickness", "M3 bevels", "M4 seams", "M5 connection structure"], "material": ["T1 colour", "T2 roughness / wear", "T3 screen glass response"]},
       "sample": "left wing station: ConsoleInsertLeft, ConsoleReturnLeft, ConsoleBridge left segment, Node_0120 (instrument1), throttle 0158-0160 + 1277-1293, buttons 0099-0102, knobs 1216-1221, CockpitLabel_1272; material pass first, model pass second",
       "supersedes": {"draft": "ART-FUT-DETAIL-01-console-plan/staging (frozen, SHA256SUMS 33d83b7d...a627, re-verified)"},
       "dependencies": {"references read-only (not copied)": refs, "docs": docs, "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}},
       "files": None, "notVerified": ["no model, texture or render exists", "all sizes in README are trial values for the sample", "budgets and texel density: Codex to measure"],
       "tools": {"python": platform.python_version(), "PIL": "CPU only, no window, no GPU"}}
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json", "manifest.json") and "__pycache__" not in f)
man["files"] = sorted([rel(f) for f in files] + ["manifest.json", "FILELIST.json", "SHA256SUMS.txt"])
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); files = sorted(files + [os.path.join(ST, "manifest.json")])
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_COCKPIT_PLAN_OK", len(allf))
