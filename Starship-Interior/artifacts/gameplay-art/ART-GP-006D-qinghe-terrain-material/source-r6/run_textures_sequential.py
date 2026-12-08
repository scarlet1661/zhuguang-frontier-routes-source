# ART-GP-006D r6 (Claude, MAIN-184 local fix): the sequential driver for the CPU generators - one layer per process, strictly one process
# at a time, FAIL-STOP FOR THE WHOLE BATCH (r5), and now a STRUCTURED BATCH RECORD FOR EVERY WAY A BATCH CAN END. (In MAIN-184 Codex fed
# r5 a corrupted stats json: the driver's own json.load raised, the batch stopped with exit 1 and no later step ran - but no record was
# written.) r6 never lets an exception escape before the record is on disk:
#   step fails      - non-zero exit of the step (its own code: 3 = CAP_NOT_APPLIED, 1 = MemoryError / any exception), or exit 0 with a stats
#                     json that is missing, unreadable, malformed (no memory.capApplied / memory.processPeak), reports capApplied false,
#                     or a missing expected output (driver code 4)
#   driver refuses  - output directory not new / empty (5), plan unreadable or invalid (7) - nothing is started
#   driver error    - any unexpected exception inside the driver (6): the step in hand is marked failed with the traceback tail
# In every case later steps are recorded notStarted with no process id, the record is written atomically (tmp file + replace) and the
# driver exits with the code above. --allow-uncapped is never passed. Usage: python run_textures_sequential.py --plan <plan.json> --out <dir> --record <json>
import sys, os, json, subprocess, hashlib, time, argparse, ctypes, traceback
import ctypes.wintypes as wt
ap = argparse.ArgumentParser(); ap.add_argument("--plan", required=True); ap.add_argument("--out", required=True); ap.add_argument("--record", required=True); A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.abspath(A.out)
ENV0 = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")      # BLAS per-thread buffers committed ~885 MB at 512 px
for k in ("QH_SIMULATE_CAP_FAIL",): ENV0.pop(k, None)                                            # test hooks only ever come from a step's own env
LEGEND = {"0": "complete", "1/3/...": "the failing step's own exit code", "4": "step exited 0 but its stats / outputs failed validation", "5": "refused: output directory not new or empty",
          "6": "driver internal error (record written, step in hand failed)", "7": "refused: plan unreadable or invalid"}
class MS(ctypes.Structure): _fields_ = [("dwLength", wt.DWORD), ("dwMemoryLoad", wt.DWORD)] + [(k, ctypes.c_ulonglong) for k in ("TotalPhys", "AvailPhys", "TotalPageFile", "AvailPageFile", "TotalVirtual", "AvailVirtual", "AvailExtendedVirtual")]
def machine():
    m = MS(); m.dwLength = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {"physAvailGB": round(m.AvailPhys / 2 ** 30, 1), "commitAvailGB": round(m.AvailPageFile / 2 ** 30, 1)}
def sha(p):
    try: return hashlib.sha256(open(p, "rb").read()).hexdigest()
    except OSError as e: return "unreadable: %s" % e
def stamp(): return time.strftime("%Y-%m-%dT%H:%M:%S")
REC = {"driver": "run_textures_sequential.py r6 (fail-stop batch, structured record on every ending)", "plan": os.path.basename(A.plan), "out": OUT, "started": stamp(), "machineBefore": machine(),
       "exitCodeLegend": LEGEND, "steps": []}
def finish(code, status):
    REC.update(exitCode=code, status=status, finished=stamp(), machineAfter=machine())
    REC["outputs"] = {f: sha(os.path.join(OUT, f)) for f in sorted(os.listdir(OUT))} if os.path.isdir(OUT) else {}
    os.makedirs(os.path.dirname(os.path.abspath(A.record)), exist_ok=True); tmp = os.path.abspath(A.record) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(REC, f, ensure_ascii=False, indent=1)
    os.replace(tmp, A.record); print("BATCH", status, "exit", code, flush=True); sys.exit(code)
def not_started(steps, after): return [{"index": j, "name": t.get("name", "?") if isinstance(t, dict) else "?", "state": "notStarted"} for j, t in enumerate(steps) if j > after]
# ---------------------------------------------------------------- plan
try:
    PLAN = json.load(open(A.plan, encoding="utf-8-sig"))                                          # (utf-8-sig: plans written by PowerShell 5.1 carry a BOM)
    STEPS = PLAN["steps"]; assert isinstance(STEPS, list) and STEPS, "plan has no steps"
    for i, s in enumerate(STEPS):
        assert isinstance(s, dict) and all(k in s for k in ("name", "script", "args", "capGB", "expect")), "step %d lacks name / script / args / capGB / expect" % i
        assert isinstance(s["args"], list) and isinstance(s["expect"], list) and isinstance(s["capGB"], (int, float)) and s["capGB"] > 0, "step %d has a wrong field type" % i
        assert os.path.isfile(os.path.join(HERE, s["script"])), "step %d script not found: %s" % (i, s["script"])
