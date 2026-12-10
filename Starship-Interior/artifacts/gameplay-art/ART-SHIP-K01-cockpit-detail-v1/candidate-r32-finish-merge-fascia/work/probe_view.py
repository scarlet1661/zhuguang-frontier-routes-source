import json, sys
from pathlib import Path
d = json.loads((Path(__file__).resolve().parent / "probe.json").read_text(encoding="utf8"))
names = d["names"]
which = sys.argv[1:] or [k for k in d if k not in ("named", "names", "actions")]
used = set()
for k in which:
    if k == "named":
        for n, r in d["named"].items():
            print(n, r["lo"], r["hi"], "ANIM" if r["animated"] else "", r["parent"] or "", r["props"] or "", r["constraints"] or "", "HID" if r["hidden"] else "")
        continue
    g = d[k]
    print("==", k, {a: b for a, b in g.items() if a != "rows"})
    for row in g["rows"]:
        print("%4d " % row["z"] + " ".join("  .   " if h is None else "%3d" % h[0] for h in row["hits"]))
        used |= {h[0] for h in row["hits"] if h}
    print("-- depth")
    for row in g["rows"]:
        print("%4d " % row["z"] + " ".join("  .  " if h is None else "%5.1f" % h[1] for h in row["hits"]))
for i in sorted(used):
    print(i, names[i])
print("actions", d["actions"])
