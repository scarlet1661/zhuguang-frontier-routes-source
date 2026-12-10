import json, sys
from pathlib import Path
rep = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
lab = Path(sys.argv[2])
man = json.loads((lab / "SourceData/import-manifest.json").read_text(encoding="utf8"))
rows = {p["id"]: p for p in man["parts"] + man["labels"]}
mats = {m["id"]: m for m in man["materials"]}
mode = sys.argv[3]
def show(b):
    r = rows[b["id"]]
    lo, hi = b["manifestBoundsMin"], b["manifestBoundsMax"]
    print("%-13s %-34s x %7.1f %7.1f  y %7.1f %7.1f  z %6.1f %6.1f  t%5d %s %s" % (b["id"], b["name"][:34], lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], b["triangles"], ",".join(r["slots"]), r["sourcePath"].split("/")[1][:22] + (" '" + r.get("text", "").replace("\n", " / ") + "'" if "text" in r else "")))
sel = []
for b in rep["boxes"]:
    lo, hi = b["manifestBoundsMin"], b["manifestBoundsMax"]
    if mode == "ceiling" and hi[2] > 235 and lo[2] > 200 and hi[0] > -300 and lo[0] < 600 and hi[1] > -330 and lo[1] < 330: sel.append(b)
    if mode == "big" and (hi[0]-lo[0]) * (hi[1]-lo[1]) > 20000 or mode == "bigwall" and (hi[0]-lo[0]) * (hi[2]-lo[2]) > 15000: sel.append(b)
    if mode == "stbd" and hi[1] > 200 and lo[1] < 330 and hi[0] > -300 and lo[0] < 600 and hi[2] > 0 and lo[2] < 300: sel.append(b)
    if mode == "floor" and hi[2] < 30 and hi[2] > -30 and hi[0] > -300 and lo[0] < 600 and hi[1] > -330 and lo[1] < 330: sel.append(b)
    if mode == "labels" and b["list"] == "labels": sel.append(b)
sel.sort(key=lambda b: (b["manifestBoundsMin"][0], b["manifestBoundsMin"][1]))
for b in sel: show(b)
print(len(sel))
used = sorted({s for b in sel for s in rows[b["id"]]["slots"] if s in mats})
for s in used:
    m = mats[s]; print(s, m["name"], [round(m["color"][k], 3) for k in "rgb"], "metal", m["metallic"], "rough", round(m["roughness"], 2), "emit", [round(m["emission"][k], 2) for k in "rgb"], "transparent" if m.get("transparent") else "")