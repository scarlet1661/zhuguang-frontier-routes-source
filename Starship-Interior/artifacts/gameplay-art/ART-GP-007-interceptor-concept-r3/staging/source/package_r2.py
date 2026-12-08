# ART-GP-007 r2 (Claude, MAIN-186): package the local supplement into ART-GP-007-interceptor-concept-r2/staging - only the changed icons,
# the 24 px diagnostics, new boards / data, the frozen r1 source copy with its one edited file, the first (failed) icon output and README -
# with an exact local diff against r1 (changed / unchanged by SHA) and the full dependency hashes. r1 and TRANSIT r4 are re-verified file by
# file and never written. Refuses to run on a sealed staging.
# Usage: python package_r2.py <gameplay-art dir> <reference-membership.json> <MAIN-186 review.json> <ArtRequests.md> <KestrelExterior.blend> <font>
import sys, os, json, glob, shutil, hashlib, datetime, platform
GA, MEMB, REV, AR, BLEND, FONT = sys.argv[1:7]; B = os.path.join(GA, "ART-GP-007-interceptor-concept-r2"); ST = os.path.join(B, "staging"); W = os.path.join(B, "work"); O = os.path.join(W, "out")
R1 = os.path.join(GA, "ART-GP-007-interceptor-concept", "staging"); TR4 = os.path.join(GA, "ART-FUT-TRANSIT-01-concept-r4", "staging")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p, base=None): return os.path.relpath(p, base or ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "GP-007 r2 staging is sealed - make r3 instead"
packs = {}
for k, d in (("ART-GP-007 r1", R1), ("ART-FUT-TRANSIT-01 r4", TR4)):
    rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (k, bad)
    packs[k] = {"path": d.split("artifacts")[-1].replace("\\", "/"), "sha256sumsSha256": sha(os.path.join(d, "SHA256SUMS.txt")), "files": len(rows), "reverifiedAllMatch": True}
assert packs["ART-GP-007 r1"]["sha256sumsSha256"] == "1758b58224f1bc386185ec3a8a7cc69a5b1d0e55b30c20ab9ec9ddae0e282f14"
IC2 = os.path.join(O, "icons"); FAM = ("tgt_hostile", "tgt_hostile_armed", "tgt_retreating", "tgt_disabled"); changed, unchanged = {}, {}
for px in ("64", "48"):
    for f in sorted(os.listdir(os.path.join(IC2, px))):
        a, b = sha(os.path.join(R1, "icons", px, f)), sha(os.path.join(IC2, px, f)); key = "icons/%s/%s" % (px, f)
        if a == b: unchanged[key] = a
        else: changed[key] = {"r1": a, "r2": b}
assert sorted(changed) == sorted("icons/%s/%s.png" % (px, n) for px in ("64", "48") for n in FAM), sorted(changed)
for sub in ("boards", "data", "icons/64", "icons/48", "icons/24", "source", "history/icons-hk090-without-border-guard/64", "history/icons-hk090-without-border-guard/48"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for k in changed: shutil.copy2(os.path.join(IC2, *k.split("/")[1:]), os.path.join(ST, *k.split("/")))
for f in glob.glob(os.path.join(IC2, "24", "*.png")): shutil.copy2(f, os.path.join(ST, "icons", "24", os.path.basename(f)))
shutil.copy2(os.path.join(IC2, "icons.json"), os.path.join(ST, "icons", "icons.json"))
for n in FAM:
    for px in ("64", "48"): shutil.copy2(os.path.join(W, "history", "icons-hk090-without-border-guard", px, n + ".png"), os.path.join(ST, "history", "icons-hk090-without-border-guard", px, n + ".png"))
for f in ("GP007-r2-turret-reference.png", "GP007-r2-icon-margin.png", "GP007-r2-state-channels.png"): shutil.copy2(os.path.join(O, f), os.path.join(ST, "boards", f))
for f in ("turret-occlusion-r2.json", "icon-margin-r2.json", "state-independence.json"): shutil.copy2(os.path.join(O, f), os.path.join(ST, "data", f))
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
srcdiff = {}
for f in sorted(glob.glob(os.path.join(R1, "source", "*.py"))):
    a, b = sha(f), sha(os.path.join(ST, "source", os.path.basename(f))); srcdiff["source/" + os.path.basename(f)] = {"r1": a, "r2": b, "changed": a != b}
assert [k for k, v in srcdiff.items() if v["changed"]] == ["source/gp007_icons.py"], srcdiff
TO = json.load(open(os.path.join(ST, "data", "turret-occlusion-r2.json"), encoding="utf-8")); IM = json.load(open(os.path.join(ST, "data", "icon-margin-r2.json"), encoding="utf-8"))
T1W = os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "work")
deps = {"task": {"ArtRequests.md section": "MAIN-186 (rolling document - hash at read time below)", "Starship-Unreal-Lab/Docs/ArtRequests.md": sha(AR),
                 "Automation/Evidence/ConceptReview186-20261026/review.json": sha(REV)},
        "geometry (read-only dump of KestrelExterior.blend by TRANSIT-01 r1 dump_k01.py)": {"ART-FUT-TRANSIT-01-concept/work/k01_tris.npz": sha(os.path.join(T1W, "k01_tris.npz")), "ART-FUT-TRANSIT-01-concept/work/k01.json": sha(os.path.join(T1W, "k01.json")), "KestrelExterior.blend": sha(BLEND)},
        "Automation/Evidence/TransitR3-20261026/reference-membership.json": sha(MEMB),
        "ART-GP-007 r1 data/gp007-spec.json (turret assumption)": sha(os.path.join(R1, "data", "gp007-spec.json")),
        "ART-FUT-TRANSIT-01 r4 data/clearance-r4.json (pod candidates)": sha(os.path.join(TR4, "data", "clearance-r4.json")),
        "packages re-verified (not written)": packs, "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}}
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-GP-007-interceptor-concept-r2", "supplementOf": "ART-GP-007-interceptor-concept (r1, 1e49d26)", "task": "MAIN-186 GP007 local corrections",
       "status": "awaiting Codex review", "conceptOnly": True, "installable": False, "unrealVerified": False, "runtimeKeys": None, "stage4Implemented": False,
       "generated": now, "dependencies": deps,
       "localDiff": {"icons changed (r1 -> r2)": changed, "unchangedFromR1 (use the r1 files)": unchanged, "source": srcdiff,
                     "added": ["icons/24/* (diagnostic only)", "boards/GP007-r2-*.png", "data/turret-occlusion-r2.json", "data/icon-margin-r2.json", "data/state-independence.json",
                               "source/gp007_r2_turret.py", "source/gp007_r2_boards.py", "source/package_r2.py", "history/icons-hk090-without-border-guard/*"],
                     "r1 boards / data kept as delivered": ["boards/GP007-silhouette.png", "boards/GP007-id-chart.png", "boards/GP007-weapon-damage.png", "data/turret-occlusion.json (export-only basis, still reproducible)"]},
       "turret": {s: {k: {kk: v[kk] for kk in ("baseTopZM", "baseUnevenM", "pivotZM", "maxMaskDeg", "maxMaskAzimuthDeg", "maxMaskObject")} for k, v in r["candidates"].items()} for s, r in TO["results"].items()},
       "jointWithTransit": {k: {kk: v[kk] for kk in ("ringGapXYM", "barrelReachGapXYM")} for k, v in TO["jointWithTransit"].items()},
       "icons": {"hostileFamilyScale": 0.9, "borderGuard": IM["borderGuard"], "unique24pxAlphaMasks": IM["unique24pxAlphaMasks"]},
       "files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and "__pycache__" not in f),
       "failures": ["first icon output (scale 0.9 only) still had alpha 2 inside the outer 2 px of tgt_hostile_armed at 64 and 48 px - border guard added (history/)",
                    "first icons.json marked the 20 component glyphs (already 0.66 in r1) as r2 changes - the flag now marks only the 4 guarded markers; those files are byte-identical to r1",
                    "board fixes: overlapping pod labels, a too-short icon board that cut the notes, and a self-invented rule ('exterior damage stays until port overhaul') replaced by 'decided by runtime / design'"],
       "notVerified": ["runtime HUD filtering / TAA / atlas packing", "native-mesh occlusion", "firing arc, pitch and stow sweeps", "muzzle flash and heat"],
       "suggestions": ["choose T1 / T2 only after Codex fixes the arc and stow motion; T2 must allow for antenna n01894 at azimuth 346 deg", "the same border guard can bring the five *_isolated glyphs to the 2 px rule (removed alpha <= 3)"],
       "tools": {"python": platform.python_version(), "numpy / PIL": "CPU only, no window, no GPU"}}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_GP007_R2_OK", len(allf))
