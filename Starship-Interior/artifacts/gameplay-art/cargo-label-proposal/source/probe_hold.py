# Cargo-label mounting-face proposal (Claude): read-only probe of the K-01 scene (freight-art-v132 ext5 build) for the cargo hold.
# Prints world bounds (Blender: X starboard, Y nose, Z up, metres; UE cm = 100 * (B.y, B.x, B.z)) of the cargo berths, their
# labels / capacity plates, and the deck under them, to check the runtime bay homes from runtime-cargo-bindings.json.
# Usage: blender -b scene-after-EXT.blend --python probe_hold.py -- <out json>
import bpy, sys, json
from mathutils import Vector
OUT = sys.argv[sys.argv.index("--") + 1:][0]
def bounds(o):
    ps = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(p[i] for p in ps) for i in range(3)], [max(p[i] for p in ps) for i in range(3)]
agg, deck = {}, []
for o in bpy.data.objects:
    if o.type != "MESH": continue
    p = str(o.get("path", "")); lo, hi = bounds(o)
    if p.startswith("MissionFixtures/CargoBerths"):
        key = "/".join(p.split("/")[:3]); a = agg.setdefault(key, [list(lo), list(hi), 0, set()])
        a[0] = [min(a[0][i], lo[i]) for i in range(3)]; a[1] = [max(a[1][i], hi[i]) for i in range(3)]; a[2] += 1; a[3].add(p.split("/")[3] if p.count("/") >= 3 else "")
    # walkable deck pieces under the hold: wide, thin, horizontal, in the berth y range
    if hi[2] - lo[2] < .12 and hi[0] - lo[0] > 1.0 and hi[1] - lo[1] > 1.0 and -7.5 < (lo[1] + hi[1]) / 2 < -2.0 and -.3 < hi[2] < .6:
        deck.append({"name": o.name, "path": p, "min": [round(v, 3) for v in lo], "max": [round(v, 3) for v in hi]})
out = {"berths": {k: {"min": [round(v, 3) for v in a[0]], "max": [round(v, 3) for v in a[1]], "count": a[2], "children": sorted(a[3])[:40]} for k, a in sorted(agg.items())},
       "deckCandidates": sorted(deck, key=lambda r: -r["max"][2])[:12]}
json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("PROBE_OK", len(agg), len(deck))
