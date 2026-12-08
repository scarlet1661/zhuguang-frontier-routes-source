# ART-GP-007 r3-tool-fix-r2 (Claude, Codex MAIN-189 tool-fix review 12:26): package the composite-presence fix of gp007_icon_gap - the two
# changed sources, the new test and this script, the diff against the tool-fix sources, the regenerated icon-check data, the r2 test results and
# README - into ART-GP-007-interceptor-concept-r3-tool-fix-r2/staging. No ray or icon asset is copied: the r2 tool's re-render must be
# byte-identical to r3 (asserted) and is referenced by path + SHA-256. tool-fix, GP-007 r1 / r2 / r3, TRANSIT r4 and WORLD-01 r2 are re-verified
# file by file and never written. Refuses a sealed staging or a failing test run.
# Usage: python package_tool_fix_r2.py <gameplay-art dir> <Evidence dir> <ArtRequests.md> <并行开发.md>
import sys, os, json, glob, shutil, hashlib, datetime, platform, difflib
GA, EV, AR, LOG = sys.argv[1:5]; B = os.path.join(GA, "ART-GP-007-interceptor-concept-r3-tool-fix-r2"); ST = os.path.join(B, "staging"); W = os.path.join(B, "work"); O = os.path.join(W, "out")
TF1 = os.path.join(GA, "ART-GP-007-interceptor-concept-r3-tool-fix", "staging"); R3 = os.path.join(GA, "ART-GP-007-interceptor-concept-r3", "staging"); E9 = os.path.join(EV, "GP007R3-20261027")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
def pkg(p): return p.split("artifacts")[-1].replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "tool-fix-r2 staging is sealed - make a new folder instead"
packs = {}
for k, d, want in (("ART-GP-007 r3-tool-fix", TF1, "9b91a8389e7161a21017755610168eb6e222d77c0db20e5bd7fcaad1024ccf0c"),
                   ("ART-GP-007 r1", os.path.join(GA, "ART-GP-007-interceptor-concept", "staging"), "1758b58224f1bc386185ec3a8a7cc69a5b1d0e55b30c20ab9ec9ddae0e282f14"),
                   ("ART-GP-007 r2", os.path.join(GA, "ART-GP-007-interceptor-concept-r2", "staging"), "d36b214d0a778c668c13eabfe4dda477002f2e9ecd4261f2264f120aa4deb6dc"),
                   ("ART-GP-007 r3", R3, "4208fb5109a7a834ba232e2b7d0d23fc67c76e25f8b778c24ba23943fdfee84d"),
                   ("ART-FUT-TRANSIT-01 r4", os.path.join(GA, "ART-FUT-TRANSIT-01-concept-r4", "staging"), "4b6480ff2d7d94e8d355d3113887f8a779b27f1b29cc19eaf059aa49ae431133"),
                   ("ART-FUT-WORLD-01 r2", os.path.join(GA, "ART-FUT-WORLD-01-proposal-r2", "staging"), "018653104e8bbd93a97c6e60ac49932680bb071a7437e18293c5c645178d979e")):
    rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (k, bad)
    s = sha(os.path.join(d, "SHA256SUMS.txt")); assert s == want, (k, s)
    n = sum(len(fs) for _, _, fs in os.walk(d)); assert n == len(rows) + 1, (k, "stray files", n)
    packs[k] = {"path": pkg(d), "sha256sumsSha256": s, "files": len(rows), "reverifiedAllMatch": True, "noStrayFiles": True}
TR = json.load(open(os.path.join(O, "test-results-r2.json"), encoding="utf-8")); assert TR["summary"]["failed"] == 0 and TR["summary"]["cases"] == 61, TR["summary"]
I2 = os.path.join(O, "icons"); pngs = sorted(glob.glob(os.path.join(I2, "*", "*.png"))); assert len(pngs) == 35; icons_ref = {}
for f in pngs:
    p = "icons/" + os.path.relpath(f, I2).replace("\\", "/"); r3f = os.path.join(R3, *p.split("/")); assert sha(f) == sha(r3f), p
    icons_ref[p] = {"package": pkg(R3), "sha256": sha(r3f), "reRenderedByR2ToolIdentical": True}
