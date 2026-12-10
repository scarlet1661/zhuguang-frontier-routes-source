"""Per-module finish census of the installed native-r31 evidence (read-only)."""
import json, sys
from pathlib import Path
LAB = Path(__file__).resolve().parents[6] / "Starship-Unreal-Lab"
E = LAB / "Automation/Evidence/K01HelmIntegration/native-r31"
plan = json.loads((E / "material-plan.json").read_text(encoding="utf8"))
smap = json.loads((E / "source-map.json").read_text(encoding="utf8"))
props = {}
for key, row in plan.items() if isinstance(plan, dict) else []:
    if isinstance(row, dict) and "source" in row:
        props[row["source"]] = row
want = sys.argv[1:]
mods = {}
where = {}
for o in smap["objects"]:
    new = o["object"].startswith("R31 |")
    for fin, start, count in o["primitiveRanges"]:
        m = mods.setdefault(o["module"], {}).setdefault(fin, [0, 0, 0, 0])
        m[1 if new else 0] += count
        m[3 if new else 2] += 1
    for w in want:
        if w in o["object"]:
            where[o["object"]] = (o["module"], [r[0] for r in o["primitiveRanges"]])
for name, mod in mods.items():
    if not any(v[1] for v in mod.values()) and not any(name == m for m, _ in where.values()):
        continue
    print("MODULE", name, "finishes", len(mod), "newOnly", sum(1 for v in mod.values() if not v[0]))
    for fin, v in sorted(mod.items(), key=lambda kv: -kv[1][0]):
        p = props.get(fin, {})
        base = p.get("base")
        print("  %-62s old %6d/%3d new %5d/%2d base %s m %s r %s" % (
            fin[:62], v[0], v[2], v[1], v[3], None if base is None else [round(b, 2) for b in base[:3]],
            p.get("metal"), p.get("roughness")))
for k, v in where.items():
    print("WHERE", k, v)
