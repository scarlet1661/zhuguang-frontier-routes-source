# ART-FUT-DETAIL-01 (Claude, plan only): package the cockpit-console refinement plan - README, the annotated reference board, scripts - with a
# plan-only manifest. Reference images and Unreal data are referenced read-only by path + SHA-256, not copied. Nothing is modelled or rendered.
# Usage: python package_detail01.py <batch dir> <game root> <font>
import sys, os, json, glob, shutil, hashlib, datetime, platform
B, ROOT, FONT = sys.argv[1:4]; ST = os.path.join(B, "staging"); W = os.path.join(B, "work")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging sealed - make r2 instead"
for sub in ("source",): os.makedirs(os.path.join(ST, sub), exist_ok=True)
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md")); shutil.copy2(os.path.join(W, "out", "DETAIL-01-console-refs.png"), os.path.join(ST, "DETAIL-01-console-refs.png"))
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
P = lambda r: os.path.join(ROOT, *r.split("/"))
refs = {r: sha(P(r)) for r in ("Starship-Unreal-Lab/Automation/Evidence/LightingPreview/20261024-163441-751-Candidate/cockpit.png",
                               "Starship-Interior/artifacts/freight-art-v132/staging/signage/evidence/renders/after_W3_console_L.png",
                               "Starship-Interior/artifacts/cockpit-urp-v112/renders/after-cockpit-helm.png",
                               "Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/20261026-160235-7b448f62/stellar-10-03.png",
                               "Starship-Unreal-Lab/SourceData/import-manifest.json", "Starship-Unreal-Lab/SourceData/runtime-cabin-bindings.json",
                               "Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerInteraction.cpp")}
docs = {r + " (rolling, hash at read time)": sha(P(r)) for r in ("Starship-Unreal-Lab/Docs/ArtRequests.md", "Starship-Unreal-Lab/Docs/总体策划.md", "Starship-Interior/docs/并行开发.md")}
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-FUT-DETAIL-01-console-plan", "status": "plan only - not made, not verified in engine; awaiting Codex scope",
       "planOnly": True, "made": False, "rendered": False, "unrealVerified": False, "installable": False, "projectChanged": False, "silhouetteCollisionInteractionChanged": False, "generated": now,
       "sample": {"object": "cockpit main console (ConsoleBridge part_00076, Cockpit_n00075 body/plinth part_02260/02261, inserts part_00077/00089/00100, returns part_00095/00106, main screen group Node_0078, left screen group Node_0120, throttle / stick / toggles)",
                  "keep": {"instrument0": "(849.1, 0, 130.9) 117 x 58.5 cm", "instrument1": "(835.6, -126.3, 130.7) 60.3 x 30.6 cm", "seat": "(660, 0, 136)", "bridge": "(835, 126, 131)",
                           "eye": "(725, 0, 187) FOV 76", "colliders": ["contact_0188", "contact_0189", "contact_0192", "contact_0194"], "audits": ["cockpit open passage", "helm seat"]}},
       "dependencies": {"references read-only (not copied)": refs, "docs": docs, "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}},
       "files": None, "notVerified": ["everything - no model, texture or render exists yet", "all dimensions in the README are suggestions to test on the sample", "budgets: Codex to measure"]}
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json", "manifest.json") and "__pycache__" not in f)
man["files"] = sorted([rel(f) for f in files] + ["manifest.json", "FILELIST.json", "SHA256SUMS.txt"])
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); files.append(os.path.join(ST, "manifest.json")); files.sort()
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_DETAIL01_OK", len(allf))
