# ART-GP-006D r5-tool-fix (Claude): TEST-ONLY stand-in step for test_batch_failstop.py - writes one small output and a stats json in a
# chosen condition, then exits 0, so the driver's own validation is what must stop the batch. Never used by a real plan.
#   --mode ok          valid stats (capApplied true, processPeak present)
#   --mode garbage     stats file cut off mid-write - not json (the MAIN-184 case)
#   --mode nomemory    valid json without the memory block
#   --mode nopeak      memory.capApplied present, memory.processPeak missing
#   --mode capfalse    valid stats that report capApplied false
#   --mode nostats     no stats file at all
#   --mode sentinel    valid stats AND a marker file at --marker: if the marker exists after a stopped batch, a later step ran
# Usage (the driver appends --out / --stats / --cap-gb): python test_fake_step.py --mode <mode> [--marker <file>] [--note <text>] --out <dir> --stats <json> --cap-gb <GB>
import argparse, json, os
ap = argparse.ArgumentParser(); ap.add_argument("--mode", required=True); ap.add_argument("--marker"); ap.add_argument("--note"); ap.add_argument("--out", required=True); ap.add_argument("--stats", required=True)
ap.add_argument("--cap-gb", type=float); A = ap.parse_args()
os.makedirs(A.out, exist_ok=True); open(os.path.join(A.out, "fake_%s.txt" % A.mode), "w").write("test output\n")
GOOD = {"memory": {"capApplied": True, "processPeak": {"peakCommitMB": 1.0, "peakWorkingSetMB": 1.0}}}
if A.mode == "garbage": open(A.stats, "w", encoding="utf-8").write('{"memory": {"capApplied": tr')                      # cut off mid-write
elif A.mode == "nomemory": json.dump({"layers": {}}, open(A.stats, "w", encoding="utf-8"))
elif A.mode == "nopeak": json.dump({"memory": {"capApplied": True}}, open(A.stats, "w", encoding="utf-8"))
elif A.mode == "capfalse": json.dump({"memory": {"capApplied": False, "processPeak": {"peakCommitMB": 1.0}}}, open(A.stats, "w", encoding="utf-8"))
elif A.mode == "nostats": pass                                                                    # exits 0 without any stats file
else:
    json.dump(GOOD, open(A.stats, "w", encoding="utf-8"))
    if A.mode == "sentinel" and A.marker: open(A.marker, "w").write("a sentinel step ran\n")
print("FAKE_STEP", A.mode)