for sub in ("source", "data", "diff"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
shutil.copy2(os.path.join(I2, "r3-icons.json"), os.path.join(ST, "data", "r3-icons.json")); shutil.copy2(os.path.join(O, "test-results-r2.json"), os.path.join(ST, "data", "test-results-r2.json"))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
srcdiff = {}
for f in sorted(glob.glob(os.path.join(ST, "source", "*.py"))):
    n = os.path.basename(f); old = os.path.join(TF1, "source", n)
    if not os.path.exists(old): srcdiff["source/" + n] = {"toolFix": None, "r2": sha(f), "status": "added"}; continue
    a = open(old, encoding="utf-8").read().splitlines(keepends=True); b = open(f, encoding="utf-8").read().splitlines(keepends=True)
    dt = "".join(difflib.unified_diff(a, b, "ART-GP-007-interceptor-concept-r3-tool-fix/staging/source/" + n, "ART-GP-007-interceptor-concept-r3-tool-fix-r2/staging/source/" + n))
    open(os.path.join(ST, "diff", n + ".diff"), "w", encoding="utf-8", newline="\n").write(dt)
    srcdiff["source/" + n] = {"toolFix": sha(old), "r2": sha(f), "status": "changed", "diff": "diff/" + n + ".diff",
                              "linesRemoved": sum(1 for x in dt.splitlines() if x.startswith("-") and not x.startswith("---")), "linesAdded": sum(1 for x in dt.splitlines() if x.startswith("+") and not x.startswith("+++"))}
assert sorted(k for k, v in srcdiff.items() if v["status"] == "changed") == ["source/gp007_icon_gap.py", "source/gp007_r3_icons.py"], srcdiff
J = json.load(open(os.path.join(ST, "data", "r3-icons.json"), encoding="utf-8"))
gaps = {"icons/%d/%s.png" % (r["size"], r["key"]): {"delivered": r["delivered"], **{x: r["bracketBodyGap"]["after"][x] for x in ("status", "pairs", "worst", "inconsistentPairs", "pass")}} for r in J["rows"] if "bracketBodyGap" in r}
assert all(v["status"] == "measured" and v["inconsistentPairs"] == 0 for v in gaps.values()) and all(v["pass"] for v in gaps.values() if v["delivered"])
neg = {c["case"]: {"toolFixR1": c["toolFixR1"], "r2": c["r2"], "reason": c.get("reason")} for c in TR["cases"] if c["group"] in ("composite-presence", "real-geometry")}
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-GP-007-interceptor-concept-r3-tool-fix-r2", "patchOf": "ART-GP-007-interceptor-concept-r3-tool-fix (frozen, SHA256SUMS sha256 " + packs["ART-GP-007 r3-tool-fix"]["sha256sumsSha256"] + ")",
       "task": "Codex MAIN-189 tool-fix review (2026-10-27 12:26): gap_located must reject a composite that is blank or misses the located body / bracket", "status": "awaiting Codex review",
       "conceptOnly": True, "installable": False, "unrealVerified": False, "runtimeKeys": None, "runtimeKeysStage6": None, "main183Changed": False, "artChanged": False, "generated": now,
       "fix": {"consistencyRule": TR["consistencyRule"], "statusOrder": "inconsistent -> unknown (< 2 pairs) -> measured; pass only if measured and worst <= 16",
               "thresholdsUnchanged": {"strokeAlpha": 200, "maxValley": 16, "strict2pxBorder": True, "refuseOver8Guard": "r2 tool, untouched", "diagnostic24px": True},
               "scope": "measured rows int(0.3 px)..int(0.62 px), located strokes only - not a whole-image comparison (the delivered PNGs are covered by the byte-identical re-render)",
               "cli": "python source/gp007_icon_gap.py <comp.png> <body.png> <mod.png> <row0:row1> -> exit 0 pass / 1 fail, unknown or inconsistent",
               "negatives": neg, "cliExitCodes": {c["case"]: c["exit"] for c in TR["cli"]}, "toolRefusals": TR["toolRefusals"],
               "demoFailExit": next(c["r2"]["exit"] for c in TR["cases"] if c["group"] == "exit-code")},
       "realGlyphs": gaps, "tests": {"file": "data/test-results-r2.json", **TR["summary"]},
       "notRepackaged": {"rule": "rays, ray evidence and every icon stay in their frozen packages; the r2 tool re-renders the 35 r3 files byte-identical", "icons": icons_ref,
                         "rayTools": {"package": packs["ART-GP-007 r3-tool-fix"]["path"], "files": {p: sha(os.path.join(TF1, *p.split("/"))) for p in ("source/gp007_ray_kernel.py", "source/gp007_r3_rays.py", "data/sightline-r3.json")}},
                         "composite52": {"file": pkg(R3) + "/data/icon-composite-r3.json", "sha256": sha(os.path.join(R3, "data", "icon-composite-r3.json"))}},
       "localDiff": {"source": srcdiff, "notChanged": ["ray kernel / ray tool / ray evidence", "every icon PNG and board", "thresholds", "ship, pods, mounts, arcs"]},
       "decision": "C2 preferred / A2 alternate unchanged",
       "dependencies": {"task": {"ArtRequests.md section": "MAIN-189 tool-fix review 12:26 (rolling document - hash at read time)", "Starship-Unreal-Lab/Docs/ArtRequests.md": sha(AR),
                                 "Starship-Interior/docs/并行开发.md (rolling shared log - hash at read time)": sha(LOG)},
                        "Codex evidence (read only)": {"Automation/Evidence/GP007R3-20261027/" + p: sha(os.path.join(E9, *p.split("/"))) for p in ("tool-fix-review.json", "tool-fix-122548-764289/review.json", "run-114531-856442/review.json")},
                        "r1 icons (zero-inset self-test)": packs["ART-GP-007 r1"]["path"] + "/icons", "packages re-verified (not written)": packs},
       "files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and "__pycache__" not in f),
       "failures": ["tool-fix (kept): gap_located trusted the locators without checking the composite - 13 false passes reproduced in the toolFixR1 column",
                    "first r2 test run 58 / 59: my expectation for 'bracket 2 columns inward' was wrong (6 clear columns remain, valley 0 is real) - split into still-clear / touching / moved-out cases; checker unchanged",
                    "the size-mismatch case was first not flagged as a tool-fix false pass (summary 12 instead of 13) - flag added"],
       "notVerified": ["consistency outside the measured rows (covered for delivered files by the byte-identical re-render only)", "runtime HUD filtering / TAA / atlas / mip, 24 px legibility",
                       "everything left open by tool-fix: full arcs, stow, D5 heat, D7 load / service, native-mesh rays"],
       "suggestions": ["any checker that measures one image with helper masks must first prove the masks describe that image (size + presence) - 'not found' is never 'fine'",
                       "redraw the r3 sightline / icon-margin boards from the tool-fix data when GP-007 next needs a board"],
       "tools": {"python": platform.python_version(), "numpy / PIL": "CPU only, no window, no GPU"}}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_GP007_R3_TOOL_FIX_R2_OK", len(allf))
