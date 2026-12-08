# ART-GP-006 MAIN-173 closeout (Claude): install-set.json (the two packages to install together, their real manifest / SHA256SUMS
# hashes, the evidence, the orientation authority, what is only a visual baseline), FILELIST.json (status per file: new / replaced or
# copied unchanged from which baseline) and SHA256SUMS.txt of the whole staging. Run last.
# Usage: python finalize_closeout.py <closeout root> <gameplay-art dir>
import sys, os, json, glob, hashlib, datetime
R, GA = sys.argv[1:3]; ST = os.path.join(R, "staging")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
A, B = os.path.join(ST, "ART-GP-006A-haven-r4"), os.path.join(ST, "ART-GP-006B-haven-ring-r3")
ma, mb = [json.load(open(os.path.join(p, "manifest.json"), encoding="utf-8")) for p in (A, B)]
CB = json.load(open(os.path.join(ST, "evidence", "combined-006A-r4-006B-r3.json"), encoding="utf-8"))
assert CB["inputs"]["006AManifestSha256"] == sha(os.path.join(A, "manifest.json")) and CB["inputs"]["006BManifestSha256"] == sha(os.path.join(B, "manifest.json")), "evidence is stale"
assert mb["companionSlices"][0]["manifestSha256"] == sha(os.path.join(A, "manifest.json"))
for pkg in (A, B):                                                                       # each package's own SHA256SUMS still matches
    for ln in open(os.path.join(pkg, "SHA256SUMS.txt"), encoding="utf-8"):
        h, f = ln.rstrip("\n").split("  ", 1); assert sha(os.path.join(pkg, f)) == h, (pkg, f)
inst = {"installSet": "ART-GP-006 haven (MAIN-173 closeout)", "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "status": "review-only, NOT installed",
        "members": [{"deliveryId": m["deliveryId"], "path": os.path.basename(p), "manifestSha256": sha(os.path.join(p, "manifest.json")), "sha256sumsSha256": sha(os.path.join(p, "SHA256SUMS.txt")),
                     "supersedes": m["supersedes"]} for m, p in ((ma, A), (mb, B))],
        "dependency": {"from": mb["deliveryId"], "to": ma["deliveryId"], "path": mb["companionSlices"][0]["path"]},
        "visualBaselineReadOnly": [{"deliveryId": c["deliveryId"], "pathFromStaging": "../../ART-GP-006A-haven/staging", "manifestSha256": c["manifestSha256"], "use": "visual comparison only, not installed"}
                                   for c in mb["companionSlices"] if c["role"] == "visualBaselineReadOnly"],
        "evidence": [{"file": os.path.relpath(f, ST).replace("\\", "/"), "sha256": sha(f)} for f in sorted(glob.glob(os.path.join(ST, "evidence", "*")))],
        "combinedPassed": CB["passed"],
        "berth07TextOrientationAuthority": "FBX socket node of SM_AGP006_Haven_Berth07Marker_LOD0.fbx (+X = text facing, +Z = up); manifest facingUe is a derived check value",
        "unchangedGeometry": "no FBX / review OBJ / collision proposal changed: 006A-r4 = r3 bytes, 006B-r3 = r2 bytes (see FILELIST.json)"}
json.dump(inst, open(os.path.join(ST, "install-set.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
base = {}
for root in (os.path.join(GA, "ART-GP-006-main172-fix", "staging"), os.path.join(GA, "ART-GP-006-hullfix-main171", "staging"), os.path.join(GA, "ART-GP-006A-haven", "staging"), os.path.join(GA, "ART-GP-006B-haven-ring", "staging")):
    for f in glob.glob(os.path.join(root, "**", "*"), recursive=True):
        if os.path.isfile(f): base.setdefault(sha(f), os.path.relpath(f, GA).replace("\\", "/"))
rows = []
for f in sorted(glob.glob(os.path.join(ST, "**", "*"), recursive=True)):
    if not os.path.isfile(f) or (os.path.dirname(f) == ST and os.path.basename(f) in ("SHA256SUMS.txt", "FILELIST.json")): continue
    h = sha(f); rows.append({"file": os.path.relpath(f, ST).replace("\\", "/"), "sha256": h, "bytes": os.path.getsize(f), "status": ("copied unchanged from " + base[h]) if h in base else "new or replaced in this closeout"})
json.dump({"repair": "ART-GP-006 MAIN-173 closeout", "generated": inst["generated"], "count": len(rows), "files": rows}, open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and not (os.path.dirname(f) == ST and os.path.basename(f) == "SHA256SUMS.txt"))
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), os.path.relpath(f, ST).replace("\\", "/")) for f in files))
print("FINALIZE_CLOSEOUT_OK", len(files), "new/replaced", [r["file"] for r in rows if r["status"].startswith("new")])
