"""Face-by-face check of the two retained factory meshes against the baseline they were cut from.

blender <baseline .blend> --python under_kept.py -- <package dir>          (the baseline is read, never saved)

A face is its loops' positions and UVs, its smoothing flag and its material slot name. Every face of the library's
retained object must be a baseline face; the baseline faces that are missing must be exactly the cut shells.
"""
from collections import Counter
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np

PAIRS = {"H22 | Table retained | mat_0233": "H22 | Undercarriage retained | mat_0233", "H23 | Table retained | mat_0000": "H22 | Undercarriage retained | mat_0000"}


def faces(obj):
    mesh, out = obj.data, []
    layers = sorted(mesh.uv_layers, key=lambda l: l.name)
    for poly in mesh.polygons:
        loops = []
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            loops.append(tuple(round(c, 4) for c in co) + tuple(round(c, 5) for layer in layers for c in layer.data[li].uv))
        out.append((tuple(sorted(loops)), poly.use_smooth, mesh.materials[poly.material_index].name.split(".")[0]))
    return out, [l.name for l in layers]


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    changes = json.loads((package / "changes-h22-undercarriage.json").read_text(encoding="utf8"))
    cut = {r["replaces"]: r["cut"] for r in changes["changes"] if "cut" in r}
    originals = {name: faces(bpy.data.objects[name]) for name in PAIRS}
    with bpy.data.libraries.load(str(package / changes["library"]), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in PAIRS.values()]
    kept = {obj.name: faces(obj) for obj in dst.objects}
    report, ok = {}, True
    for old, new in PAIRS.items():
        (was, was_layers), (now, now_layers) = originals[old], kept[new]
        a, b = Counter(was), Counter(now)
        missing, extra = a - b, b - a
        boxes = [(np.array(c["boundsMin"]) - .02, np.array(c["boundsMax"]) + .02) for c in cut[old].values()]
        outside = 0
        for face, count in missing.items():
            pts = np.array([p[:3] for p in face[0]]) * [1, -1, 1]
            if not any((pts >= lo).all() and (pts <= hi).all() for lo, hi in boxes):
                outside += count
        row = dict(baselineFaces=len(was), keptFaces=len(now), keptFacesNotInBaseline=sum(extra.values()), removedFaces=sum(missing.values()),
                   removedFacesExpected=sum(c["faces"] for c in cut[old].values()), removedFacesOutsideTheCutShells=outside,
                   uvLayers=dict(baseline=was_layers, kept=now_layers), compared="loop positions (1e-4 cm), UVs (1e-5), smooth flag, material slot name")
        row["identical"] = not extra and not outside and row["removedFaces"] == row["removedFacesExpected"] and was_layers == now_layers
        ok &= row["identical"]
        report[new] = row
        print("KEPT", new, row)
    (package / "kept.json").write_text(json.dumps(dict(ticket=changes["ticket"], librarySHA256=changes["librarySHA256"], objects=report, passed=bool(ok)), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("KEPT CHECK", "PASSED" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()