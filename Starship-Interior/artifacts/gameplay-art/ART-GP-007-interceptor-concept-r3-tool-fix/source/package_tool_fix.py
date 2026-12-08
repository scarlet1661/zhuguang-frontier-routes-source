# ART-GP-007 r3-tool-fix (Claude, MAIN-189): package the two repaired check tools, their regenerated evidence, the regression results, the
# local diff against the r3 sources and README into ART-GP-007-interceptor-concept-r3-tool-fix/staging. The r3 icons are NOT re-packaged: the
# fixed tool's re-render must be byte-identical to r3 (asserted) and the manifest references r3's files by path + SHA-256. r1, r2, r3,
# TRANSIT r4 and WORLD-01 r2 are re-verified file by file and never written. Refuses a sealed staging or a failing test run.
# Usage: python package_tool_fix.py <gameplay-art dir> <Evidence dir> <ArtRequests.md> <并行开发.md>
import sys, os, json, glob, shutil, hashlib, datetime, platform, difflib
GA, EV, AR, LOG = sys.argv[1:5]; B = os.path.join(GA, "ART-GP-007-interceptor-concept-r3-tool-fix"); ST = os.path.join(B, "staging"); W = os.path.join(B, "work"); O = os.path.join(W, "out")
R1, R2, R3 = (os.path.join(GA, d, "staging") for d in ("ART-GP-007-interceptor-concept", "ART-GP-007-interceptor-concept-r2", "ART-GP-007-interceptor-concept-r3"))
TR4 = os.path.join(GA, "ART-FUT-TRANSIT-01-concept-r4", "staging"); WR2 = os.path.join(GA, "ART-FUT-WORLD-01-proposal-r2", "staging"); T1W = os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "work")
E9 = os.path.join(EV, "GP007R3-20261027")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
def pkg(p): return p.split("artifacts")[-1].replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "tool-fix staging is sealed - make a new folder instead"
packs = {}
for k, d, want in (("ART-GP-007 r1", R1, "1758b58224f1bc386185ec3a8a7cc69a5b1d0e55b30c20ab9ec9ddae0e282f14"), ("ART-GP-007 r2", R2, "d36b214d0a778c668c13eabfe4dda477002f2e9ecd4261f2264f120aa4deb6dc"),
                   ("ART-GP-007 r3", R3, "4208fb5109a7a834ba232e2b7d0d23fc67c76e25f8b778c24ba23943fdfee84d"), ("ART-FUT-TRANSIT-01 r4", TR4, "4b6480ff2d7d94e8d355d3113887f8a779b27f1b29cc19eaf059aa49ae431133"),
                   ("ART-FUT-WORLD-01 r2", WR2, "018653104e8bbd93a97c6e60ac49932680bb071a7437e18293c5c645178d979e")):
    rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (k, bad)
    s = sha(os.path.join(d, "SHA256SUMS.txt")); assert s == want, (k, s)
    packs[k] = {"path": pkg(d), "sha256sumsSha256": s, "files": len(rows), "reverifiedAllMatch": True}
TR = json.load(open(os.path.join(O, "test-results.json"), encoding="utf-8")); assert TR["summary"]["failed"] == 0 and TR["summary"]["cases"] == 80, TR["summary"]
I3 = os.path.join(O, "icons"); pngs = sorted(glob.glob(os.path.join(I3, "*", "*.png"))); assert len(pngs) == 35
icons_ref = {}
for f in pngs:
    p = "icons/" + os.path.relpath(f, I3).replace("\\", "/"); r3f = os.path.join(R3, *p.split("/")); assert sha(f) == sha(r3f), p          # byte-identical re-render, nothing re-packaged
    icons_ref[p] = {"package": pkg(R3), "sha256": sha(r3f), "reRenderedByFixedToolIdentical": True}
