# ART-GP-006D r5-tool-fix-r2 (Claude): TEST-ONLY stand-in step for test_batch_failstop.py - writes one small output and a stats json in a
# chosen condition, then exits 0 (or with a chosen raw status), so the driver's own validation is what must stop the batch. Never used by a
# real plan. r2 adds the processPeak modes and the raw-status mode for MAIN-185.
#   --mode ok          valid stats (capApplied true, both required peaks present)
#   --mode garbage     stats file cut off mid-write - not json (the MAIN-184 case)
#   --mode nomemory    valid json without the memory block
#   --mode nopeak      memory.capApplied present, memory.processPeak missing
#   --mode capfalse    valid stats that report capApplied false
#   --mode nostats     no stats file at all
#   --mode emptypeak   processPeak = {}                              (MAIN-185)
#   --mode peakstring  processPeak.peakCommitMB = "unknown"          (MAIN-185)
#   --mode peakbool    processPeak.peakCommitMB = true               (MAIN-185)
#   --mode peaknegative processPeak.peakCommitMB = -1.0
#   --mode peaknan     processPeak.peakCommitMB = NaN
#   --mode peakmissing processPeak without peakCommitMB
#   --mode rawstatus   ends through kernel32.ExitProcess(0xC0000005) - a normal process exit that carries an NTSTATUS-like value, no invalid
#                      memory access, nothing on stderr, no stats (MAIN-185: simulate the native status, do not provoke a real crash)
#   --mode blockrecord valid stats, then creates a DIRECTORY at --marker (the batch's record path), so the driver's final report write fails
#   --mode sentinel    valid stats AND a marker file at --marker: if the marker exists after a stopped batch, a later step ran
# Usage (the driver appends --out / --stats / --cap-gb): python test_fake_step.py --mode <mode> [--marker <file>] [--note <text>] --out <dir> --stats <json> --cap-gb <GB>
import argparse, json, os, sys
ap = argparse.ArgumentParser(); ap.add_argument("--mode", required=True); ap.add_argument("--marker"); ap.add_argument("--note"); ap.add_argument("--out", required=True); ap.add_argument("--stats", required=True)
ap.add_argument("--cap-gb", type=float); A = ap.parse_args()
os.makedirs(A.out, exist_ok=True); open(os.path.join(A.out, "fake_%s.txt" % A.mode), "w").write("test output\n")
if A.mode == "rawstatus":
    import ctypes
    sys.stdout.flush(); K = ctypes.windll.kernel32; K.ExitProcess.argtypes = [ctypes.c_uint]; K.ExitProcess(0xC0000005)
GOOD = {"memory": {"capApplied": True, "processPeak": {"peakCommitMB": 1.0, "peakWorkingSetMB": 1.0}}}
BADPEAK = {"emptypeak": {}, "peakstring": {"peakCommitMB": "unknown", "peakWorkingSetMB": 1.0}, "peakbool": {"peakCommitMB": True, "peakWorkingSetMB": 1.0},
           "peaknegative": {"peakCommitMB": -1.0, "peakWorkingSetMB": 1.0}, "peaknan": {"peakCommitMB": float("nan"), "peakWorkingSetMB": 1.0}, "peakmissing": {"peakWorkingSetMB": 1.0}}
if A.mode == "garbage": open(A.stats, "w", encoding="utf-8").write('{"memory": {"capApplied": tr')                      # cut off mid-write
elif A.mode == "nomemory": json.dump({"layers": {}}, open(A.stats, "w", encoding="utf-8"))
elif A.mode == "nopeak": json.dump({"memory": {"capApplied": True}}, open(A.stats, "w", encoding="utf-8"))
elif A.mode == "capfalse": json.dump({"memory": {"capApplied": False, "processPeak": {"peakCommitMB": 1.0}}}, open(A.stats, "w", encoding="utf-8"))
elif A.mode in BADPEAK: json.dump({"memory": {"capApplied": True, "processPeak": BADPEAK[A.mode]}}, open(A.stats, "w", encoding="utf-8"))   # NaN written as json NaN
elif A.mode == "nostats": pass                                                                    # exits 0 without any stats file
else:
    json.dump(GOOD, open(A.stats, "w", encoding="utf-8"))
    if A.mode == "sentinel" and A.marker: open(A.marker, "w").write("a sentinel step ran\n")
    if A.mode == "blockrecord" and A.marker: os.makedirs(A.marker)
print("FAKE_STEP", A.mode)
