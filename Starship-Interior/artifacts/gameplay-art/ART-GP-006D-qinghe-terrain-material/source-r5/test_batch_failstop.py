# ART-GP-006D r5 (Claude, MAIN-181): small-size proof that run_textures_sequential.py (r5) stops the WHOLE batch at the first failure.
# Four cases at 128 px, each in a new directory, each driver run as its own process:
#   success      all 8 layers (6 r1 layers + 2 r5 lookup layers)       -> driver 0, every output present, every step capApplied
#   capFail      4 layers, step 1 told to report CAP_NOT_APPLIED       -> driver 3, step 0 done, steps 2-3 never started (no pid, no files)
#   memoryGate   4 layers, step 2 capped at 0.05 GB (below its need)   -> driver non-zero (the step's own code), step 3 never started
#   outNotEmpty  a stale file in the output directory                  -> driver 5, no step started
# Writes <out json> with every driver record and the per-case checks. Usage: python test_batch_failstop.py <work dir> <out json>
import sys, os, json, subprocess, shutil
W, OUTJ = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); DRV = os.path.join(HERE, "run_textures_sequential.py"); S = 128
def expect(layer, n):
    suf = "2k" if n == 2048 else str(n)
    if layer in ("Base", "Rock", "Field", "Wet"): return ["T_QH_%s_%s_%s.png" % (layer, k, suf) for k in ("BC", "R", "H", "N")]
    return {"Macro": ["T_QH_Macro_%s.png" % ("1k" if n == 2048 else str(n // 2))], "Parcel": ["T_QH_FieldParcel_%s.png" % suf],
            "ParcelBands": ["T_QH_ParcelBands_LUT.png"], "ParcelRandom": ["T_QH_ParcelRandom_LUT.png"]}[layer]
def step(layer, cap=2.0, env=None):
    s = {"name": layer, "script": "gen_terrain_textures.py", "args": ["--size", str(S), "--layers", layer], "capGB": cap, "expect": expect(layer, S)}
    if env: s["env"] = env
    return s
CASES = {"success": [step(L) for L in ("Base", "Rock", "Field", "Wet", "Macro", "Parcel", "ParcelBands", "ParcelRandom")],
         "capFail": [step("Base"), step("Rock", env={"QH_SIMULATE_CAP_FAIL": "1"}), step("Field"), step("Wet")],
         "memoryGate": [step("Base"), step("Rock"), step("Field", cap=0.05), step("Wet")],
         "outNotEmpty": [step("Base"), step("Rock")]}
res = {}
for name, steps in CASES.items():
    d = os.path.join(W, name); out = os.path.join(d, "out"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    if name == "outNotEmpty": os.makedirs(out); open(os.path.join(out, "stale.txt"), "w").write("left over from an earlier run")
    plan = os.path.join(d, "plan.json"); json.dump({"steps": steps}, open(plan, "w", encoding="utf-8"), indent=1); rj = os.path.join(d, "record.json")
    r = subprocess.run([sys.executable, "-u", DRV, "--plan", plan, "--out", out, "--record", rj], capture_output=True, text=True)
    rec = json.load(open(rj, encoding="utf-8")); files = sorted(os.listdir(out)) if os.path.isdir(out) else []
    started = [s["name"] for s in rec["steps"] if "pid" in s]; never = [s["name"] for s in rec["steps"] if s.get("state") == "notStarted"]
    laterFiles = [f for f in files if any(f.startswith("stats_%d_" % s["index"]) or any(f == e for e in steps[s["index"]]["expect"]) for s in rec["steps"] if s.get("state") == "notStarted")]
    if name == "success": ok = r.returncode == 0 and rec["status"] == "COMPLETE" and all(s["state"] == "done" and s["capApplied"] for s in rec["steps"]) and all(e in files for st in steps for e in st["expect"])
    elif name == "capFail": ok = r.returncode == 3 and started == ["Base", "Rock"] and never == ["Field", "Wet"] and not laterFiles and "CAP_NOT_APPLIED" in rec["steps"][1]["failure"]
    elif name == "memoryGate": ok = r.returncode != 0 and r.returncode == rec["steps"][2]["exitCode"] and started == ["Base", "Rock", "Field"] and never == ["Wet"] and not laterFiles
    else: ok = r.returncode == 5 and not started and files == ["stale.txt"]
    res[name] = {"driverExitCode": r.returncode, "status": rec["status"], "stepsStarted": started, "stepsNeverStarted": never, "filesInOut": files, "filesOfNeverStartedSteps": laterFiles,
                 "passed": ok, "record": rec}
    print("CASE", name, r.returncode, rec["status"], "started", started, "never", never, "PASS" if ok else "FAIL", flush=True)
json.dump({"test": "r5 driver fail-stop at 128 px (MAIN-181): each case is a separate driver process in a new directory", "cases": res, "passed": all(v["passed"] for v in res.values())},
          open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("FAILSTOP_TEST", "PASS" if all(v["passed"] for v in res.values()) else "FAIL")