for sub in ("source", "data", "diff"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
for src, dst in ((os.path.join(O, "sightline-r3.json"), "sightline-r3.json"), (os.path.join(I3, "r3-icons.json"), "r3-icons.json"), (os.path.join(O, "test-results.json"), "test-results.json")):
    shutil.copy2(src, os.path.join(ST, "data", dst))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
srcdiff = {}
for f in sorted(glob.glob(os.path.join(ST, "source", "*.py"))):
    n = os.path.basename(f); old = os.path.join(R3, "source", n)
    if not os.path.exists(old): srcdiff["source/" + n] = {"r3": None, "toolFix": sha(f), "status": "added"}; continue
    a = open(old, encoding="utf-8").read().splitlines(keepends=True); b = open(f, encoding="utf-8").read().splitlines(keepends=True)
    dt = "".join(difflib.unified_diff(a, b, "ART-GP-007-interceptor-concept-r3/staging/source/" + n, "ART-GP-007-interceptor-concept-r3-tool-fix/staging/source/" + n))
    open(os.path.join(ST, "diff", n + ".diff"), "w", encoding="utf-8", newline="\n").write(dt)
    srcdiff["source/" + n] = {"r3": sha(old), "toolFix": sha(f), "status": "changed", "diff": "diff/" + n + ".diff",
                              "linesRemoved": sum(1 for x in dt.splitlines() if x.startswith("-") and not x.startswith("---")), "linesAdded": sum(1 for x in dt.splitlines() if x.startswith("+") and not x.startswith("+++"))}
assert sorted(k for k, v in srcdiff.items() if v["status"] == "changed") == ["source/gp007_r3_icons.py", "source/gp007_r3_rays.py"], srcdiff
NEW = json.load(open(os.path.join(ST, "data", "sightline-r3.json"), encoding="utf-8")); NR = json.load(open(os.path.join(E9, "numerical-regression.json"), encoding="utf-8"))
cases = {c["case"]: c for c in TR["cases"]}; chg = next(c for c in TR["cases"] if c["case"].startswith("rows changed by the fix"))["changedRows"]
EXACT = {s["elevationDeg"]: s["exactSharedEdge"]["distanceM"] for s in NR["raySeams"]}
for c in chg: c["codexExactM"] = EXACT[c["el"]]
I3J = json.load(open(os.path.join(ST, "data", "r3-icons.json"), encoding="utf-8"))
gaps = {"icons/%d/%s.png" % (r["size"], r["key"]): {"delivered": r["delivered"], "r3Legacy": r["bracketBodyValleyR3Legacy"]["after"],
        "fixed": {x: r["bracketBodyGap"]["after"][x] for x in ("status", "pairs", "worst", "fusedPairs", "pass")}} for r in I3J["rows"] if "bracketBodyGap" in r}
deps = {"task": {"ArtRequests.md section": "MAIN-189 (rolling document - hash at read time)", "Starship-Unreal-Lab/Docs/ArtRequests.md": sha(AR),
                 "Starship-Interior/docs/并行开发.md (rolling shared log - hash at read time)": sha(LOG)},
        "MAIN-189 evidence (read only)": {"Automation/Evidence/GP007R3-20261027/" + p: sha(os.path.join(E9, *p.split("/"))) for p in
                                          ("review.json", "numerical-regression.json", "icons.json", "redelivery-120046.json", "run-114531-856442/review.json", "run-114531-856442/rays.json", "run-114531-856442/icons.json")},
        "geometry (read-only dump by TRANSIT-01 r1 dump_k01.py; KestrelExterior.blend hash in the r3 manifest)": {"ART-FUT-TRANSIT-01-concept/work/k01_tris.npz": sha(os.path.join(T1W, "k01_tris.npz")),
                                                                                                                 "ART-FUT-TRANSIT-01-concept/work/k01.json": sha(os.path.join(T1W, "k01.json"))},
        "Automation/Evidence/TransitR3-20261026/reference-membership.json": sha(os.path.join(EV, "TransitR3-20261026", "reference-membership.json")),
        "Automation/Evidence/TransitR4-20261027/review.json (MAIN-187 witness rays)": sha(os.path.join(EV, "TransitR4-20261027", "review.json")),
        "ART-GP-007 r2 data/turret-occlusion-r2.json (pivots)": sha(os.path.join(R2, "data", "turret-occlusion-r2.json")),
        "ART-FUT-TRANSIT-01 r4 data/clearance-r4.json (pod boxes)": sha(os.path.join(TR4, "data", "clearance-r4.json")),
        "ART-GP-007 r3 inputs compared": {"data/sightline-r3.json": sha(os.path.join(R3, "data", "sightline-r3.json")), "data/icon-composite-r3.json": sha(os.path.join(R3, "data", "icon-composite-r3.json")),
                                          "icons/r3-icons.json": sha(os.path.join(R3, "icons", "r3-icons.json"))},
        "r1 icons (zero-inset self-test of gp007_r3_icons.py)": pkg(R1) + "/icons",
        "packages re-verified (not written)": packs}
CMP = json.load(open(os.path.join(R3, "data", "icon-composite-r3.json"), encoding="utf-8"))
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-GP-007-interceptor-concept-r3-tool-fix", "patchOf": "ART-GP-007-interceptor-concept-r3 (frozen, SHA256SUMS sha256 " + packs["ART-GP-007 r3"]["sha256sumsSha256"] + ")",
       "task": "MAIN-189 GP007 r3 check-tool fix: shared-edge ray miss, icon gap false passes", "status": "awaiting Codex review", "conceptOnly": True, "installable": False, "unrealVerified": False,
       "runtimeKeys": None, "runtimeKeysStage6": None, "main183Changed": False, "artChanged": False, "generated": now,
       "rayFix": {"kernel": NEW["rayKernel"], "tolerance": "no barycentric tolerance or epsilon; edges / vertices inclusive; t > 1e-9 and the pod-slab parallel test 1e-15 unchanged; no angle or triangle special case",
                  "cause": "r3 Moller-Trumbore tested u + v <= 1 with no tolerance; the az-180 direction (sin(pi) x ~ 1e-16) lies ~5e-16 inside one Hull_SpineRail triangle of an x = 0 shared edge (exact rational check) and rounding put 1 - u - v below 0, while the neighbour is truly outside - the ray slipped through to Hull_Main ~0.10 m further",
                  "changedSweepRows": chg, "sweepRowsCompared": 486, "classificationChanges": cases["classification (state) changes"]["fixed"],
                  "bandsUnchanged": cases["new-first-blocker bands"]["pass"], "differencesVsCodexIndependentSweep": cases["fixed sweep vs Codex's independent sweep (object, state, |dt| <= 1e-9)"]["fixed"],
                  "witnessRaysUnchanged": cases["Codex's six MAIN-187 witness rays"]["pass"], "scope": "az-180 plane sampled every 0.5 deg - not a firing arc",
                  "boardNotRedrawn": "r3 boards/GP007-r3-sightline.png draws the T1 -29 / -27 / -26 grey rays 0.100 / 0.107 / 0.111 m too long; data/sightline-r3.json here supersedes those 9 rows"},
       "gapFix": {"check": I3J["gapCheck"], "thresholdsUnchanged": {"strokeAlpha": 200, "maxValley": 16, "strict2pxBorder": True, "refuseOver8Guard": "r2 tool, untouched"},
                  "r3FalsePassModes": ["fused stroke (one run)", "empty sample", "stroke still >= 200 at the half-image boundary (never closed, dropped)", "no pair in any row -> 0"],
                  "correction": "r3 README / icon-margin board 'valley <= 4' (48 px propulsion isolated) is wrong: 11 (row 16, left), still <= 16; r3 README and board are frozen, not edited",
                  "realGlyphs": gaps, "diagnostic24px": "propulsion 129 / weapon 27 fail - diagnostic only, not a HUD size"},
       "tests": {"file": "data/test-results.json", **TR["summary"]},
       "iconsNotRepackaged": {"rule": "the fixed tool re-renders the 20 delivered + 15 diagnostic files byte-identical to r3; reference them here", "files": icons_ref,
                              "composite52": {"file": pkg(R3) + "/data/icon-composite-r3.json", "sha256": sha(os.path.join(R3, "data", "icon-composite-r3.json")), "count": len(CMP["files"]), "layers": CMP["layers"]}},
       "localDiff": {"source": srcdiff, "notChanged": ["every icon PNG", "every board", "ship, pods, pivots, mounts, arcs", "the other r3 sources (not copied)"]},
       "decision": "C2 preferred / A2 alternate unchanged; no ship, pod, mount or arc change",
       "dependencies": deps, "files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and "__pycache__" not in f),
       "failures": ["r3 (kept): 9 sweep rows on Hull_Main; valley() passed fused / empty / half-boundary-unclosed samples; 'valley <= 4' claim - all recorded as the r3 column of data/test-results.json",
                    "first test run: 17 of 80 failed on test mistakes - modifierEnd convention (exclusive vs Codex's inclusive), 'refused' contains 'fused', r3 per-triangle verdict read from a one-triangle call (other BLAS path for q @ d) - fixed in the test, tools unchanged",
                    "a field-by-field JSON diff of the sightline output first showed 213 'differences' of ~1e-15 - now object / state / |dt| > 1e-9"],
       "notVerified": ["full firing arcs, other azimuths, stow path, recoil, muzzle devices", "heat / plume (D5), load path and service (D7)", "rays on native meshes; closure skirts / collars (boxes exclude them)",
                       "runtime HUD filtering / TAA / atlas / mip, 24 px legibility", "the watertight kernel only on the 275,300 reference triangles and synthetic fixtures"],
       "suggestions": ["redraw the r3 sightline / icon-margin boards from this data when GP-007 next needs a board (T1 rays ~0.1 m shorter, valley 11)",
                       "keep body and modifier separately renderable in future icon tools - the located gap check needs them",
                       "reuse gp007_ray_kernel.nearest_watertight for any later occlusion work; a full-arc sweep needs Codex's arc definition",
                       "a real 24 px HUD size needs its own modifier placement"],
       "tools": {"python": platform.python_version(), "numpy / PIL": "CPU only, no window, no GPU"}}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_GP007_R3_TOOL_FIX_OK", len(allf))
