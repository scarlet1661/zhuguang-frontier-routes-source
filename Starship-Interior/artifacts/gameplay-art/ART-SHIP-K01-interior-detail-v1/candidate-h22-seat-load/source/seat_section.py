"""Cuts the seat with vertical planes and writes the cut lines (ship cm) to sections.json.

blender K01-HAB-H22-seat.blend --python seat_section.py -- <package dir>

Per plane: the H22 cushion and edge strip at rest and at full load (loads/*.npz), the baseline cushion and welt they
replace (context/targets.npz) and every neighbour the plane meets inside the seat box. seat_section_draw.py draws them.
"""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np

PLANES = [dict(name="X221.8", axis=0, at=221.8, note="fore-aft cut through the port sit bone"),
          dict(name="X228.3", axis=0, at=228.3, note="fore-aft cut 0.3 cm off the seat centreline (mesh vertices lie on it), between the thighs"),
          dict(name="Y165.5", axis=1, at=165.5, note="cross cut through both sit bones"),
          dict(name="Y190.0", axis=1, at=190.0, note="cross cut near the front edge, through the fixed link bar")]
LO, HI = np.array([198.0, 148.0, 40.0]), np.array([258.0, 199.0, 58.0])


def cut(verts, tris, axis, at):
    """Segments where the plane meets the triangles, as pairs of (along, z)."""
    p = np.asarray(verts, dtype=float)[np.asarray(tris)]
    d = p[:, :, axis] - at
    out = []
    for tri, dist in zip(p[(d.min(1) < 0) & (d.max(1) > 0)], d[(d.min(1) < 0) & (d.max(1) > 0)]):
        pts = []
        for i in range(3):
            j = (i + 1) % 3
            if (dist[i] < 0) != (dist[j] < 0):
                q = tri[i] + (tri[j] - tri[i]) * (dist[i] / (dist[i] - dist[j]))
                pts.append([round(float(q[1 - axis]), 4), round(float(q[2]), 4)])
        if len(pts) == 2:
            out.append(pts)
    return out


def fan(start, total, loop):
    return [[loop[s], loop[s + k], loop[s + k + 1]] for s, n in zip(start, total) for k in range(1, n - 1)]


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    changes = json.loads((package / "changes-h22-seat.json").read_text(encoding="utf8"))
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    baseline = np.load(package / "context/baseline.npz")
    targets = np.load(package / "context/targets.npz")
    removed = [d["object"] for d in changes["delete"]]
    new = {}
    for obj in bpy.data.objects:
        mesh = obj.data
        mesh.calc_loop_triangles()
        tris = np.array([tuple(t.vertices) for t in mesh.loop_triangles])
        arrays = np.load(package / changes["load"]["files"][obj.name])
        new[obj.name] = (arrays["position"], arrays["loaded"], tris)
    old = {}
    for k, name in enumerate(["H23 | Table retained | mat_0023", "H14 | Dining | upholstery welt"]):
        old[name] = (targets[f"t{k}_v"], fan(targets[f"t{k}_start"], targets[f"t{k}_total"], targets[f"t{k}_loop"]))
    rows = []
    for plane in PLANES:
        row = dict(plane, rest={}, full={}, old={}, neighbours={})
        for name, (position, loaded, tris) in new.items():
            row["rest"][name] = cut(position, tris, plane["axis"], plane["at"])
            row["full"][name] = cut(loaded, tris, plane["axis"], plane["at"])
        for name, (verts, tris) in old.items():
            row["old"][name] = cut(verts, tris, plane["axis"], plane["at"])
        for item in base["objects"]:
            if item["object"] in removed or not item["inChanges"]:
                continue
            if (np.array(item["boundsMax"]) < LO).any() or (np.array(item["boundsMin"]) > HI).any():
                continue
            segs = [s for s in cut(baseline[item["key"] + "_v"], baseline[item["key"] + "_t"], plane["axis"], plane["at"])
                    if LO[2] <= s[0][1] <= HI[2] and LO[1 - plane["axis"]] <= s[0][0] <= HI[1 - plane["axis"]]]
            if segs:
                row["neighbours"][item["object"] + " | " + str(item["finish"])] = segs
        rows.append(row)
        print("SECTION", plane["name"], {k: len(v) for k, v in row["rest"].items()}, len(row["neighbours"]), flush=True)
    (package / "renders").mkdir(exist_ok=True)
    (package / "renders/sections.json").write_text(json.dumps(dict(frame="ship cm; 'along' is Y for X planes and X for Y planes",
                                                                    planes=rows), ensure_ascii=False) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
