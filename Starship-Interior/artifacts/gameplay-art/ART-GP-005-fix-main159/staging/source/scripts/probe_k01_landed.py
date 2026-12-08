# ART-GP-005 (Claude): read-only probe of the K-01 exterior scene (freight-art-v132 ext5 build). Prints world bounds of the
# boarding / freight / landing-gear groups so the floor guidance can be checked against Codex's MAIN-155 walk evidence.
# Blender: X starboard, Y nose, Z up, metres. UE cm = 100 * (B.y, B.x, B.z).
# Usage: blender -b scene-after-EXT.blend --python probe_k01_landed.py -- <out json>
import bpy, sys, json
from mathutils import Vector
OUT = sys.argv[sys.argv.index("--") + 1:][0]
GROUPS = ("Kestrel/ShipBoarding", "Kestrel/ShipFreight", "Kestrel/LandingMechanisms", "Kestrel/Boarding")
def bounds(o):
    ps = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(p[i] for p in ps) for i in range(3)], [max(p[i] for p in ps) for i in range(3)]
rows, agg = [], {}
for o in bpy.data.objects:
    if o.type != "MESH": continue
    p = str(o.get("path", ""))
    g = next((g for g in GROUPS if p.startswith(g)), None)
    if not g: continue
    lo, hi = bounds(o); key = "/".join(p.split("/")[:3])
    a = agg.setdefault(key, [list(lo), list(hi), 0])
    a[0] = [min(a[0][i], lo[i]) for i in range(3)]; a[1] = [max(a[1][i], hi[i]) for i in range(3)]; a[2] += 1
    if lo[2] < -1.5: rows.append({"name": o.name, "path": p, "min": [round(v, 4) for v in lo], "max": [round(v, 4) for v in hi]})
out = {"groups": {k: {"min": [round(v, 4) for v in a[0]], "max": [round(v, 4) for v in a[1]], "count": a[2]} for k, a in sorted(agg.items())},
       "groundContacts": sorted(rows, key=lambda r: r["path"])}
json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("PROBE_OK", len(rows))
