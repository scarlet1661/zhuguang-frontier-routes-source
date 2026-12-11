"""True sections through the forward table-end joint: baseline, this library, and this library with the optional pedestal.

blender <baseline .blend> --python under_section.py -- <package dir>          (the baseline is read, never saved)

Two vertical planes across the ship, 0.013 cm beside each pivot axis (so that no ray runs along a lathe seam). In each
plane a ray along +X is cast per row through every object near it; a point is inside an object where the count of
entered minus left surfaces is positive. Writes renders/section/section.npz: one array per plane and state holding,
per pixel, a bit per category, and section.json with the categories, the planes and the count of rows whose rays did
not close. under_section_draw.py turns it into the picture.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

PEDESTAL = "part_00181 | HabitatMesh_0199"
X0, X1, Z0, Z1, STEP = 248.4, 256.2, 68.6, 85.2, 0.0125
PLANES = {"long pivot": 238.3 + 0.013, "short pivot": 229.2 + 0.013}
CATEGORIES = [("pedestal", ["part_00181", "Pedestal relieved"]), ("old hanger", ["H22 | Table retained | mat_0233"]), ("old bosses", ["H22 | Table retained | mat_0002"]),
              ("long bar", ["link bar, long"]), ("short bar", ["link bar, short"]), ("hanger", ["table hanger"]), ("pins", ["table pivot pins"]), ("other", [""])]


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def category(name):
    return next(i for i, (_, keys) in enumerate(CATEGORIES) if any(k in name for k in keys))


def scan(state, report):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    out = {}
    for plane, y in PLANES.items():
        rows, cols = int(round((Z1 - Z0) / STEP)), int(round((X1 - X0) / STEP))
        image = np.zeros((rows, cols), dtype=np.uint16)
        open_rows = 0
        for obj in bpy.data.objects:
            if obj.type != "MESH" or not len(obj.data.vertices):
                continue
            box = np.array([tuple(obj.matrix_world @ Vector(c)) for c in obj.bound_box])
            lo, hi = box.min(0), box.max(0)
            if hi[0] < X0 or lo[0] > X1 or hi[2] < Z0 or lo[2] > Z1 or -lo[1] < y or -hi[1] > y or (hi - lo).max() > 600:
                continue
            tree = BVHTree.FromObject(obj, depsgraph)
            bit = np.uint16(1 << category(obj.name))
            for r in range(rows):
                z = Z0 + (r + 0.5) * STEP + 1.3e-4
                origin, depth, events = Vector((X0 - 90.0, -y, z)), 0, []            # from outside everything near: the pedestal is 77 cm long
                for _ in range(200):                                  # single precision at X 250: step on by 0.001 cm, not less
                    hit = tree.ray_cast(origin, Vector((1, 0, 0)), X1 + 90.0 - origin.x)
                    if hit[0] is None:
                        break
                    events.append((hit[0].x, -1 if hit[1].x > 0 else 1))
                    origin = Vector((hit[0].x + 1e-3, -y, z))
                start = None
                if events and events[0][1] < 0:                       # a mesh wound inside out: read it the other way round
                    events = [(x, -step) for x, step in events]
                for x, step in events:
                    if depth == 0 and step > 0:
                        start = x
                    depth += step
                    if depth == 0 and start is not None:
                        a, b = int(np.ceil((start - X0) / STEP - 0.5)), int(np.floor((x - X0) / STEP - 0.5))
                        image[r, max(a, 0):max(min(b + 1, cols), 0)] |= bit
                        start = None
                open_rows += depth != 0
        out[plane] = image
        report[f"{state} / {plane}"] = dict(rowsWhoseRaysDidNotClose=int(open_rows))
        print("SECTION", state, plane, int(open_rows), flush=True)
    return out


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    source = Path(bpy.data.filepath)
    base_hash = digest(source)
    base = json.loads(source.with_name("changes.json").read_bytes())
    changes = json.loads((package / "changes-h22-undercarriage.json").read_text(encoding="utf8"))
    relief = json.loads((package / "optional-pedestal/changes-h22-pedestal.json").read_text(encoding="utf8"))
    retire = set(base["retire"])
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.name.startswith("keep-out") or obj.name.split(" | ")[0] in retire:
            bpy.data.objects.remove(obj, do_unlink=True)

    def append(path):
        with bpy.data.libraries.load(str(path), link=False) as (src, dst):
            dst.objects = list(src.objects)
        for obj in dst.objects:
            bpy.context.scene.collection.objects.link(obj)
    report, arrays = {}, {}
    for plane, image in scan("before", report).items():
        arrays[f"before|{plane}"] = image
    for row in changes["delete"]:
        bpy.data.objects.remove(bpy.data.objects[row["object"]], do_unlink=True)
    append(package / changes["library"])
    for plane, image in scan("after", report).items():
        arrays[f"after|{plane}"] = image
    bpy.data.objects.remove(bpy.data.objects[PEDESTAL], do_unlink=True)
    append(package / "optional-pedestal" / relief["library"])
    for plane, image in scan("relief", report).items():
        arrays[f"relief|{plane}"] = image
    out = package / "renders/section"
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "section.npz", **arrays)
    for key, image in arrays.items():
        bits = np.array([(image >> i) & 1 for i in range(len(CATEGORIES))])
        shared = (bits.sum(0) > 1)
        report[key.replace("|", " / ")]["areaSharedByTwoCategoriesCm2"] = round(float(shared.sum() * STEP * STEP), 4)
    (out / "section.json").write_text(json.dumps(dict(
        side="forward joint", x=[X0, X1], z=[Z0, Z1], cmPerPixel=STEP, planesY=PLANES, categories=[c for c, _ in CATEGORIES], tableUndersideZ=changes["assembly"]["tableUndersideZ"],
        baselineSHA256=base_hash, librarySHA256=changes["librarySHA256"], pedestalLibrarySHA256=relief["librarySHA256"],
        method="per row one ray along +X through each object near the plane; inside where entered minus left surfaces is positive", states=report), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    assert digest(source) == base_hash, "baseline changed"
    print("SECTION DONE", report)


if __name__ == "__main__":
    main()
