# ART-GP-007 r3 (Claude, MAIN-187): package the r3 overlay into ART-GP-007-interceptor-concept-r3/staging - the 20 repaired icon files, the
# 15 24 px diagnostics, boards, data, the rejected bracket option and the first sightline draw, frozen r2 source copies + r3 scripts, README -
# with the explicit composite "r1 base + r2 overlay + r3 overlay" (every icons/{64,48} path -> layer, package path, SHA-256), the local diff
# and full dependency hashes. r1, r2 and TRANSIT r4 are re-verified file by file and never written. Refuses a sealed staging.
# Usage: python package_r3.py <gameplay-art dir> <Evidence dir> <ArtRequests.md> <KestrelExterior.blend> <font>
import sys, os, json, glob, shutil, hashlib, datetime, platform
GA, EV, AR, BLEND, FONT = sys.argv[1:6]; B = os.path.join(GA, "ART-GP-007-interceptor-concept-r3"); ST = os.path.join(B, "staging"); W = os.path.join(B, "work"); O = os.path.join(W, "out")
R1 = os.path.join(GA, "ART-GP-007-interceptor-concept", "staging"); R2 = os.path.join(GA, "ART-GP-007-interceptor-concept-r2", "staging"); TR4 = os.path.join(GA, "ART-FUT-TRANSIT-01-concept-r4", "staging")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "GP-007 r3 staging is sealed - make r4 instead"
packs = {}
for k, d, want in (("ART-GP-007 r1", R1, "1758b58224f1bc386185ec3a8a7cc69a5b1d0e55b30c20ab9ec9ddae0e282f14"), ("ART-GP-007 r2", R2, "d36b214d0a778c668c13eabfe4dda477002f2e9ecd4261f2264f120aa4deb6dc"),
                   ("ART-FUT-TRANSIT-01 r4", TR4, "4b6480ff2d7d94e8d355d3113887f8a779b27f1b29cc19eaf059aa49ae431133")):
    rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (k, bad)
    s = sha(os.path.join(d, "SHA256SUMS.txt")); assert s == want, (k, s)
    packs[k] = {"path": d.split("artifacts")[-1].replace("\\", "/"), "sha256sumsSha256": s, "files": len(rows), "reverifiedAllMatch": True}
