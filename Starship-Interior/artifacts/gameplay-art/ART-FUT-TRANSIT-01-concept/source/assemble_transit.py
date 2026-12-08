# ART-FUT-TRANSIT-01 (Claude): copy the rendered boards, frames and JSON from work/out into a NEW staging folder (refuses to touch an
# existing one - delivered packages are never edited), then package_batch.py writes FILELIST.json / SHA256SUMS.txt.
# Usage: python assemble_transit.py <batch root>
import sys, os, glob, shutil
R = sys.argv[1]; W = os.path.join(R, "work", "out"); ST = os.path.join(R, "staging")
if os.path.exists(os.path.join(ST, "SHA256SUMS.txt")): sys.exit("staging already packaged - make a new -rN folder instead")
for sub in ("boards", "frames"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in glob.glob(os.path.join(W, "TRANSIT-01-*.png")): shutil.copy2(f, os.path.join(ST, "boards"))
for f in glob.glob(os.path.join(W, "frames", "*.png")): shutil.copy2(f, os.path.join(ST, "frames"))
for f in ("effect-spec.json", "frames.json", "hardware.json"): shutil.copy2(os.path.join(W, f), ST)
print("ASSEMBLE_OK", len(os.listdir(os.path.join(ST, "boards"))), len(os.listdir(os.path.join(ST, "frames"))))
