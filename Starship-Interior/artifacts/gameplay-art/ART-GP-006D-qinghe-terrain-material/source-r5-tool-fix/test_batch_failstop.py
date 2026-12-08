# ART-GP-006D r5-tool-fix (Claude, MAIN-184): small synthetic proof (64 px real layers + test-only fake steps) that the driver stops the
# WHOLE batch at the first failure, never runs a later step, and always leaves a complete, parseable failure report with childExitCode,
# driverExitCode, failureCategory and exceptionReason. Every stopping case ends with a SENTINEL step that would write a marker file - the
# marker must not exist afterwards. Each case is its own driver process in a NEW directory <work dir>/run-<timestamp>/<case> (nothing is
# ever deleted). Usage: python test_batch_failstop.py <work dir> <out json>
import sys, os, json, subprocess, time
W, OUTJ = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); DRV = os.path.join(HERE, "run_textures_sequential.py"); S = 64
RUN = os.path.join(W, "run-" + time.strftime("%Y%m%d-%H%M%S")); os.makedirs(RUN)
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
# case: (steps builder(marker), expected driverExitCode, expected failureCategory, expected childExitCode of the failed step, expected names that ran)
CASES = {
 "success":               (lambda m: [gen(L) for L in ("Base", "Rock", "Field", "Wet", "Macro", "Parcel", "ParcelBands", "ParcelRandom")] + [sentinel(m)], 0, None, None, None),
 "capNotApplied (exit 3)": (lambda m: [gen("Base"), gen("Rock", env={"QH_SIMULATE_CAP_FAIL": "1"}), sentinel(m)], 3, "child_nonzero_exit", 3, ["Base", "Rock"]),
 "memoryGate (exit 1)":   (lambda m: [gen("Base"), gen("Field", cap=0.05), sentinel(m)], 1, "child_nonzero_exit", 1, ["Base", "Field"]),
 "outputsMissing":        (lambda m: [gen("Base"), fake("ok", expect_=["never_written.png"]), sentinel(m)], 4, "outputs_missing", 0, ["Base", "fake_ok"]),
 "statsMissing":          (lambda m: [gen("Base"), fake("nostats"), sentinel(m)], 4, "stats_missing", 0, ["Base", "fake_nostats"]),
 "capAppliedFalse":       (lambda m: [gen("Base"), fake("capfalse"), sentinel(m)], 4, "cap_not_applied", 0, ["Base", "fake_capfalse"]),
 "statsCorrupt (MAIN-184)": (lambda m: [gen("Base"), fake("garbage"), sentinel(m)], 4, "stats_unreadable", 0, ["Base", "fake_garbage"]),
 "statsNoMemory":         (lambda m: [gen("Base"), fake("nomemory"), sentinel(m)], 4, "stats_malformed", 0, ["Base", "fake_nomemory"]),
 "statsNoProcessPeak":    (lambda m: [gen("Base"), fake("nopeak"), sentinel(m)], 4, "stats_malformed", 0, ["Base", "fake_nopeak"]),
 "childStartMissingInterpreter": (lambda m: [gen("Base"), fake("ok", interpreter="C:/no-such-dir/python.exe"), sentinel(m)], 8, "child_start_failed", None, ["Base"]),
 "childStartBadArgument": (lambda m: [gen("Base"), fake("ok", ["--note", "a\u0000b"]), sentinel(m)], 8, "child_start_failed", None, ["Base"]),
 "outNotEmpty":           (lambda m: [gen("Base"), sentinel(m)], 5, "out_not_empty", None, []),
 "badPlanJson":           (None, 7, "bad_plan", None, []),
 "badPlanAllowUncapped":  (lambda m: [gen("Base"), fake("ok", ["--allow-uncapped"]), sentinel(m)], 7, "bad_plan", None, [])}
