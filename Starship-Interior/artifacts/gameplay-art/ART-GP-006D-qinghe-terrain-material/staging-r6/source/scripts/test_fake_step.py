# ART-GP-006D r6 (Claude): TEST-ONLY stand-in step for test_batch_failstop.py - writes one small output and a stats json in a chosen
# condition, then exits 0, so the driver's own stats validation is what must stop the batch. Never used by a real plan.
#   --mode ok        valid stats (capApplied true)
#   --mode garbage   stats file that is not json (the MAIN-184 case)
#   --mode nomemory  valid json without memory.capApplied / memory.processPeak
# Usage (the driver appends --out / --stats / --cap-gb): python test_fake_step.py --mode <mode> --out <dir> --stats <json> --cap-gb <GB>
import argparse, json, os
ap = argparse.ArgumentParser(); ap.add_argument("--mode", required=True); ap.add_argument("--out", required=True); ap.add_argument("--stats", required=True); ap.add_argument("--cap-gb", type=float); A = ap.parse_args()
os.makedirs(A.out, exist_ok=True); open(os.path.join(A.out, "fake_%s.txt" % A.mode), "w").write("test output\n")
if A.mode == "garbage": open(A.stats, "w", encoding="utf-8").write('{"memory": {"capApplied": tr')                      # cut off mid-write
elif A.mode == "nomemory": json.dump({"layers": {}}, open(A.stats, "w", encoding="utf-8"))
else: json.dump({"memory": {"capApplied": True, "processPeak": {"peakCommitMB": 1.0, "peakWorkingSetMB": 1.0}}}, open(A.stats, "w", encoding="utf-8"))
print("FAKE_STEP", A.mode)