I3 = os.path.join(O, "icons"); R3J = json.load(open(os.path.join(I3, "r3-icons.json"), encoding="utf-8"))
for sub in ("boards", "data", "icons/64", "icons/48", "icons/24", "source", "history/icons-brackets-inset3-w42-fused/64", "history/icons-brackets-inset3-w42-fused/48"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
deliv = sorted("icons/%d/%s.png" % (r["size"], r["key"]) for r in R3J["rows"] if r["delivered"]); assert len(deliv) == 20
for p in deliv: shutil.copy2(os.path.join(I3, *p.split("/")[1:]), os.path.join(ST, *p.split("/")))
for f in glob.glob(os.path.join(I3, "24", "*.png")): shutil.copy2(f, os.path.join(ST, "icons", "24", os.path.basename(f)))
shutil.copy2(os.path.join(I3, "r3-icons.json"), os.path.join(ST, "icons", "r3-icons.json"))
for px in ("64", "48"):
    for f in glob.glob(os.path.join(W, "history", "icons-brackets-inset3-w42-fused", px, "*_isolated.png")): shutil.copy2(f, os.path.join(ST, "history", "icons-brackets-inset3-w42-fused", px, os.path.basename(f)))
shutil.copy2(os.path.join(W, "history", "GP007-r3-sightline-first-draw.png"), os.path.join(ST, "history", "GP007-r3-sightline-first-draw.png"))
for f in ("GP007-r3-icon-margin.png", "GP007-r3-sightline.png"): shutil.copy2(os.path.join(O, f), os.path.join(ST, "boards", f))
for f in ("icon-composite-r3.json", "sightline-r3.json"): shutil.copy2(os.path.join(O, f), os.path.join(ST, "data", f))
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
# composite: every icons/{64,48} path resolved against the three layers, with the layer's package path and the file hash
CMP = json.load(open(os.path.join(ST, "data", "icon-composite-r3.json"), encoding="utf-8")); LAYER = {"r1": R1, "r2": R2, "r3": ST}; comp = {}
for p, v in CMP["files"].items():
    src = os.path.join(LAYER[v["layer"]], *p.split("/")); assert sha(src) == v["sha256"], p
    comp[p] = {"layer": v["layer"], "package": LAYER[v["layer"]].split("artifacts")[-1].replace("\\", "/") if v["layer"] != "r3" else "this package", "sha256": v["sha256"]}
assert sum(v["layer"] == "r3" for v in comp.values()) == 20 and sorted(p for p, v in comp.items() if v["layer"] == "r3") == deliv
srcdiff = {}
for f in sorted(glob.glob(os.path.join(R2, "source", "*.py"))):
    a, b = sha(f), sha(os.path.join(ST, "source", os.path.basename(f))); srcdiff["source/" + os.path.basename(f)] = {"r2": a, "r3": b, "changed": a != b}
assert not any(v["changed"] for v in srcdiff.values()), srcdiff
SL = json.load(open(os.path.join(ST, "data", "sightline-r3.json"), encoding="utf-8")); T1W = os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "work")
deps = {"task": {"ArtRequests.md section": "MAIN-187 (rolling document - hash at read time)", "Starship-Unreal-Lab/Docs/ArtRequests.md": sha(AR),
                 "Automation/Evidence/TransitR4-20261027/review.json": sha(os.path.join(EV, "TransitR4-20261027", "review.json")),
                 "Automation/Evidence/TransitR4-20261027/gp007-r2-review.json": sha(os.path.join(EV, "TransitR4-20261027", "gp007-r2-review.json"))},
        "geometry (read-only dump of KestrelExterior.blend by TRANSIT-01 r1 dump_k01.py)": {"ART-FUT-TRANSIT-01-concept/work/k01_tris.npz": sha(os.path.join(T1W, "k01_tris.npz")), "ART-FUT-TRANSIT-01-concept/work/k01.json": sha(os.path.join(T1W, "k01.json")), "KestrelExterior.blend": sha(BLEND)},
        "Automation/Evidence/TransitR3-20261026/reference-membership.json": sha(os.path.join(EV, "TransitR3-20261026", "reference-membership.json")),
        "ART-GP-007 r2 data/turret-occlusion-r2.json (pivots, ring XY gaps)": sha(os.path.join(R2, "data", "turret-occlusion-r2.json")),
        "ART-FUT-TRANSIT-01 r4 data/clearance-r4.json (pod boxes)": sha(os.path.join(TR4, "data", "clearance-r4.json")),
        "packages re-verified (not written)": packs, "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}}
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-GP-007-interceptor-concept-r3", "overlayOf": ["ART-GP-007-interceptor-concept (r1)", "ART-GP-007-interceptor-concept-r2 (r2)"], "task": "MAIN-187 GP007 r3 local overlay",
       "status": "awaiting Codex review", "conceptOnly": True, "installable": False, "unrealVerified": False, "runtimeKeys": None, "runtimeKeysStage6": None, "main183Changed": False, "generated": now,
       "dependencies": deps, "compositeIcons": {"rule": "resolve icons/{64,48}/<name>.png from r3, else r2, else r1 (layers below)", "layers": {"r1": packs["ART-GP-007 r1"]["path"] + "/icons", "r2": packs["ART-GP-007 r2"]["path"] + "/icons", "r3": "this package /icons"},
                                                "files": comp, "audit": {"allStrict2pxZero": CMP["allStrict2pxZero"], "uniqueAlphaMasks": CMP["uniqueAlphaMasks"], "layers": CMP["layers"]}},
       "localDiff": {"icons r3 (replace r1)": {p: {"r1": sha(os.path.join(R1, *p.split("/"))), "r3": sha(os.path.join(ST, *p.split("/")))} for p in deliv},
                     "modifiers": {"insetUnits64Frame": R3J["insetUnits64Frame"], "strokeUnits64Frame": R3J["strokeUnits64Frame"], "glyphBodiesUnchanged": True, "borderPixelsCleared": 0},
                     "notRedrawn": ["normal glyphs", "hostile family (r2)", "degraded / failed 64 px (r1)", "every other size"], "source": srcdiff,
                     "added": ["icons/24/* (15, diagnostic only)", "icons/r3-icons.json", "boards/GP007-r3-*.png", "data/icon-composite-r3.json", "data/sightline-r3.json",
                               "source/gp007_r3_icons.py", "source/gp007_r3_rays.py", "source/gp007_r3_boards.py", "source/package_r3.py", "history/*"]},
       "sightline": {"witnessRaysReproduced": all(w["agree"]["newFirstBlocker"] for w in SL["witnessRays"]), "azimuth180Bands": {k: v["bandDeg"] for k, v in SL["azimuth180Sweep"].items()},
                     "deployedBarrelContactGapM": {k: v["deployedBarrelContact"]["gapM"] for k, v in SL["fiveThings"].items()}, "decision": "C2 preferred / A2 alternate unchanged; no ship, pod, mount or arc change"},
       "files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and "__pycache__" not in f),
       "failures": ["first bracket option (stroke 4.2, inset 3.0) cleared the border but fused the left bracket with the propulsion nacelle (valley 105 / 49) - rejected, kept in history/",
                    "first valley probe measured the bracket bar itself (all 255) - rewritten as the minimum between the first two >= 200 runs",
                    "first sightline board: unclipped section lines crossed into the next panel and table, C2 below the panel - panels on own canvases (history/)"],
       "notVerified": ["runtime HUD filtering / TAA / atlas, 24 px legibility", "full firing arcs, other azimuths, stow path, recoil, muzzle devices", "heat / plume (D5), load path and service (D7)",
                       "rays on native meshes", "effect of the closure skirts on occlusion (boxes exclude them)"],
       "suggestions": ["if A2 is chosen, T2 loses roughly 20 deg of rearward depression on the az-180 plane - a firing-arc trade-off for Codex, not something to flatten by squashing A2 or limiting the turret",
                       "a real 24 px HUD size needs its own modifier placement", "C2's effect on arcs needs Codex's arc definition and a full azimuth sweep"],
       "tools": {"python": platform.python_version(), "numpy / PIL": "CPU only, no window, no GPU"}}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_GP007_R3_OK", len(allf))