res = {}
for name, (build, want_code, want_cat, want_child, want_ran) in CASES.items():
    d = os.path.join(RUN, name.split(" ")[0]); out = os.path.join(d, "out"); os.makedirs(d); plan = os.path.join(d, "plan.json"); rj = os.path.join(d, "record.json"); marker = os.path.join(d, "SENTINEL_RAN.txt")
    if name == "outNotEmpty": os.makedirs(out); open(os.path.join(out, "stale.txt"), "w").write("left over from an earlier run")
    if build is None: open(plan, "w", encoding="utf-8").write('{"steps": [{"name": "Base", "script": "gen_terrain_textures.py"')    # broken json
    else: json.dump({"steps": build(marker)}, open(plan, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = subprocess.run([sys.executable, "-u", DRV, "--plan", plan, "--out", out, "--record", rj], capture_output=True, text=True, errors="replace", creationflags=0x08000000)
    try: rec = json.load(open(rj, encoding="utf-8")); recordOk = True
    except Exception as e: rec = {"steps": []}; recordOk = False
    ran = [s["name"] for s in rec.get("steps", []) if s.get("pid")]; later = [s for s in rec.get("steps", []) if s.get("state") == "notStarted"]
    failed = next((s for s in rec.get("steps", []) if s.get("state") == "failed"), None)
    checks = {"recordParsed": recordOk, "processExit == expected": r.returncode == want_code, "record.driverExitCode == process exit": rec.get("driverExitCode") == r.returncode,
              "failureCategory": rec.get("failureCategory") == want_cat, "noTmpLeft": not os.path.exists(rj + ".tmp"), "launch shell=False / CREATE_NO_WINDOW": rec.get("launch", {}).get("shell") is False and "CREATE_NO_WINDOW" in rec.get("launch", {}).get("creationflags", ""),
              "laterStepsNotStartedNoPid": all(s.get("pid") is None and s.get("childExitCode") is None for s in later)}
    if name == "success": checks.update({"allDone": all(s.get("state") == "done" and s.get("capApplied") for s in rec["steps"]), "sentinelRan": os.path.exists(marker)})
    else:
        checks.update({"sentinelNotRun": not os.path.exists(marker), "stepsThatRan": ran == want_ran})
        if failed is not None or want_child is not None or want_cat in ("child_start_failed",):
            checks["failedStep.childExitCode"] = failed is not None and failed.get("childExitCode") == want_child
            checks["failedStep.exceptionReason present"] = failed is not None and (want_cat in ("outputs_missing", "stats_missing", "cap_not_applied") or bool(failed.get("exceptionReason")))
        if want_cat == "child_start_failed": checks["noPidForUnstartedChild"] = failed is not None and failed.get("pid") is None
    ok = all(checks.values())
    res[name] = {"expected": {"driverExitCode": want_code, "failureCategory": want_cat, "childExitCode": want_child, "stepsThatRan": want_ran}, "got": {"processExit": r.returncode, "driverExitCode": rec.get("driverExitCode"),
                 "status": rec.get("status"), "failureCategory": rec.get("failureCategory"), "exceptionReason": rec.get("exceptionReason"), "failedStep": failed, "stepsThatRan": ran,
                 "notStarted": [s["name"] for s in later], "sentinelMarkerExists": os.path.exists(marker)}, "checks": checks, "passed": ok, "record": rec}
    print("CASE %-30s exit %s cat %-20s ran %s sentinel %s %s" % (name, r.returncode, rec.get("failureCategory"), ran, os.path.exists(marker), "PASS" if ok else "FAIL " + str([k for k, v in checks.items() if not v])), flush=True)
json.dump({"test": "r5-tool-fix driver at 64 px (MAIN-184): every case a separate windowless driver process in a new directory; nothing deleted; sentinel marker checked", "runDir": os.path.basename(RUN),
           "cases": res, "passed": all(v["passed"] for v in res.values())}, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("FAILSTOP_TEST", "PASS" if all(v["passed"] for v in res.values()) else "FAIL")
