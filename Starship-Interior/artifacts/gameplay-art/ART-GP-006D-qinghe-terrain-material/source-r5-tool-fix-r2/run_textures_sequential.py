# ART-GP-006D r5-tool-fix-r2 (Claude, MAIN-185): the sequential driver for the CPU generators - one layer per process, strictly one process
# at a time, fail-stop for the whole batch, and a complete batch report for every ending. Baseline = staging-r5-tool-fix (38a7fdb); r2 only
# closes the four gaps Codex found in MAIN-185:
#   1. memory.processPeak must carry the required peaks as finite, non-negative numbers - {} / a string / a bool / NaN / a negative value
#      is stats_malformed and stops the batch (r5-tool-fix filtered the bad values away and passed an empty table)
#   2. an output path that exists but is not a directory, or any exception while checking / creating it, is refused BEFORE any step with
#      a structured report, and the existing file is left untouched; a report path that cannot be written ends with a stderr line and
#      exit 10 - there is no promise that a report reaches a disk that refuses it
#   3. the child's raw 32-bit status is kept (childExitCode + childExitCodeHex); the driver exits with its own small, stable code from the
#      table below, so the report's driverExitCode is exactly what the calling process receives (r5-tool-fix passed 0xC0000005 through
#      sys.exit and the caller got 0xFFFFFFFF); an empty stderr still gets a reason, and no cause is inferred from a status alone
#   4. (tests) test_batch_failstop.py returns non-zero when any case fails
# Kept from r5-tool-fix: windowless launch, child_start_failed, sentinel stop, later steps notStarted with no pid, the memory cap inside
# each generator, --allow-uncapped refused. New hardening for the windowless rule: the driver sets SetErrorMode(FAILCRITICALERRORS |
# NOGPFAULTERRORBOX | NOOPENFILEERRORBOX) before any child starts; children inherit it, so a crashing child cannot raise a fault dialog.
# Ending                                                   failureCategory          driverExitCode
#   all steps done                                         -                        0
#   step exits non-zero (raw status kept, any value)       child_nonzero_exit       9
#   step exits 0, stats json missing                       stats_missing            4
#   step exits 0, stats json not parseable                 stats_unreadable         4
#   step exits 0, capApplied / processPeak missing or bad  stats_malformed          4
#   step exits 0, stats says capApplied false              cap_not_applied          4
#   step exits 0, an expected output is missing            outputs_missing          4
#   output directory exists and is not empty               out_not_empty            5
#   output path exists and is not a directory              out_path_invalid         5
#   checking / creating the output directory raised        out_preflight_error      5
#   unexpected exception inside the driver                 driver_error             6
#   plan unreadable / invalid / asks for --allow-uncapped  bad_plan                 7
#   the child process cannot be started (Popen raises)     child_start_failed       8
#   the report itself cannot be written                    (stderr line only)       10
# 1 and 2 stay with the Python interpreter (uncaught exception / usage error), so a categorised ending never looks like a driver crash.
# Every report is written atomically (tmp + replace) BEFORE the driver exits; every later step is recorded notStarted with no pid and is
# never run. Usage: python run_textures_sequential.py --plan <plan.json> --out <dir> --record <json>
import sys, os, json, math, subprocess, hashlib, time, argparse, ctypes, traceback
import ctypes.wintypes as wt
ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002 | 0x8000)                                  # inherited by every child started below
ap = argparse.ArgumentParser(); ap.add_argument("--plan", required=True); ap.add_argument("--out", required=True); ap.add_argument("--record", required=True); A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.abspath(A.out); RECORD = os.path.abspath(A.record)
ENV0 = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", PYTHONIOENCODING="utf-8")   # BLAS buffers ~885 MB at 512 px; utf-8 so
#                                                                 Windows messages in a child's stderr (e.g. "paging file too small") are not garbled in the report
for k in ("QH_SIMULATE_CAP_FAIL",): ENV0.pop(k, None)                                            # test hooks only ever come from a step's own env
CREATE_NO_WINDOW = 0x08000000; SI = subprocess.STARTUPINFO(); SI.dwFlags |= subprocess.STARTF_USESHOWWINDOW; SI.wShowWindow = 0   # SW_HIDE
LAUNCH = {"shell": False, "creationflags": "CREATE_NO_WINDOW (0x08000000)", "startupinfo": "STARTF_USESHOWWINDOW, SW_HIDE", "stdin": "DEVNULL",
          "errorMode": "SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX | SEM_NOOPENFILEERRORBOX (0x8003), set by the driver, inherited by children",
          "allowUncapped": "never passed; refused in a plan"}
