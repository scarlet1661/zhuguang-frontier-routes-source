# Claude ART-FUT batches: copy the batch's source/ scripts into staging/source/, then write staging/FILELIST.json (path, sha256, bytes)
# and staging/SHA256SUMS.txt for every file in staging. Used unchanged by ART-FUT-KIT-01 / NAV-01 / MOD-01 / SHIP-7A.
# Usage: python package_batch.py <batch root> <batch id>
import sys, os, glob, json, hashlib, shutil, datetime
R, BID = sys.argv[1:3]; ST = os.path.join(R, "staging"); os.makedirs(os.path.join(ST, "source"), exist_ok=True)
for f in glob.glob(os.path.join(R, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json"))
rows = [{"file": os.path.relpath(f, ST).replace("\\", "/"), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]
json.dump({"batch": BID, "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "count": len(rows), "files": rows},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), os.path.relpath(f, ST).replace("\\", "/")) for f in allf))
print("PACKAGE_OK", BID, len(allf))
