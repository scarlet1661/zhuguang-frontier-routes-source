# ART-GP-006D r6 (Claude, MAIN-184 local fix): small-size proof that run_textures_sequential.py (r6) stops the WHOLE batch at the first
# failure AND always leaves a parseable structured record. Each case is a separate driver process in a NEW directory under
# <work dir>/run-<timestamp>/ (nothing is ever deleted - r5's harness cleared its case folders, which Codex chose not to rely on).
#   success          all 8 layers at 128 px                                     -> 0, every output, every step capApplied
#   capFail          step 1 told to report CAP_NOT_APPLIED                      -> 3, steps 2-3 never started
#   memoryGate       step 2 capped at 0.05 GB                                   -> the step's own non-zero code, step 3 never started
#   outNotEmpty      stale file in the output directory                         -> 5, nothing started
#   corruptStats     step 1 exits 0 with a stats file cut off mid-write (MAIN-184) -> 4, record says 'stats json unreadable', step 2 never started
#   malformedStats   step 1 exits 0 with json lacking memory.capApplied         -> 4, 'stats json malformed', step 2 never started
#   badPlan          plan file is not json                                      -> 7, record written, nothing started
#   driverError      step 1 argument with a NUL byte (Popen raises inside the driver) -> 6, driverError recorded, step 1 failed, step 2 never started
# Usage: python test_batch_failstop.py <work dir> <out json>
import sys, os, json, subprocess, time
W, OUTJ = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); DRV = os.path.join(HERE, "run_textures_sequential.py"); S = 128
RUN = os.path.join(W, "run-" + time.strftime("%Y%m%d-%H%M%S")); os.makedirs(RUN)                # new every time
def expect(layer, n):
    suf = "2k" if n == 2048 else str(n)
    if layer in ("Base", "Rock", "Field", "Wet"): return ["T_QH_%s_%s_%s.png" % (layer, k, suf) for k in ("BC", "R", "H", "N")]
    return {"Macro": ["T_QH_Macro_%s.png" % ("1k" if n == 2048 else str(n // 2))], "Parcel": ["T_QH_FieldParcel_%s.png" % suf],
            "ParcelBands": ["T_QH_ParcelBands_LUT.png"], "ParcelRandom": ["T_QH_ParcelRandom_LUT.png"]}[layer]
def step(layer, cap=2.0, env=None):
    s = {"name": layer, "script": "gen_terrain_textures.py", "args": ["--size", str(S), "--layers", layer], "capGB": cap, "expect": expect(layer, S)}
    if env: s["env"] = env
    return s
def fake(mode, args_extra=()): return {"name": "fake_" + mode, "script": "test_fake_step.py", "args": ["--mode", mode] + list(args_extra), "capGB": 1.0, "expect": ["fake_%s.txt" % mode]}
CASES = {"success": [step(L) for L in ("Base", "Rock", "Field", "Wet", "Macro", "Parcel", "ParcelBands", "ParcelRandom")],
         "capFail": [step("Base"), step("Rock", env={"QH_SIMULATE_CAP_FAIL": "1"}), step("Field"), step("Wet")],
         "memoryGate": [step("Base"), step("Rock"), step("Field", cap=0.05), step("Wet")],
         "outNotEmpty": [step("Base"), step("Rock")],
         "corruptStats": [step("Base"), fake("garbage"), step("Rock")],
         "malformedStats": [step("Base"), fake("nomemory"), step("Rock")],
         "badPlan": None,
         "driverError": [step("Base"), fake("ok", ["--note", "a\u0000b"]), step("Rock")]}
res = {}
for name, steps in CASES.items():
    d = os.path.join(RUN, name); out = os.path.join(d, "out"); os.makedirs(d); plan = os.path.join(d, "plan.json"); rj = os.path.join(d, "record.json")
    if name == "outNotEmpty": os.makedirs(out); open(os.path.join(out, "stale.txt"), "w").write("left over from an earlier run")
    if steps is None: open(plan, "w", encoding="utf-8").write('{"steps": [{"name": "Base", "script": "gen_terrain_textures.py"')    # broken json
    else: json.dump({"steps": steps}, open(plan, "w", encoding="utf-8"), indent=1)
    r = subprocess.run([sys.executable, "-u", DRV, "--plan", plan, "--out", out, "--record", rj], capture_output=True, text=True, errors="replace")
    try: rec = json.load(open(rj, encoding="utf-8")); recordOk = True
    except Exception as e: rec = {"steps": [], "status": "NO RECORD (%s)" % type(e).__name__}; recordOk = False
    files = sorted(os.listdir(out)) if os.path.isdir(out) else []
    started = [s["name"] for s in rec["steps"] if "pid" in s]; never = [s["name"] for s in rec["steps"] if s.get("state") == "notStarted"]
    laterFiles = [f for f in files if steps and any(f.startswith("stats_%d_" % s["index"]) or f in steps[s["index"]]["expect"] for s in rec["steps"] if s.get("state") == "notStarted")]
    failure = next((s.get("failure", "") for s in rec["steps"] if s.get("state") == "failed"), "")
    if name == "success": ok = r.returncode == 0 and rec["status"] == "COMPLETE" and all(s["state"] == "done" and s["capApplied"] for s in rec["steps"]) and all(e in files for st in steps for e in st["expect"])
    elif name == "capFail": ok = r.returncode == 3 and started == ["Base", "Rock"] and never == ["Field", "Wet"] and not laterFiles and "CAP_NOT_APPLIED" in failure
    elif name == "memoryGate": ok = r.returncode != 0 and r.returncode == rec["steps"][2]["exitCode"] and started == ["Base", "Rock", "Field"] and never == ["Wet"] and not laterFiles
    elif name == "outNotEmpty": ok = r.returncode == 5 and not started and files == ["stale.txt"]
    elif name == "corruptStats": ok = r.returncode == 4 and started == ["Base", "fake_garbage"] and never == ["Rock"] and not laterFiles and "unreadable" in failure
    elif name == "malformedStats": ok = r.returncode == 4 and started == ["Base", "fake_nomemory"] and never == ["Rock"] and not laterFiles and "malformed" in failure
    elif name == "badPlan": ok = r.returncode == 7 and rec["status"] == "REFUSED_BAD_PLAN" and not started and "planError" in rec and not os.path.isdir(out)
    else: ok = r.returncode == 6 and "driverError" in rec and started == ["Base"] and never == ["Rock"] and "driver error" in failure and not laterFiles
    ok = ok and recordOk and not os.path.exists(rj + ".tmp")
    res[name] = {"driverExitCode": r.returncode, "status": rec["status"], "recordParsed": recordOk, "stepsStarted": started, "stepsNeverStarted": never, "failure": failure, "filesInOut": files,
                 "filesOfNeverStartedSteps": laterFiles, "passed": ok, "record": rec}
    print("CASE", name, r.returncode, rec["status"], "started", started, "never", never, "PASS" if ok else "FAIL", flush=True)
json.dump({"test": "r6 driver fail-stop and structured record at 128 px (MAIN-184): each case is a separate driver process in a new directory; nothing deleted", "runDir": os.path.basename(RUN),
           "cases": res, "passed": all(v["passed"] for v in res.values())}, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("FAILSTOP_TEST", "PASS" if all(v["passed"] for v in res.values()) else "FAIL")
