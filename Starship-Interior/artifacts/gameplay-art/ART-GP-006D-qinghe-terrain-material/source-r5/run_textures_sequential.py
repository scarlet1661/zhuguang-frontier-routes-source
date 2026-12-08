# ART-GP-006D r5 (Claude, MAIN-181 tool fix): the sequential driver for the CPU generators - one layer per process, strictly one process
# at a time, and now FAIL-STOP FOR THE WHOLE BATCH. (r2 of this driver recorded a non-zero exit and went on to the next layer.)
# A step fails when its process exits non-zero (the generators' codes: 3 = CAP_NOT_APPLIED, 1 = MemoryError or any exception), or exits 0
# but its stats json is missing, reports capApplied false, or an expected output file is missing (driver code 4). At the first failing
# step the driver starts nothing more: it writes the batch record (steps done, the failing step with its exit code and stderr tail, every
# later step marked notStarted with no process id) and exits with the failing step's code. --allow-uncapped is never passed by the driver.
# The output directory must be new or empty (driver code 5, nothing started), so no stale file can satisfy a check.
# Each step is a plan entry {name, script, args, capGB, expect, [env]}; the driver adds --out <out> --stats <out>/stats_<i>_<name>.json
# --cap-gb <capGB>. Peaks come from the step's own stats (measured inside its capped process); free machine memory is logged before and
# after every step; the record lists every output with its SHA-256.
# Usage: python run_textures_sequential.py --plan <plan.json> --out <dir> --record <json>
import sys, os, json, subprocess, hashlib, time, argparse, ctypes
import ctypes.wintypes as wt
ap = argparse.ArgumentParser(); ap.add_argument("--plan", required=True); ap.add_argument("--out", required=True); ap.add_argument("--record", required=True); A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); PLAN = json.load(open(A.plan, encoding="utf-8-sig")); OUT = os.path.abspath(A.out)   # (utf-8-sig: plans written by PowerShell 5.1 carry a BOM)
ENV0 = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")      # BLAS per-thread buffers committed ~885 MB at 512 px
for k in ("QH_SIMULATE_CAP_FAIL",): ENV0.pop(k, None)                                            # test hooks only ever come from a step's own env
class MS(ctypes.Structure): _fields_ = [("dwLength", wt.DWORD), ("dwMemoryLoad", wt.DWORD)] + [(k, ctypes.c_ulonglong) for k in ("TotalPhys", "AvailPhys", "TotalPageFile", "AvailPageFile", "TotalVirtual", "AvailVirtual", "AvailExtendedVirtual")]
def machine():
    m = MS(); m.dwLength = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {"physAvailGB": round(m.AvailPhys / 2 ** 30, 1), "commitAvailGB": round(m.AvailPageFile / 2 ** 30, 1)}
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def stamp(): return time.strftime("%Y-%m-%dT%H:%M:%S")
REC = {"driver": "run_textures_sequential.py r5 (fail-stop batch)", "plan": os.path.basename(A.plan), "out": OUT, "started": stamp(), "machineBefore": machine(), "steps": []}
def finish(code, status):
    REC.update(exitCode=code, status=status, finished=stamp(), machineAfter=machine())
    REC["outputs"] = {f: sha(os.path.join(OUT, f)) for f in sorted(os.listdir(OUT))} if os.path.isdir(OUT) else {}
    json.dump(REC, open(A.record, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("BATCH", status, "exit", code, flush=True); sys.exit(code)
if os.path.isdir(OUT) and os.listdir(OUT):
    REC["steps"] = [{"index": i, "name": s["name"], "state": "notStarted"} for i, s in enumerate(PLAN["steps"])]; finish(5, "REFUSED_OUT_NOT_EMPTY")
os.makedirs(OUT, exist_ok=True)
for i, s in enumerate(PLAN["steps"]):
    st = os.path.join(OUT, "stats_%d_%s.json" % (i, s["name"])); env = dict(ENV0, **s.get("env", {}))
    cmd = [sys.executable, "-u", os.path.join(HERE, s["script"])] + list(s["args"]) + ["--out", OUT, "--stats", st, "--cap-gb", str(s["capGB"])]
    rec = {"index": i, "name": s["name"], "capGB": s["capGB"], "args": s["args"], "testEnv": s.get("env", {}), "start": stamp(), "machineBefore": machine()}; t0 = time.time()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env); rec["pid"] = p.pid; so, se = p.communicate()
    rec.update(exitCode=p.returncode, wallSeconds=round(time.time() - t0, 2), end=stamp(), machineAfter=machine(), stdoutTail=so.strip().splitlines()[-3:], stderrTail=se.strip().splitlines()[-3:])
    why = None
    if p.returncode != 0: why = "exit %d%s" % (p.returncode, " (CAP_NOT_APPLIED)" if "CAP_NOT_APPLIED" in se else " (MemoryError)" if "MemoryError" in se else "")
    elif not os.path.exists(st): why = "stats json missing"
    else:
        d = json.load(open(st, encoding="utf-8")); rec.update(d["memory"]["processPeak"], capApplied=d["memory"]["capApplied"])
        missing = [f for f in s["expect"] if not os.path.exists(os.path.join(OUT, f))]
        if not d["memory"]["capApplied"]: why = "capApplied false"
        elif missing: why = "missing outputs " + ", ".join(missing)
    REC["steps"].append(rec); print("STEP", i, s["name"], rec["exitCode"], rec.get("peakCommitMB"), why or "ok", flush=True)
    if why:
        rec["state"] = "failed"; rec["failure"] = why
        REC["steps"] += [{"index": j, "name": t["name"], "state": "notStarted"} for j, t in enumerate(PLAN["steps"]) if j > i]
        finish(p.returncode if p.returncode != 0 else 4, "STOPPED_AT_STEP_%d" % i)
    rec["state"] = "done"
finish(0, "COMPLETE")
