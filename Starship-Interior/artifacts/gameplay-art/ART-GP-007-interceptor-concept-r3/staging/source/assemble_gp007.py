# ART-GP-007 (Claude): copy the boards, icons and JSON from work/out into a NEW staging folder (refuses an already packaged one -
# delivered packages are never edited); package_batch.py then writes FILELIST.json / SHA256SUMS.txt. Usage: python assemble_gp007.py <batch root>
import sys, os, glob, shutil
R = sys.argv[1]; W = os.path.join(R, "work", "out"); ST = os.path.join(R, "staging")
if os.path.exists(os.path.join(ST, "SHA256SUMS.txt")): sys.exit("staging already packaged - make a new -rN folder instead")
for sub in ("boards", "data", os.path.join("icons", "64"), os.path.join("icons", "48")): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in glob.glob(os.path.join(W, "GP007-*.png")): shutil.copy2(f, os.path.join(ST, "boards"))
for px in ("64", "48"):
    for f in glob.glob(os.path.join(W, "icons", px, "*.png")): shutil.copy2(f, os.path.join(ST, "icons", px))
shutil.copy2(os.path.join(W, "icons", "icons.json"), os.path.join(ST, "icons"))
for f in ("gp007-spec.json", "turret-occlusion.json", "id-ladder.json", "silhouette.json"): shutil.copy2(os.path.join(W, f), os.path.join(ST, "data"))
shutil.copy2(os.path.join(R, "work", "README.md"), ST); shutil.copy2(os.path.join(W, "manifest.json"), ST)
print("ASSEMBLE_OK", len(os.listdir(os.path.join(ST, "boards"))), len(os.listdir(os.path.join(ST, "icons", "64"))))
