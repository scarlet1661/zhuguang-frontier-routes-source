# ART-GP-006D r5-tool-fix-r2 (Claude, MAIN-185): replay Codex's eight extra MAIN-185 cases (its probe.py and plans, read from the evidence
# folder, never written) against the r2 driver. Copies the r2 driver and Codex's probe.py side by side into a NEW folder (the driver resolves
# step scripts next to itself), rebuilds each case exactly as Codex did (out-is-file: an ordinary file at the output path) and runs each case
# as its own windowless driver process. Compares the process exit with the report and with Codex's expectation; Codex's raw-status
# expectation 1 was its example of a stable code - r2 documents 9 for child_nonzero_exit, so that row is reported as a contract difference.
# Usage: python replay_codex_fixture.py <codex evidence dir tool-fix-d5a0817d> <codex tool-fix-review.json> <work dir> <out json>
import sys, os, json, shutil, subprocess, hashlib, time, ctypes
ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002 | 0x8000)
EV, REVIEW, W, OUTJ = sys.argv[1:5]; HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(os.path.abspath(W), "codex-replay-" + time.strftime("%Y%m%d-%H%M%S")); SC = os.path.join(RUN, "scripts"); os.makedirs(SC)
shutil.copy2(os.path.join(HERE, "run_textures_sequential.py"), SC); shutil.copy2(os.path.join(EV, "scripts", "probe.py"), SC)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
SI = subprocess.STARTUPINFO(); SI.dwFlags |= subprocess.STARTF_USESHOWWINDOW; SI.wShowWindow = 0
EXPECT = {c["case"]: c["expected"] for c in json.load(open(REVIEW, encoding="utf-8"))["extraCases"]}
R2 = {"missing": (4, "stats_missing"), "cap-false": (4, "cap_not_applied"), "broken": (4, "stats_unreadable"), "empty-peak": (4, "stats_malformed"), "bad-peak": (4, "stats_malformed"),
      "out-is-file": (5, "out_path_invalid"), "prepare-error": (6, "driver_error"), "raw-status": (9, "child_nonzero_exit")}
res = {}
for case, (want, cat) in R2.items():
    d = os.path.join(RUN, case); os.makedirs(d); plan = os.path.join(d, "plan.json"); shutil.copy2(os.path.join(EV, case, "plan.json"), plan); out = os.path.join(d, "out"); rj = os.path.join(d, "record.json")
    before = None
    if case == "out-is-file": open(out, "w").write("file"); before = sha(out)
    r = subprocess.run([sys.executable, "-u", os.path.join(SC, "run_textures_sequential.py"), "--plan", plan, "--out", out, "--record", rj], shell=False, stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", creationflags=0x08000000, startupinfo=SI, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    rec = json.load(open(rj, encoding="utf-8")) if os.path.isfile(rj) else {}
    steps = [{k: s.get(k) for k in ("index", "name", "state", "pid", "childExitCode", "childExitCodeHex", "failureCategory", "exceptionReason")} for s in rec.get("steps", [])]
    later = [s for s in steps if s["state"] == "notStarted"]
    checks = {"recordWritten": bool(rec), "record.driverExitCode == process exit": rec.get("driverExitCode") == r.returncode, "r2 contract exit": r.returncode == want, "r2 category": rec.get("failureCategory") == cat,
              "later steps notStarted, no pid": all(s["pid"] is None for s in later), "'later' never started": not os.path.exists(os.path.join(out, "later.started")) if os.path.isdir(out) else True}
    if case == "out-is-file": checks["existing file untouched"] = os.path.isfile(out) and sha(out) == before
    if case == "raw-status":
        f = next((s for s in steps if s["state"] == "failed"), {})
        checks.update({"raw status kept": f.get("childExitCode") == 0xC0000005 and f.get("childExitCodeHex") == "0xC0000005", "reason present without a guessed cause": bool(f.get("exceptionReason")) and "memory" not in f.get("exceptionReason", "").lower()})
    res[case] = {"codexExpected": EXPECT.get(case), "r2Expected": want, "processExit": r.returncode, "reportDriverExitCode": rec.get("driverExitCode"), "failureCategory": rec.get("failureCategory"),
                 "exceptionReason": rec.get("exceptionReason"), "steps": steps, "checks": checks, "passed": all(checks.values()),
                 "note": "Codex's example stable code was 1; r2 uses 9 (1 and 2 are left to the Python interpreter)" if case == "raw-status" else None}
    print("REPLAY %-14s exit %-3s report %-4s cat %-20s codexExpected %-4s %s" % (case, r.returncode, rec.get("driverExitCode"), rec.get("failureCategory"), EXPECT.get(case), "PASS" if res[case]["passed"] else "FAIL " + str([k for k, v in checks.items() if not v])), flush=True)
passed = all(v["passed"] for v in res.values())
json.dump({"replay": "Codex MAIN-185 extra cases (tool-fix-d5a0817d) against the r5-tool-fix-r2 driver", "runDir": os.path.basename(RUN), "codexProbeSha256": sha(os.path.join(EV, "scripts", "probe.py")),
           "cases": res, "passed": passed}, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("CODEX_REPLAY", "PASS" if passed else "FAIL"); sys.exit(0 if passed else 1)
