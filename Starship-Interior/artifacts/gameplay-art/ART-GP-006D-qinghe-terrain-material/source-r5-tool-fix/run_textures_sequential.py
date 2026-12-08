# ART-GP-006D r5-tool-fix (Claude, MAIN-184): the sequential driver for the CPU generators - one layer per process, strictly one process at
# a time, fail-stop for the whole batch (r5), and a COMPLETE BATCH FAILURE REPORT for every way a batch can end. Supersedes the r6
# supplement's driver (r6 kept); adds a separate category for a child that cannot be started, explicit childExitCode / driverExitCode /
# failureCategory / exceptionReason fields, windowless launch flags, and refuses --allow-uncapped in a plan.
# Ending                                                   failureCategory          childExitCode   driverExitCode
#   all steps done                                         -                        0 (each)        0
#   step exits non-zero (3 = CAP_NOT_APPLIED, 1 = MemoryError / exception)   child_nonzero_exit   its code   = its code
#   step exits 0, stats json missing                       stats_missing            0               4
#   step exits 0, stats json not parseable                 stats_unreadable         0               4
#   step exits 0, memory.capApplied / processPeak missing  stats_malformed          0               4
#   step exits 0, stats says capApplied false              cap_not_applied          0               4
#   step exits 0, an expected output is missing            outputs_missing          0               4
#   output directory not new / empty (nothing started)     out_not_empty            -               5
#   unexpected exception inside the driver                 driver_error             null / as run   6
#   plan unreadable / invalid / asks for --allow-uncapped  bad_plan                 -               7
#   the child process cannot be started (Popen raises)     child_start_failed       null            8
# Every report is written atomically (tmp + replace) BEFORE the driver exits; every later step is recorded notStarted with no pid and is
# never run. Children are started with shell=False, CREATE_NO_WINDOW, a hidden STARTUPINFO and stdin = DEVNULL; the memory cap stays
# inside each generator (job object, --cap-gb from the plan) and --allow-uncapped is never passed.
# Usage: python run_textures_sequential.py --plan <plan.json> --out <dir> --record <json>
import sys, os, json, subprocess, hashlib, time, argparse, ctypes, traceback
import ctypes.wintypes as wt
ap = argparse.ArgumentParser(); ap.add_argument("--plan", required=True); ap.add_argument("--out", required=True); ap.add_argument("--record", required=True); A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.abspath(A.out)
ENV0 = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", PYTHONIOENCODING="utf-8")   # BLAS buffers ~885 MB at 512 px; utf-8 so
#                                                                 Windows messages in a child's stderr (e.g. "paging file too small") are not garbled in the report
for k in ("QH_SIMULATE_CAP_FAIL",): ENV0.pop(k, None)                                            # test hooks only ever come from a step's own env
CREATE_NO_WINDOW = 0x08000000; SI = subprocess.STARTUPINFO(); SI.dwFlags |= subprocess.STARTF_USESHOWWINDOW; SI.wShowWindow = 0   # SW_HIDE
LAUNCH = {"shell": False, "creationflags": "CREATE_NO_WINDOW (0x08000000)", "startupinfo": "STARTF_USESHOWWINDOW, SW_HIDE", "stdin": "DEVNULL", "allowUncapped": "never passed; refused in a plan"}
class MS(ctypes.Structure): _fields_ = [("dwLength", wt.DWORD), ("dwMemoryLoad", wt.DWORD)] + [(k, ctypes.c_ulonglong) for k in ("TotalPhys", "AvailPhys", "TotalPageFile", "AvailPageFile", "TotalVirtual", "AvailVirtual", "AvailExtendedVirtual")]
def machine():
    m = MS(); m.dwLength = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {"physAvailGB": round(m.AvailPhys / 2 ** 30, 1), "commitAvailGB": round(m.AvailPageFile / 2 ** 30, 1)}
def sha(p):
    try: return hashlib.sha256(open(p, "rb").read()).hexdigest()
    except OSError as e: return "unreadable: %s" % e
def stamp(): return time.strftime("%Y-%m-%dT%H:%M:%S")
def reason(e): return "%s: %s" % (type(e).__name__, str(e)[:200])
REC = {"driver": "run_textures_sequential.py r5-tool-fix", "plan": os.path.basename(A.plan), "out": OUT, "started": stamp(), "machineBefore": machine(), "launch": LAUNCH, "steps": []}
def finish(code, status, category=None, exc=None, failed=None):
    REC.update(driverExitCode=code, status=status, failureCategory=category, exceptionReason=exc, failedStepIndex=failed, finished=stamp(), machineAfter=machine())
    REC["outputs"] = {f: sha(os.path.join(OUT, f)) for f in sorted(os.listdir(OUT))} if os.path.isdir(OUT) else {}
    os.makedirs(os.path.dirname(os.path.abspath(A.record)), exist_ok=True); tmp = os.path.abspath(A.record) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(REC, f, ensure_ascii=False, indent=1)
    os.replace(tmp, A.record); print("BATCH", status, "driverExitCode", code, flush=True); sys.exit(code)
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
if os.path.isdir(OUT) and os.listdir(OUT): REC["steps"] = not_started(STEPS, -1); finish(5, "REFUSED_OUT_NOT_EMPTY", "out_not_empty")
os.makedirs(OUT, exist_ok=True)
def check_stats(path):
    """(peaks, capApplied, category, reason) - never raises"""
    if not os.path.exists(path): return {}, None, "stats_missing", "no stats file %s after exit 0" % os.path.basename(path)
    try: d = json.load(open(path, encoding="utf-8"))
    except Exception as e: return {}, None, "stats_unreadable", reason(e)
    try:
        mem = d["memory"]; cap = mem["capApplied"]; peak = mem["processPeak"]
        assert isinstance(cap, bool) and isinstance(peak, dict), "memory.capApplied must be a bool and memory.processPeak an object"
        return {k: v for k, v in peak.items() if isinstance(v, (int, float))}, cap, None, None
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
        rec.update(childExitCode=p.returncode, wallSeconds=round(time.time() - t0, 2), end=stamp(), machineAfter=machine(), stdoutTail=so.strip().splitlines()[-3:], stderrTail=se.strip().splitlines()[-3:])
        if p.returncode != 0:
            tag = "CAP_NOT_APPLIED" if "CAP_NOT_APPLIED" in se else "MemoryError" if "MemoryError" in se else None
            print("STEP", i, s["name"], p.returncode, "child_nonzero_exit", flush=True); fail_step(i, rec, "child_nonzero_exit", tag or (rec["stderrTail"][-1] if rec["stderrTail"] else None), p.returncode)
        peaks, cap, cat, exc = check_stats(st); rec.update(peaks)
        if cap is not None: rec["capApplied"] = cap
        missing = [f for f in s["expect"] if not os.path.exists(os.path.join(OUT, f))]
        if cat is None and cap is False: cat, exc = "cap_not_applied", "stats memory.capApplied = false"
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
