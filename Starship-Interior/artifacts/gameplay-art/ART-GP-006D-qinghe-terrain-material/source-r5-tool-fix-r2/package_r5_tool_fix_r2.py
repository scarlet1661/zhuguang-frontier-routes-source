# ART-GP-006D r5-tool-fix-r2 (Claude, MAIN-185): package ONLY the r2 tool patch - driver, tests, test-only fake step, the Codex-fixture replay,
# the unchanged generator the tests run, the final test / replay records and their earlier runs, and the notes - into staging-r5-tool-fix-r2.
# Pins the baseline (staging-r5-tool-fix), r5 and everything r5 pinned, and the Codex MAIN-185 evidence it answers. r1-r6 and r5-tool-fix
# are re-verified file by file and never written; no texture / LUT / recipe / model / preview is regenerated.
# Usage: python package_r5_tool_fix_r2.py <006D dir> <Codex evidence dir TransitR3-20261026>
import sys, os, json, glob, shutil, hashlib, datetime, platform
D, EV = sys.argv[1:3]; ST = os.path.join(D, "staging-r5-tool-fix-r2"); SRC = os.path.join(D, "source-r5-tool-fix-r2"); W = os.path.join(D, "work", "r5-tool-fix-r2")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging-r5-tool-fix-r2 is sealed - never rewrite a delivery"
packs = []
for name in ("staging", "staging-r2", "staging-r3", "staging-r4", "staging-r5", "staging-r6", "staging-r5-tool-fix"):
    d = os.path.join(D, name); rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (name, bad)
    packs.append({"staging": name, "sha256sumsSha256": sha(os.path.join(d, "SHA256SUMS.txt")), "files": len(rows), "reverifiedAllMatch": True})
