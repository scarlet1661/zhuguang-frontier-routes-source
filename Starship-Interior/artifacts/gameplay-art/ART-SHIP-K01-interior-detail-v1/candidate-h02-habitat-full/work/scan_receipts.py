"""Read-only census: every geometry.json receipt and every batch_*_part_*.fbx under Automation/Evidence,
matched by sha256 / triangle count, for parts of the habitat. Writes work/receipts.json."""
import hashlib
import json
import re
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
LAB = HERE.parents[5] / "Starship-Unreal-Lab"
EVID = LAB / "Automation/Evidence"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


manifest = json.loads((LAB / "SourceData/import-manifest.json").read_text(encoding="utf8"))
rows = {r["id"]: r for r in manifest["parts"]}
receipts = {}
for path in EVID.rglob("geometry.json"):
    try:
        doc = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as error:
        print("unreadable", path, error)
        continue
    assets = doc.get("assets")
    if not isinstance(assets, dict):
        continue
    for pid, a in assets.items():
        if pid not in rows or not isinstance(a, dict) or "bounds" not in a or "pivot" not in a:
            continue
        lo = [a["pivot"][i] + a["bounds"][0][i] for i in range(3)]
        hi = [a["pivot"][i] + a["bounds"][1][i] for i in range(3)]
        receipts.setdefault(pid, []).append(dict(
            file=path.relative_to(LAB).as_posix(), mtime=path.stat().st_mtime, pivot=a["pivot"], lo=lo, hi=hi,
            triangles=a.get("triangles"), sha256=a.get("sha256"), slots=a.get("slots")))
fbx = {}
for path in EVID.rglob("batch_*_part_*.fbx"):
    pid = re.search(r"(part_\d+)", path.name).group(1)
    fbx.setdefault(pid, []).append(dict(file=path.relative_to(LAB).as_posix(), mtime=path.stat().st_mtime,
                                        size=path.stat().st_size, sha256=digest(path)))
out = {}
for pid, items in receipts.items():
    row = rows[pid]
    items.sort(key=lambda r: r["mtime"])
    lo = [min([r["lo"][i] for r in items] + [row["boundsMin"][i]]) for i in range(3)]
    hi = [max([r["hi"][i] for r in items] + [row["boundsMax"][i]]) for i in range(3)]
    if hi[0] < -300 or lo[0] > 600:
        continue
    latest = items[-1]
    hashes = {f["sha256"]: f for f in fbx.get(pid, [])}
    match = hashes.get(latest["sha256"])
    out[pid] = dict(name=row["name"], manifestMin=row["boundsMin"], manifestMax=row["boundsMax"], manifestTriangles=row.get("triangles"),
                    receipts=items, latest=latest, unionMin=lo, unionMax=hi, fbx=fbx.get(pid, []),
                    latestFbx=match["file"] if match else None,
                    anyReceiptMatchesFbx=[(r["file"], hashes[r["sha256"]]["file"]) for r in items if r["sha256"] in hashes])
(HERE / "receipts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
print("habitat parts with receipts", len(out), "with fbx of the latest receipt", sum(1 for v in out.values() if v["latestFbx"]),
      "with any fbx", sum(1 for v in out.values() if v["fbx"]))
for pid in sorted(out):
    v = out[pid]
    l = v["latest"]
    print(pid, v["name"][:22].ljust(22), "n", len(v["receipts"]), time.strftime("%m-%d %H:%M", time.localtime(l["mtime"])),
          "tris", v["manifestTriangles"], "->", l["triangles"],
          "box", [round(x) for x in l["lo"]], [round(x) for x in l["hi"]], "FBX" if v["latestFbx"] else ("fbx-old" if v["fbx"] else "-"),
          l["file"].split("Evidence/")[1][:70])
