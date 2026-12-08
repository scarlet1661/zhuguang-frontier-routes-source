# ART-GP-006D r5-tool-fix-r2 (Claude, MAIN-185): small synthetic proof (64 px real layers + test-only fake steps) that the driver stops the
# WHOLE batch at the first failure, never runs a later step, leaves a complete report whose driverExitCode equals the exit code the caller
# actually received, and keeps the raw child status. Every stopping case ends with a SENTINEL step that would write a marker file - the
# marker must not exist afterwards. Each case is its own windowless driver process in a NEW directory <work dir>/run-<timestamp>/<case>
# (nothing is ever deleted). r2 adds the MAIN-185 cases (bad / empty processPeak, raw native status via ExitProcess, output path that is a
# file, output preflight exception, report path unwritable before the start and at the end) and a meta check that a run with a failing
# case returns non-zero.
# The real low-memory case (memoryGate) accepts ANY non-zero child status - which status a starved child ends with is not fixed.
# Exit code: 0 only if every case (and the meta check) passed, else 1.
# Usage: python test_batch_failstop.py <work dir> <out json> [--only <case> ...] [--force-wrong-expectation] [--no-meta]
import sys, os, json, subprocess, time, hashlib, glob, ctypes, argparse
ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002 | 0x8000)                                  # no fault dialogs; inherited by the driver and its children
ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("outj"); ap.add_argument("--only", action="append"); ap.add_argument("--force-wrong-expectation", action="store_true")
ap.add_argument("--no-meta", action="store_true"); A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); DRV = os.path.join(HERE, "run_textures_sequential.py"); S = 64
RUN = os.path.join(os.path.abspath(A.work), "run-" + time.strftime("%Y%m%d-%H%M%S")); os.makedirs(RUN)
SI = subprocess.STARTUPINFO(); SI.dwFlags |= subprocess.STARTF_USESHOWWINDOW; SI.wShowWindow = 0
LAUNCH = dict(shell=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=0x08000000, startupinfo=SI,
              env=dict(os.environ, PYTHONIOENCODING="utf-8"))
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def hex32(c): return "0x%08X" % (c & 0xFFFFFFFF)
def expect(layer, n):
    suf = "2k" if n == 2048 else str(n)
    if layer in ("Base", "Rock", "Field", "Wet"): return ["T_QH_%s_%s_%s.png" % (layer, k, suf) for k in ("BC", "R", "H", "N")]
    return {"Macro": ["T_QH_Macro_%s.png" % ("1k" if n == 2048 else str(n // 2))], "Parcel": ["T_QH_FieldParcel_%s.png" % suf],
            "ParcelBands": ["T_QH_ParcelBands_LUT.png"], "ParcelRandom": ["T_QH_ParcelRandom_LUT.png"]}[layer]
def gen(layer, cap=2.0, env=None):
    s = {"name": layer, "script": "gen_terrain_textures.py", "args": ["--size", str(S), "--layers", layer], "capGB": cap, "expect": expect(layer, S)}
    if env: s["env"] = env
    return s
def fake(mode, extra=(), expect_=None, **kw): s = {"name": "fake_" + mode, "script": "test_fake_step.py", "args": ["--mode", mode] + list(extra), "capGB": 1.0, "expect": expect_ or ["fake_%s.txt" % mode]}; s.update(kw); return s
def sentinel(marker): return fake("sentinel", ["--marker", marker])
def bad_stats(mode): return (lambda m: [gen("Base"), fake(mode), sentinel(m)], 4, "stats_malformed", 0, ["Base", "fake_" + mode], {})
# case: (steps builder(marker) or None for a broken plan, expected driverExitCode, failureCategory, childExitCode of the failed step
#        ("nonzero" = any non-zero status), names that ran, options)
CASES = {
 "success":               (lambda m: [gen(L) for L in ("Base", "Rock", "Field", "Wet", "Macro", "Parcel", "ParcelBands", "ParcelRandom")] + [sentinel(m)], 0, None, None, None, {}),
 "capNotApplied":         (lambda m: [gen("Base"), gen("Rock", env={"QH_SIMULATE_CAP_FAIL": "1"}), sentinel(m)], 9, "child_nonzero_exit", 3, ["Base", "Rock"], {}),
 "memoryGate":            (lambda m: [gen("Base"), gen("Field", cap=0.05), sentinel(m)], 9, "child_nonzero_exit", "nonzero", ["Base", "Field"], {}),
 "childRawStatus":        (lambda m: [gen("Base"), fake("rawstatus"), sentinel(m)], 9, "child_nonzero_exit", 0xC0000005, ["Base", "fake_rawstatus"], {"rawStatus": True}),
 "outputsMissing":        (lambda m: [gen("Base"), fake("ok", expect_=["never_written.png"]), sentinel(m)], 4, "outputs_missing", 0, ["Base", "fake_ok"], {}),
 "statsMissing":          (lambda m: [gen("Base"), fake("nostats"), sentinel(m)], 4, "stats_missing", 0, ["Base", "fake_nostats"], {}),
 "capAppliedFalse":       (lambda m: [gen("Base"), fake("capfalse"), sentinel(m)], 4, "cap_not_applied", 0, ["Base", "fake_capfalse"], {}),
 "statsCorrupt":          (lambda m: [gen("Base"), fake("garbage"), sentinel(m)], 4, "stats_unreadable", 0, ["Base", "fake_garbage"], {}),
 "statsNoMemory":         bad_stats("nomemory"),
 "statsNoProcessPeak":    bad_stats("nopeak"),
 "statsEmptyPeak":        bad_stats("emptypeak"),
 "statsPeakString":       bad_stats("peakstring"),
 "statsPeakBool":         bad_stats("peakbool"),
 "statsPeakNegative":     bad_stats("peaknegative"),
 "statsPeakNaN":          bad_stats("peaknan"),
 "statsPeakMissingField": bad_stats("peakmissing"),
 "childStartMissingInterpreter": (lambda m: [gen("Base"), fake("ok", interpreter="C:/no-such-dir/python.exe"), sentinel(m)], 8, "child_start_failed", None, ["Base"], {}),
 "childStartBadArgument": (lambda m: [gen("Base"), fake("ok", ["--note", "a\u0000b"]), sentinel(m)], 8, "child_start_failed", None, ["Base"], {}),
 "outNotEmpty":           (lambda m: [gen("Base"), sentinel(m)], 5, "out_not_empty", None, [], {"outNotEmpty": True}),
 "outIsFile":             (lambda m: [gen("Base"), sentinel(m)], 5, "out_path_invalid", None, [], {"outIsFile": True}),
 "outPreflightError":     (lambda m: [gen("Base"), sentinel(m)], 5, "out_preflight_error", None, [], {"outName": "out|bad"}),
 "recordUnwritable":      (lambda m: [gen("Base"), sentinel(m)], 10, None, None, [], {"recordIsDir": True}),
 "recordWriteFailsAtEnd": (lambda m: [fake("blockrecord", ["--marker", os.path.join(os.path.dirname(m), "record.json")]), fake("nostats"), sentinel(m)], 10, None, None, None, {"recordWriteFails": True}),
 "badPlanJson":           (None, 7, "bad_plan", None, [], {}),
 "badPlanAllowUncapped":  (lambda m: [gen("Base"), fake("ok", ["--allow-uncapped"]), sentinel(m)], 7, "bad_plan", None, [], {})}
res = {}
for name, (build, want_code, want_cat, want_child, want_ran, opt) in CASES.items():
    if A.only and name not in A.only: continue
    if A.force_wrong_expectation: want_code += 1                                                 # meta check only: this run must FAIL and return non-zero
    d = os.path.join(RUN, name); os.makedirs(d); out = os.path.join(d, opt.get("outName", "out")); plan = os.path.join(d, "plan.json"); rj = os.path.join(d, "record.json"); marker = os.path.join(d, "SENTINEL_RAN.txt")
    if opt.get("outNotEmpty"): os.makedirs(out); open(os.path.join(out, "stale.txt"), "w").write("left over from an earlier run")
    if opt.get("outIsFile"): open(out, "w").write("an ordinary file where the output directory should go\n")
    if opt.get("recordIsDir"): os.makedirs(rj)
    fileBefore = sha(out) if opt.get("outIsFile") else None
    if build is None: open(plan, "w", encoding="utf-8").write('{"steps": [{"name": "Base", "script": "gen_terrain_textures.py"')    # broken json
    else: json.dump({"steps": build(marker)}, open(plan, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = subprocess.run([sys.executable, "-u", DRV, "--plan", plan, "--out", out, "--record", rj], **LAUNCH)
    rec, recordOk = {"steps": []}, False
    if os.path.isfile(rj):
        try: rec = json.load(open(rj, encoding="utf-8")); recordOk = True
        except Exception: pass
    ran = [s["name"] for s in rec.get("steps", []) if s.get("pid")]; later = [s for s in rec.get("steps", []) if s.get("state") == "notStarted"]
    failed = next((s for s in rec.get("steps", []) if s.get("state") == "failed"), None)
    checks = {"processExit == expected": r.returncode == want_code, "sentinel" + ("Ran" if name == "success" else "NotRun"): os.path.exists(marker) == (name == "success"),
              "noProbeLeft": not glob.glob(rj + ".probe-*")}
    if not opt.get("recordWriteFails"): checks["noTmpLeft"] = not os.path.exists(rj + ".tmp")
    if opt.get("recordWriteFails"):
        try: tmp = json.load(open(rj + ".tmp", encoding="utf-8"))
        except Exception: tmp = {}
        checks.update({"stderr names BATCH_RECORD_WRITE_FAILED with the intended code": "BATCH_RECORD_WRITE_FAILED" in r.stderr and "driverExitCode 4" in r.stderr,
                       "record path is the directory the step made (no record file)": os.path.isdir(rj), "report text left in .tmp says stats_missing / 4": tmp.get("failureCategory") == "stats_missing" and tmp.get("driverExitCode") == 4,
                       "stderr names the .tmp": (rj + ".tmp") in r.stderr})
    elif opt.get("recordIsDir"):
        checks.update({"stderr names BATCH_RECORD_UNWRITABLE": "BATCH_RECORD_UNWRITABLE" in r.stderr, "no record file": not os.path.isfile(rj), "record dir untouched (empty)": os.path.isdir(rj) and not os.listdir(rj),
                       "no step started (out never created)": not os.path.exists(out)})
    else:
        checks.update({"recordParsed": recordOk, "record.driverExitCode == process exit": rec.get("driverExitCode") == r.returncode, "failureCategory": rec.get("failureCategory") == want_cat,
                       "launch shell=False / CREATE_NO_WINDOW / errorMode": rec.get("launch", {}).get("shell") is False and "CREATE_NO_WINDOW" in rec.get("launch", {}).get("creationflags", "") and "NOGPFAULTERRORBOX" in rec.get("launch", {}).get("errorMode", ""),
                       "laterStepsNotStartedNoPid": all(s.get("pid") is None and s.get("childExitCode") is None for s in later)})
        if name == "success": checks["allDone"] = all(s.get("state") == "done" and s.get("capApplied") is True and isinstance(s.get("peakCommitMB"), float) for s in rec["steps"])
        else: checks["stepsThatRan"] = ran == want_ran
        if failed is not None or want_child is not None:
            c = (failed or {}).get("childExitCode")
            checks["failedStep.childExitCode"] = failed is not None and ((isinstance(c, int) and c != 0) if want_child == "nonzero" else c == want_child)
            checks["failedStep.exceptionReason present"] = failed is not None and bool(failed.get("exceptionReason"))
            if isinstance(c, int): checks["failedStep.childExitCodeHex"] = failed.get("childExitCodeHex") == hex32(c)
        if want_cat == "child_start_failed": checks["noPidForUnstartedChild"] = failed is not None and failed.get("pid") is None
        if opt.get("rawStatus"):
            why = (failed or {}).get("exceptionReason") or ""
            checks.update({"raw status kept 0xC0000005": (failed or {}).get("childExitCodeHex") == "0xC0000005", "reason names the raw status": "0xC0000005" in why,
                           "reason infers no memory cause": "memory" not in why.lower(), "child stderr empty": (failed or {}).get("stderrTail") == []})
        if opt.get("outIsFile"):
            checks.update({"existing file untouched": os.path.isfile(out) and sha(out) == fileBefore, "report records the file hash": rec.get("outPathBefore", {}).get("sha256") == fileBefore})
    ok = all(checks.values())
    res[name] = {"expected": {"driverExitCode": want_code, "failureCategory": want_cat, "childExitCode": want_child, "stepsThatRan": want_ran},
                 "got": {"processExit": r.returncode, "driverExitCode": rec.get("driverExitCode"), "status": rec.get("status"), "failureCategory": rec.get("failureCategory"),
                         "exceptionReason": rec.get("exceptionReason"), "failedStep": failed, "stepsThatRan": ran, "notStarted": [s["name"] for s in later], "sentinelMarkerExists": os.path.exists(marker),
                         "driverStdoutTail": r.stdout.strip().splitlines()[-2:], "driverStderrTail": r.stderr.strip().splitlines()[-2:]},
                 "checks": checks, "passed": ok, "record": rec}
    print("CASE %-30s exit %-3s cat %-20s child %-12s ran %s sentinel %s %s" % (name, r.returncode, rec.get("failureCategory"), (failed or {}).get("childExitCodeHex"), ran, os.path.exists(marker),
          "PASS" if ok else "FAIL " + str([k for k, v in checks.items() if not v])), flush=True)
meta = None
if not (A.only or A.no_meta or A.force_wrong_expectation):                                     # a run with a failing case must itself return non-zero
    mw = os.path.join(RUN, "meta"); os.makedirs(mw); mj = os.path.join(mw, "meta-result.json")
    m = subprocess.run([sys.executable, "-u", os.path.abspath(__file__), mw, mj, "--only", "outNotEmpty", "--force-wrong-expectation"], **LAUNCH)
    mres = json.load(open(mj, encoding="utf-8")) if os.path.isfile(mj) else {}
    meta = {"command": "--only outNotEmpty --force-wrong-expectation", "processExit": m.returncode, "reportedPassed": mres.get("passed"), "stdoutTail": m.stdout.strip().splitlines()[-2:],
            "passed": m.returncode != 0 and mres.get("passed") is False}
    print("META failing run returns", m.returncode, "PASS" if meta["passed"] else "FAIL", flush=True)
passed = bool(res) and all(v["passed"] for v in res.values()) and (meta is None or meta["passed"])
json.dump({"test": "r5-tool-fix-r2 driver at 64 px (MAIN-185): every case a separate windowless driver process in a new directory; nothing deleted; sentinel marker checked; process exit compared with the report",
           "runDir": os.path.basename(RUN), "cases": res, "metaFailingRunReturnsNonzero": meta, "passed": passed}, open(A.outj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("FAILSTOP_TEST", "PASS" if passed else "FAIL", flush=True)
sys.exit(0 if passed else 1)