EXIT_CODES = {"0": "complete", "4": "stats_missing / stats_unreadable / stats_malformed / cap_not_applied / outputs_missing", "5": "out_not_empty / out_path_invalid / out_preflight_error",
              "6": "driver_error", "7": "bad_plan", "8": "child_start_failed", "9": "child_nonzero_exit (raw child status in the step's childExitCode / childExitCodeHex)",
              "10": "report could not be written (stderr only)", "1, 2": "never used by the driver - Python interpreter crash / usage error"}
REQUIRED_PEAKS = ("peakWorkingSetMB", "peakCommitMB")                                             # what gen_terrain_textures.mem() writes; any other key must also be numeric
class MS(ctypes.Structure): _fields_ = [("dwLength", wt.DWORD), ("dwMemoryLoad", wt.DWORD)] + [(k, ctypes.c_ulonglong) for k in ("TotalPhys", "AvailPhys", "TotalPageFile", "AvailPageFile", "TotalVirtual", "AvailVirtual", "AvailExtendedVirtual")]
def machine():
    m = MS(); m.dwLength = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {"physAvailGB": round(m.AvailPhys / 2 ** 30, 1), "commitAvailGB": round(m.AvailPageFile / 2 ** 30, 1)}
def sha(p):
    try: return hashlib.sha256(open(p, "rb").read()).hexdigest()
    except OSError as e: return "unreadable: %s" % e
def stamp(): return time.strftime("%Y-%m-%dT%H:%M:%S")
def reason(e): return "%s: %s" % (type(e).__name__, str(e)[:200])
def hex32(code): return "0x%08X" % (code & 0xFFFFFFFF)
# ---------------------------------------------------------------- report path first: if it cannot be written, say so and start nothing
try:
    if os.path.isdir(RECORD): raise IsADirectoryError("record path is a directory: %s" % RECORD)
    os.makedirs(os.path.dirname(RECORD), exist_ok=True); PROBE = RECORD + ".probe-%d" % os.getpid()
    open(PROBE, "w", encoding="utf-8").close(); os.remove(PROBE)                                  # the driver's own probe file, nothing else is removed
except Exception as e:
    sys.stderr.write("BATCH_RECORD_UNWRITABLE %s - no step started, exit 10, no report on disk\n" % reason(e)); sys.stderr.flush(); sys.exit(10)
REC = {"driver": "run_textures_sequential.py r5-tool-fix-r2", "plan": os.path.basename(A.plan), "out": OUT, "started": stamp(), "machineBefore": machine(), "launch": LAUNCH,
       "exitCodes": EXIT_CODES, "steps": []}
def finish(code, status, category=None, exc=None, failed=None):
    REC.update(driverExitCode=code, status=status, failureCategory=category, exceptionReason=exc, failedStepIndex=failed, finished=stamp(), machineAfter=machine())
    try: REC["outputs"] = {f: sha(os.path.join(OUT, f)) for f in sorted(os.listdir(OUT))} if os.path.isdir(OUT) else {}
    except Exception as e: REC["outputs"], REC["outputsError"] = {}, reason(e)
    tmp = RECORD + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f: json.dump(REC, f, ensure_ascii=False, indent=1)
        os.replace(tmp, RECORD)
    except Exception as e:
        left = "; the report text is left at %s" % tmp if os.path.isfile(tmp) else ""
        sys.stderr.write("BATCH_RECORD_WRITE_FAILED %s - intended %s / driverExitCode %d, exit 10, no report at the record path%s\n" % (reason(e), status, code, left)); sys.stderr.flush(); sys.exit(10)
    print("BATCH", status, "driverExitCode", code, flush=True); sys.exit(code)