except Exception as e:
    REC["planError"] = "%s: %s" % (type(e).__name__, e); REC["steps"] = not_started(PLAN.get("steps", []) if isinstance(locals().get("PLAN"), dict) and isinstance(PLAN.get("steps"), list) else [], -1)
    finish(7, "REFUSED_BAD_PLAN")
if os.path.isdir(OUT) and os.listdir(OUT): REC["steps"] = not_started(STEPS, -1); finish(5, "REFUSED_OUT_NOT_EMPTY")
os.makedirs(OUT, exist_ok=True)
def check_stats(path):
    """(peaks, capApplied, error) - never raises"""
    if not os.path.exists(path): return {}, None, "stats json missing"
    try: d = json.load(open(path, encoding="utf-8"))
    except Exception as e: return {}, None, "stats json unreadable (%s: %s)" % (type(e).__name__, str(e)[:120])
    try:
        mem = d["memory"]; cap = mem["capApplied"]; peak = mem["processPeak"]
        assert isinstance(cap, bool) and isinstance(peak, dict), "memory.capApplied must be a bool and memory.processPeak an object"
        return {k: v for k, v in peak.items() if isinstance(v, (int, float))}, cap, None
    except Exception as e: return {}, None, "stats json malformed (%s: %s)" % (type(e).__name__, str(e)[:120])
# ---------------------------------------------------------------- steps
i, rec = -1, None
try:
    for i, s in enumerate(STEPS):
        st = os.path.join(OUT, "stats_%d_%s.json" % (i, s["name"])); env = dict(ENV0, **{str(k): str(v) for k, v in s.get("env", {}).items()})
        cmd = [sys.executable, "-u", os.path.join(HERE, s["script"])] + [str(a) for a in s["args"]] + ["--out", OUT, "--stats", st, "--cap-gb", str(s["capGB"])]
        rec = {"index": i, "name": s["name"], "capGB": s["capGB"], "args": s["args"], "testEnv": s.get("env", {}), "start": stamp(), "machineBefore": machine()}; REC["steps"].append(rec); t0 = time.time()
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace", env=env); rec["pid"] = p.pid; so, se = p.communicate()
        rec.update(exitCode=p.returncode, wallSeconds=round(time.time() - t0, 2), end=stamp(), machineAfter=machine(), stdoutTail=so.strip().splitlines()[-3:], stderrTail=se.strip().splitlines()[-3:])
        why = None
        if p.returncode != 0: why = "exit %d%s" % (p.returncode, " (CAP_NOT_APPLIED)" if "CAP_NOT_APPLIED" in se else " (MemoryError)" if "MemoryError" in se else "")
        else:
            peaks, cap, err = check_stats(st); rec.update(peaks)
            if cap is not None: rec["capApplied"] = cap
            missing = [f for f in s["expect"] if not os.path.exists(os.path.join(OUT, f))]
            why = err or ("capApplied false" if cap is False else None) or (("missing outputs " + ", ".join(missing)) if missing else None)
        print("STEP", i, s["name"], rec["exitCode"], rec.get("peakCommitMB"), why or "ok", flush=True)
        if why:
            rec["state"] = "failed"; rec["failure"] = why; REC["steps"] += not_started(STEPS, i)
            finish(p.returncode if p.returncode != 0 else 4, "STOPPED_AT_STEP_%d" % i)
        rec["state"] = "done"
except SystemExit: raise
except Exception as e:
    REC["driverError"] = {"type": type(e).__name__, "message": str(e)[:300], "tracebackTail": traceback.format_exc().strip().splitlines()[-4:]}
    if not any(r.get("index") == i for r in REC["steps"]):                                         # failed while preparing the step: no record yet
        REC["steps"].append({"index": i, "name": STEPS[i].get("name", "?") if 0 <= i < len(STEPS) else "?", "state": "failed", "failure": "driver error before the step started (%s)" % type(e).__name__})
    elif rec is not None and rec.get("state") is None: rec["state"] = "failed"; rec["failure"] = "driver error (%s)" % type(e).__name__
    REC["steps"] += not_started(STEPS, i); finish(6, "STOPPED_DRIVER_ERROR_AT_STEP_%d" % max(i, 0))
finish(0, "COMPLETE")
