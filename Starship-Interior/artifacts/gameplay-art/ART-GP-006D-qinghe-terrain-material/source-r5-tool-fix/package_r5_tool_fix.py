# ART-GP-006D r5-tool-fix (Claude, MAIN-184): package ONLY the tool patch - driver, tests, test-only fake step, the unchanged generator
# the tests run, the test evidence (final run + the two earlier runs whose child messages were garbled) and the notes - into staging-r5-
# tool-fix. Carries the full r5 dependency hashes (r5's own SHA256SUMS plus everything r5's manifest pinned). r1-r6 re-verified, never
# written; no texture / LUT / recipe / model / preview is regenerated. Usage: python package_r5_tool_fix.py <006D dir>
import sys, os, json, glob, shutil, hashlib, datetime, platform
D = sys.argv[1]; ST = os.path.join(D, "staging-r5-tool-fix"); SRC = os.path.join(D, "source-r5-tool-fix"); W = os.path.join(D, "work", "r5-tool-fix")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging-r5-tool-fix is sealed - never rewrite a delivery"
packs = []
for name in ("staging", "staging-r2", "staging-r3", "staging-r4", "staging-r5", "staging-r6"):
    d = os.path.join(D, name); rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (name, bad)
    packs.append({"staging": name, "sha256sumsSha256": sha(os.path.join(d, "SHA256SUMS.txt")), "files": len(rows), "reverifiedAllMatch": True})
R5M = json.load(open(os.path.join(D, "staging-r5", "manifest.json"), encoding="utf-8"))
for sub in ("source/scripts", "data/history"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in ("run_textures_sequential.py", "test_batch_failstop.py", "test_fake_step.py", "gen_terrain_textures.py", "package_r5_tool_fix.py"): shutil.copy2(os.path.join(SRC, f), os.path.join(ST, "source", "scripts", f))
shutil.copy2(os.path.join(W, "batch-failstop-test.json"), os.path.join(ST, "data", "batch-failstop-test.json"))
for f in ("batch-failstop-test-first-run.json", "batch-failstop-test-second-run.json"): shutil.copy2(os.path.join(W, f), os.path.join(ST, "data", "history", f))
assert sha(os.path.join(SRC, "gen_terrain_textures.py")) == sha(os.path.join(D, "staging-r5", "source", "scripts", "gen_terrain_textures.py"))
TR = json.load(open(os.path.join(ST, "data", "batch-failstop-test.json"), encoding="utf-8"))
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006D-qinghe-terrain-material-r5-tool-fix", "task": "MAIN-184: complete batch failure report for corrupt / incomplete stats and for a child that cannot be started; windowless launch; memory cap kept",
       "status": "review-only", "scope": "tool patch, tests and notes only - r5 textures, LUTs, recipe, model and previews frozen (B direction accepted in Codex's CPU isolation; GPU look not verified)",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
       "r5Dependencies": {"r5": {"staging": "staging-r5", "sha256sumsSha256": sha(os.path.join(D, "staging-r5", "SHA256SUMS.txt")), "deliveryId": R5M["deliveryId"]},
                          "r5DependsOn (as pinned by r5)": R5M["dependsOn"], "r5ExactDependencies (as pinned by r5)": R5M["exactDependencies"]},
       "packagesReverified": packs,
       "supersedes": {"staging-r5/source/scripts/run_textures_sequential.py": "source/scripts/run_textures_sequential.py", "staging-r5/source/scripts/test_batch_failstop.py": "source/scripts/test_batch_failstop.py",
                      "staging-r6 (driver supplement delivered just before this request)": "this package - r6 kept unchanged; r5-tool-fix adds the child_start_failed category (8), explicit childExitCode / driverExitCode / failureCategory / exceptionReason, windowless launch flags, UTF-8 child pipes, refusal of --allow-uncapped, sentinel tests"},
       "unchanged": {"source/scripts/gen_terrain_textures.py": "byte-identical to staging-r5 (shipped so the tests run here)"},
       "reportFields": {"batch": ["driverExitCode", "status", "failureCategory", "exceptionReason", "failedStepIndex", "launch", "steps", "outputs"], "step": ["pid", "childExitCode", "state", "failureCategory", "exceptionReason", "stderrTail", "peaks", "capApplied"]},
       "exitCodes": {"0": "complete", "child code": "child_nonzero_exit (e.g. 3 CAP_NOT_APPLIED, 1 MemoryError / exception)", "4": "stats_missing / stats_unreadable / stats_malformed / cap_not_applied / outputs_missing",
                     "5": "out_not_empty", "6": "driver_error", "7": "bad_plan (incl. --allow-uncapped)", "8": "child_start_failed"},
       "launch": {"shell": False, "creationflags": "CREATE_NO_WINDOW", "startupinfo": "SW_HIDE", "stdin": "DEVNULL", "childPipes": "UTF-8 (PYTHONIOENCODING=utf-8, decoded as utf-8)"},
       "test": {"record": "data/batch-failstop-test.json", "passed": TR["passed"], "cases": {k: {"driverExitCode": v["got"]["driverExitCode"], "failureCategory": v["got"]["failureCategory"],
                "childExitCode": (v["got"]["failedStep"] or {}).get("childExitCode"), "sentinelMarkerExists": v["got"]["sentinelMarkerExists"], "passed": v["passed"]} for k, v in TR["cases"].items()}},
       "failures": ["first and second runs passed every check but the memoryGate exceptionReason was garbled: the child wrote its Windows message in the console code page and the driver decoded utf-8, then the child wrote utf-8 and the driver decoded the locale code page; fixed by PYTHONIOENCODING=utf-8 for children and encoding='utf-8' on the pipes (both runs kept in data/history)",
                    "stats_missing / cap_not_applied first had no exceptionReason - descriptive reasons added"],
       "notVerified": ["re-run in Codex's fixed entry / fixtures", "driver_error (6) has no natural trigger left after plan validation tightened - covered by review only", "a real out-of-memory at 2K was not re-run (not regenerated by request)"],
       "suggestions": ["Codex can adopt the failureCategory values as the contract for its own checker", "keep plans in version control next to the driver; the plan check refuses --allow-uncapped"],
       "tools": {"python": platform.python_version()}, "acceptanceState": "awaiting Codex"}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_R5_TOOL_FIX_OK", len(allf))