def not_started(steps, after): return [{"index": j, "name": t.get("name", "?") if isinstance(t, dict) else "?", "state": "notStarted", "pid": None, "childExitCode": None} for j, t in enumerate(steps) if j > after]
# ---------------------------------------------------------------- plan
STEPS = []
try:
    PLAN = json.load(open(A.plan, encoding="utf-8-sig"))                                          # (utf-8-sig: plans written by PowerShell 5.1 carry a BOM)
    STEPS = PLAN["steps"]; assert isinstance(STEPS, list) and STEPS, "plan has no steps"
    for i, s in enumerate(STEPS):
        assert isinstance(s, dict) and all(k in s for k in ("name", "script", "args", "capGB", "expect")), "step %d lacks name / script / args / capGB / expect" % i
        assert isinstance(s["args"], list) and isinstance(s["expect"], list) and all(isinstance(e, str) for e in s["expect"]), "step %d: args / expect must be lists (expect of file names)" % i
        assert isinstance(s["capGB"], (int, float)) and s["capGB"] > 0, "step %d: capGB must be a positive number" % i
        assert "--allow-uncapped" not in [str(a) for a in s["args"]], "step %d asks for --allow-uncapped - never in a driven batch" % i
        assert os.path.isfile(os.path.join(HERE, s["script"])), "step %d script not found: %s" % (i, s["script"])
        assert isinstance(s.get("interpreter", ""), str), "step %d: interpreter must be a path string" % i
except Exception as e:
    REC["steps"] = not_started(STEPS if isinstance(STEPS, list) else [], -1); finish(7, "REFUSED_BAD_PLAN", "bad_plan", reason(e))
# ---------------------------------------------------------------- output path: refuse before any step, never touch what is there
try:
    if os.path.lexists(OUT) and not os.path.isdir(OUT):
        REC["outPathBefore"] = {"kind": "file" if os.path.isfile(OUT) else "other", "sha256": sha(OUT) if os.path.isfile(OUT) else None}
        REC["steps"] = not_started(STEPS, -1); finish(5, "REFUSED_OUT_PATH_INVALID", "out_path_invalid", "output path exists and is not a directory: %s (left untouched)" % OUT)
    if os.path.isdir(OUT) and os.listdir(OUT): REC["steps"] = not_started(STEPS, -1); finish(5, "REFUSED_OUT_NOT_EMPTY", "out_not_empty")
    os.makedirs(OUT, exist_ok=True)
except SystemExit: raise
except Exception as e:
    REC["steps"] = not_started(STEPS, -1); finish(5, "REFUSED_OUT_PREFLIGHT_ERROR", "out_preflight_error", reason(e))