BASE = os.path.join(D, "staging-r5-tool-fix"); assert sha(os.path.join(BASE, "SHA256SUMS.txt")) == "8eceeafda552a3e51857c52c27289e9a502a16fbae1ae0541994868d47609e6e"
R5M = json.load(open(os.path.join(D, "staging-r5", "manifest.json"), encoding="utf-8"))
for sub in ("source/scripts", "data/history"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in ("run_textures_sequential.py", "test_batch_failstop.py", "test_fake_step.py", "replay_codex_fixture.py", "gen_terrain_textures.py", "package_r5_tool_fix_r2.py"):
    shutil.copy2(os.path.join(SRC, f), os.path.join(ST, "source", "scripts", f))
for f in ("batch-failstop-test.json", "codex-fixture-replay.json"): shutil.copy2(os.path.join(W, f), os.path.join(ST, "data", f))
for f in ("batch-failstop-test-run1.json", "codex-fixture-replay-first-run.json"): shutil.copy2(os.path.join(W, f), os.path.join(ST, "data", "history", f))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
assert sha(os.path.join(SRC, "gen_terrain_textures.py")) == sha(os.path.join(D, "staging-r5", "source", "scripts", "gen_terrain_textures.py"))
TR = json.load(open(os.path.join(ST, "data", "batch-failstop-test.json"), encoding="utf-8")); RP = json.load(open(os.path.join(ST, "data", "codex-fixture-replay.json"), encoding="utf-8"))
assert TR["passed"] and RP["passed"]
codex = {p: sha(os.path.join(EV, p)) for p in ("review.json", "tool-fix-review.json", "tool-fix-d5a0817d/scripts/probe.py", "tool-fix-d5a0817d/raw-status/record.json", "tool-fix-d5a0817d/empty-peak/record.json",
                                               "tool-fix-d5a0817d/bad-peak/record.json", "tool-fix-d5a0817d/out-is-file.log")}
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006D-qinghe-terrain-material-r5-tool-fix-r2",
       "task": "MAIN-185: strict processPeak validation; structured refusal of an output path that is a file / preflight exception; raw child status kept apart from a stable driver exit code that equals what the caller receives, reason for an empty stderr; test returns non-zero on failure",
       "status": "review-only", "scope": "tool patch, tests and notes only - r5 textures, LUTs, recipe, model and previews frozen; no 2K regenerated",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
       "baseline": {"staging": "staging-r5-tool-fix", "commit": "38a7fdb", "sha256sumsSha256": sha(os.path.join(BASE, "SHA256SUMS.txt"))},
       "r5Dependencies": {"r5": {"staging": "staging-r5", "sha256sumsSha256": sha(os.path.join(D, "staging-r5", "SHA256SUMS.txt")), "deliveryId": R5M["deliveryId"]},
                          "r5DependsOn (as pinned by r5)": R5M["dependsOn"], "r5ExactDependencies (as pinned by r5)": R5M["exactDependencies"]},
       "codexEvidenceAnswered": {"dir": "Starship-Unreal-Lab/Automation/Evidence/TransitR3-20261026", "sha256": codex},
       "packagesReverified": packs,
       "supersedes": {"staging-r5-tool-fix/source/scripts/run_textures_sequential.py": "source/scripts/run_textures_sequential.py", "staging-r5-tool-fix/source/scripts/test_batch_failstop.py": "source/scripts/test_batch_failstop.py",
                      "staging-r5-tool-fix/source/scripts/test_fake_step.py": "source/scripts/test_fake_step.py", "note": "staging-r5-tool-fix and staging-r6 kept unchanged"},
       "unchanged": {"source/scripts/gen_terrain_textures.py": "byte-identical to staging-r5 and staging-r5-tool-fix (shipped so the tests run here)"},
       "changes": {"processPeak": "required peakWorkingSetMB + peakCommitMB; every value a finite, non-negative number (bool / string / NaN / negative refused) -> stats_malformed (4); capApplied=false is still cap_not_applied",
                   "outputPath": "exists and not a directory -> out_path_invalid (5), file untouched and its sha256 recorded; exception while checking / creating -> out_preflight_error (5); both before any step",
                   "reportPath": "probed before any step (driver's own probe file, removed); unwritable -> stderr BATCH_RECORD_UNWRITABLE, exit 10; a write failing at the end -> stderr BATCH_RECORD_WRITE_FAILED with the intended code and the .tmp path, exit 10; no promise a report reaches a disk that refuses it",
                   "childStatus": "raw 32-bit status in childExitCode + childExitCodeHex; child_nonzero_exit is driver exit 9; report driverExitCode == exit received by the caller; empty stderr -> reason naming the raw status, no inferred cause",
                   "test": "returns 1 when any case fails; meta check runs a deliberately wrong expectation and requires a non-zero exit",
                   "windowless": "kept (shell=False, CREATE_NO_WINDOW, SW_HIDE, stdin DEVNULL) plus SetErrorMode(0x8003) in driver and test, inherited by children - no fault dialog even if a child crashes"},
       "reportFields": {"batch": ["driverExitCode", "status", "failureCategory", "exceptionReason", "failedStepIndex", "launch", "exitCodes", "steps", "outputs", "outPathBefore"],
                        "step": ["pid", "childExitCode", "childExitCodeHex", "state", "failureCategory", "exceptionReason", "stderrTail", "peaks", "capApplied"]},
       "exitCodes": {"0": "complete", "4": "stats_missing / stats_unreadable / stats_malformed / cap_not_applied / outputs_missing", "5": "out_not_empty / out_path_invalid / out_preflight_error",
                     "6": "driver_error", "7": "bad_plan (incl. --allow-uncapped)", "8": "child_start_failed", "9": "child_nonzero_exit (raw child status in the step record)",
                     "10": "report could not be written (stderr only)", "1, 2": "never used by the driver - Python interpreter crash / usage error"},
       "test": {"record": "data/batch-failstop-test.json", "passed": TR["passed"], "meta": TR["metaFailingRunReturnsNonzero"],
                "cases": {k: {"processExit": v["got"]["processExit"], "driverExitCode": v["got"]["driverExitCode"], "failureCategory": v["got"]["failureCategory"],
                              "childExitCodeHex": (v["got"]["failedStep"] or {}).get("childExitCodeHex"), "sentinelMarkerExists": v["got"]["sentinelMarkerExists"], "passed": v["passed"]} for k, v in TR["cases"].items()}},
       "codexFixtureReplay": {"record": "data/codex-fixture-replay.json", "passed": RP["passed"], "cases": {k: {"processExit": v["processExit"], "failureCategory": v["failureCategory"], "codexExpected": v["codexExpected"], "passed": v["passed"]} for k, v in RP["cases"].items()},
                              "difference": "raw-status: Codex's example stable code was 1, r2 uses 9 (1 and 2 left to the Python interpreter)"},
       "failures": ["MAIN-185 (Codex): empty / string processPeak accepted, out-is-file exited 1 without a report, 0xC0000005 passed through sys.exit and the caller received 4294967295 with a null reason, test printed FAIL but returned 0 - fixed here; Codex's own records pinned under codexEvidenceAnswered",
                    "first replay of Codex's fixture failed one row because Claude wrote the wrong expectation for 'missing' (outputs_missing instead of stats_missing - Codex's probe writes no stats in that case); the driver was right; expectation fixed and re-run (data/history/codex-fixture-replay-first-run.json)",
                    "first test run passed 24 cases + meta but did not yet cover a report write failing at the end; recordWriteFailsAtEnd added (data/history/batch-failstop-test-run1.json)"],
       "notVerified": ["re-run in Codex's fixed entry", "a real out-of-memory at 2K (not regenerated by request)", "report write failure only simulated with a directory at the record path, not a full disk"],
       "suggestions": ["Codex's checker takes driverExitCode + failureCategory as the contract and reads the child's raw status from childExitCode / childExitCodeHex", "low-memory cases assert non-zero child + driver 9 + nothing later ran, never one particular child code"],
       "tools": {"python": platform.python_version()}, "acceptanceState": "awaiting Codex"}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_R5_TOOL_FIX_R2_OK", len(allf))
