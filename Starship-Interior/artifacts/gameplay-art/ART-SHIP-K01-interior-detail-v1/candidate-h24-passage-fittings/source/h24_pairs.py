"""Debug aid for h24_check.py: prints the triangle pairs behind a reported crossing.

blender --python h24_pairs.py -- <package dir> "<H24 object>" "<other object or part>" [more pairs ...]
"""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

SHRINK = 0.006


def main():
    rest = sys.argv[sys.argv.index("--") + 1:]
    package = Path(rest[0]).resolve()
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    arrays, readback = np.load(package / "context/baseline.npz"), np.load(package / "context/readback.npz")
    with bpy.data.libraries.load(str(package / "K01-HAB-H24-passage.blend"), link=False) as (src, dst):
        dst.objects = list(src.objects)
    mine = {o.name: o for o in dst.objects}
    for name, other in zip(rest[1::2], rest[2::2]):
        mesh = mine[name].data
        co = np.array([tuple(v.co) for v in mesh.vertices]) * [1, -1, 1]
        nm = np.array([tuple(v.normal) for v in mesh.vertices]) * [1, -1, 1]
        mesh.calc_loop_triangles()
        tris = np.array([t.vertices[:] for t in mesh.loop_triangles])
        shrunk = co - SHRINK * nm
        if other + "_v" in readback:
            v, t = readback[other + "_v"].astype(float), readback[other + "_t"]
        else:
            row = next(r for r in base["objects"] if r["object"] == other or r["object"].split(" | ")[0] == other)
            v, t = arrays[row["key"] + "_v"].astype(float), arrays[row["key"] + "_t"]
        hits = BVHTree.FromPolygons(shrunk.tolist(), tris.tolist(), all_triangles=True).overlap(BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True))
        print("PAIRS", name, "x", other, len(hits))
        shown = set()
        for a, b in hits:
            key = (tuple(np.round(shrunk[tris[a]], 3).ravel()), tuple(np.round(v[t[b]], 3).ravel()))
            if key in shown or len(shown) >= 5:
                continue
            shown.add(key)
            print("  mine ", np.round(shrunk[tris[a]], 4).tolist(), "normals", np.round(nm[tris[a]], 2).tolist())
            print("  other", np.round(v[t[b]], 4).tolist())


if __name__ == "__main__":
    main()