def peak_ok(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0
def check_stats(path):
    """(peaks, capApplied, category, reason) - never raises"""
    if not os.path.exists(path): return {}, None, "stats_missing", "no stats file %s after exit 0" % os.path.basename(path)
    try: d = json.load(open(path, encoding="utf-8"))
    except Exception as e: return {}, None, "stats_unreadable", reason(e)
    try:
        mem = d["memory"]; cap = mem["capApplied"]
        assert isinstance(cap, bool), "memory.capApplied must be a bool, got %r" % (cap,)
        if cap is False: return {}, False, "cap_not_applied", "stats memory.capApplied = false"
        peak = mem["processPeak"]
        assert isinstance(peak, dict), "memory.processPeak must be an object, got %s" % type(peak).__name__
        miss = [k for k in REQUIRED_PEAKS if k not in peak]
        assert not miss, "memory.processPeak lacks required %s" % ", ".join(miss)
        bad = {k: v for k, v in peak.items() if not peak_ok(v)}
        assert not bad, "memory.processPeak values must be finite, non-negative numbers (not bool / string): %s" % json.dumps(bad)[:160]
        return dict(peak), True, None, None
    except Exception as e: return {}, None, "stats_malformed", reason(e)
def fail_step(i, rec, category, exc, driver_code):
    rec.update(state="failed", failureCategory=category, exceptionReason=exc); REC["steps"] += not_started(STEPS, i)
    finish(driver_code, "STOPPED_AT_STEP_%d" % i, category, exc, i)
# ---------------------------------------------------------------- steps
i, rec = -1, None
try:
    for i, s in enumerate(STEPS):
        st = os.path.join(OUT, "stats_%d_%s.json" % (i, s["name"])); env = dict(ENV0, **{str(k): str(v) for k, v in s.get("env", {}).items()})
        cmd = [s.get("interpreter") or sys.executable, "-u", os.path.join(HERE, s["script"])] + [str(a) for a in s["args"]] + ["--out", OUT, "--stats", st, "--cap-gb", str(s["capGB"])]
        rec = {"index": i, "name": s["name"], "capGB": s["capGB"], "args": s["args"], "testEnv": s.get("env", {}), "start": stamp(), "machineBefore": machine(), "pid": None, "childExitCode": None}
        REC["steps"].append(rec); t0 = time.time()
        try: p = subprocess.Popen(cmd, shell=False, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", env=env, creationflags=CREATE_NO_WINDOW, startupinfo=SI)
        except Exception as e: fail_step(i, rec, "child_start_failed", reason(e), 8)
        rec["pid"] = p.pid; so, se = p.communicate()
        rec.update(childExitCode=p.returncode, childExitCodeHex=hex32(p.returncode), wallSeconds=round(time.time() - t0, 2), end=stamp(), machineAfter=machine(),
                   stdoutTail=so.strip().splitlines()[-3:], stderrTail=se.strip().splitlines()[-3:])
        if p.returncode != 0:
            if "CAP_NOT_APPLIED" in se: why = "CAP_NOT_APPLIED"
            elif "MemoryError" in se: why = "MemoryError"
            elif rec["stderrTail"]: why = rec["stderrTail"][-1]
            else: why = "child exited with raw status %s (%d) and wrote nothing to stderr; the driver does not infer a cause from the status" % (hex32(p.returncode), p.returncode)
            print("STEP", i, s["name"], hex32(p.returncode), "child_nonzero_exit", flush=True); fail_step(i, rec, "child_nonzero_exit", why, 9)
        peaks, cap, cat, exc = check_stats(st); rec.update(peaks)
        if cap is not None: rec["capApplied"] = cap
        missing = [f for f in s["expect"] if not os.path.exists(os.path.join(OUT, f))]
        if cat is None and missing: cat, exc = "outputs_missing", ", ".join(missing)
        print("STEP", i, s["name"], p.returncode, rec.get("peakCommitMB"), cat or "ok", flush=True)
        if cat: fail_step(i, rec, cat, exc, 4)
        rec["state"] = "done"
except SystemExit: raise
except Exception as e:
    REC["driverError"] = {"tracebackTail": traceback.format_exc().strip().splitlines()[-4:]}
    if not any(r.get("index") == i for r in REC["steps"]):
        REC["steps"].append({"index": i, "name": STEPS[i].get("name", "?") if 0 <= i < len(STEPS) else "?", "state": "failed", "pid": None, "childExitCode": None, "failureCategory": "driver_error", "exceptionReason": reason(e)})
    elif rec is not None and rec.get("state") is None: rec.update(state="failed", failureCategory="driver_error", exceptionReason=reason(e))
    REC["steps"] += not_started(STEPS, i); finish(6, "STOPPED_DRIVER_ERROR_AT_STEP_%d" % max(i, 0), "driver_error", reason(e), max(i, 0))
finish(0, "COMPLETE")
