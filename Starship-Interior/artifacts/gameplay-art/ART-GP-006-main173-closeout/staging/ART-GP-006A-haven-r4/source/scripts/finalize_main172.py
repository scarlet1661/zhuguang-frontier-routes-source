# ART-GP-006 MAIN-172 fix (Claude): put the rerun check results into the r3 manifest, then SHA256SUMS.txt (package and staging) and the
# complete FILELIST.json (status per file: new / replaced or copied unchanged from which baseline).
# Usage: python finalize_main172.py <main172 root> <gameplay-art dir>
import sys, os, json, glob, hashlib, datetime
M, GA = sys.argv[1:3]; ST = os.path.join(M, "staging"); N = os.path.join(ST, "ART-GP-006A-haven-r3")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
man = json.load(open(os.path.join(N, "manifest.json"), encoding="utf-8"))
FV = json.load(open(os.path.join(N, "data", "fbx-verify.json"), encoding="utf-8")); CK = json.load(open(os.path.join(N, "data", "check-006a.json"), encoding="utf-8"))
SK = json.load(open(os.path.join(N, "data", "socket-check-after.json"), encoding="utf-8")); SB = json.load(open(os.path.join(N, "data", "socket-check-before-r2.json"), encoding="utf-8"))
man["checks"]["fbxReadBack"] = {"passed": FV["passed"], "file": "data/fbx-verify.json"}
man["checks"]["deliveredFiles"] = {"passed": CK["passed"], "file": "data/check-006a.json"}
man["checks"]["sockets"] = {"before": {"file": "data/socket-check-before-r2.json", "passed": SB["passed"]}, "after": {"file": "data/socket-check-after.json", "passed": SK["passed"]},
                            "method": "raw FBX: socket Lcl Rotation -> +X axis vs the exported normal of the board face behind it (same FBX space); UE facing by the 005/006 convention vs manifest facingUe"}
man["sourceFiles"] = [{"file": os.path.relpath(f, N).replace("\\", "/"), "sha256": sha(f)} for f in sorted(glob.glob(os.path.join(N, "source", "**", "*"), recursive=True)) if os.path.isfile(f)]
json.dump(man, open(os.path.join(N, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(N, "**", "*"), recursive=True) if os.path.isfile(f) and not f.endswith("SHA256SUMS.txt"))
open(os.path.join(N, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), os.path.relpath(f, N).replace("\\", "/")) for f in files))
base = {}
for root in (os.path.join(GA, "ART-GP-006-hullfix-main171", "staging"), os.path.join(GA, "ART-GP-006A-haven", "staging")):
    for f in glob.glob(os.path.join(root, "**", "*"), recursive=True):
        if os.path.isfile(f): base.setdefault(sha(f), os.path.relpath(f, GA).replace("\\", "/"))
rows = []
for f in sorted(glob.glob(os.path.join(ST, "**", "*"), recursive=True)):
    if not os.path.isfile(f) or (os.path.dirname(f) == ST and os.path.basename(f) in ("SHA256SUMS.txt", "FILELIST.json")): continue
    h = sha(f); rows.append({"file": os.path.relpath(f, ST).replace("\\", "/"), "sha256": h, "bytes": os.path.getsize(f), "status": ("copied unchanged from " + base[h]) if h in base else "new or replaced in this fix"})
json.dump({"repair": "ART-GP-006 MAIN-172 follow-up", "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "count": len(rows), "files": rows},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and not (os.path.dirname(f) == ST and os.path.basename(f) == "SHA256SUMS.txt"))
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), os.path.relpath(f, ST).replace("\\", "/")) for f in files))
print("FINALIZE_MAIN172_OK", len(files), "new/replaced", sum(1 for r in rows if r["status"].startswith("new")))
