"""Seat the bottom of the bedside reading column on the actual bunk deck."""
import json
import sys
from math import sqrt
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import berth_b_column_joints as column

geo = column.geo
BASE = geo.STUDY / "berth-reading-zone-b-joints/left/final"
OUT = geo.STUDY / "berth-reading-zone-b-pillow-joint/metal"


def load_mesh(place, name):
    src, = (geo.STUDY / place).glob("*.blend")
    with bpy.data.libraries.load(str(src), link=False) as (_, loaded):
        loaded.objects = [name]
    return loaded.objects[0]


def vertical_hit(tree, x, y):
    pos = tree.ray_cast(Vector((x, -y, 104)), Vector((0, 0, -1)))[0]
    return None if pos is None else round(pos.z, 2)


def setup():
    source, = BASE.glob("*.blend")
    base = json.loads((BASE / "geometry.json").read_bytes())
    assert geo.digest(source) == base["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    nearby = {}
    for tag, place, name in (
        ("deck", "underbunk-fronts/sliding-e", "part_00146"),
        ("mattress", "turned-back-b/mattress-and-deck-r1", "part_00147"),
        ("pillow", "turned-back-b/pillow-b-finish", "part_01297"),
    ):
        nearby[tag] = column.surface(load_mesh(place, name))
    return base, bpy.data.objects[column.PART], nearby


def probe():
    _, _, trees = setup()
    for x in (88.8, 91, 94, 98, 102, 108, 118, 143):
        print(x, [(y, *(vertical_hit(t, x, y) for t in trees.values())) for y in
                  (-308, -305, -302, -300, -298, -296, -294, -292, -290, -288, -285, -282, -279)], flush=True)


def build():
    base, obj, trees = setup()
    OUT.mkdir(parents=True, exist_ok=True)
    idx = obj.data.materials.find(column.MAT)
    metal = {v for f in obj.data.polygons if f.material_index == idx for v in f.vertices}
    old_positions = [v.co.copy() for v in obj.data.vertices]
    touched = []
    for index in metal:
        vert = obj.data.vertices[index]
        x, y, z = vert.co.x, -vert.co.y, vert.co.z
        if z >= 86:
            continue
        # Round the lower outside corner in elevation. The rim now lands on the
        # rounded deck corner instead of ending outboard over a dark wedge.
        lower = max(0, min(1, (z - 63.24) / 22.76))
        turn = 1 - sqrt(max(0, lower * (2 - lower)))
        tail = 1 - column.ease((x - 88.8) / 38.0)
        # Keep the wall-side return stationary in depth. Only recurve the
        # exposed nose and its hem, staying clear of the mattress piping.
        front_weight = column.ease((y - column.BACK) / (column.FACE - column.BACK))
        old_reach = 2.22 + 5.9 * (1 - column.ease((x - 89.4) / 13.0))
        landing = -.25 + 2.46 * (1 - column.ease((x - 89.4) / 24.0))
        y -= (old_reach - landing) * turn * front_weight
        x += 12.0 * turn * tail
        z -= .11 * (1 - column.ease(lower))
        vert.co = (x, -y, z)
        touched.append(index)
    obj.data.update()
    assert all(v.co == p for i, (v, p) in enumerate(zip(obj.data.vertices, old_positions))
               if i not in metal or p.z >= 86)
    tree = column.surface(obj)
    checks = {}
    for name, other in trees.items():
        contacts = tree.overlap(other)
        clear = min(other.find_nearest(obj.data.vertices[i].co)[3] for i in touched)
        assert not contacts and clear > 0, (name, contacts[:2], clear)
        checks[name] = dict(intersections=0, nearestEditedVertexCm=clear)
    seat = []
    for i in touched:
        v = obj.data.vertices[i].co
        if -v.y < -298.8 or v.z > 63.02:
            continue
        height = vertical_hit(trees["deck"], v.x, -v.y)
        if height is not None:
            seat.append(v.z - height)
    assert seat and 0 < min(seat) <= max(seat) < .7, seat
    scene = OUT / "K01-Pillow-Column-Foot.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    geo.OUT = OUT
    assets = geo.export([obj])
    row = assets[column.PART]
    original = base["assets"][column.PART]
    for field in ("slots", "pivot", "triangles", "uvChannels"):
        assert row[field] == original[field], field
    row["bindings"] = original["bindings"]
    row["sha256"] = geo.digest(OUT / "fbx" / (Path(row["asset"]).name + ".fbx"))
    result = dict(assets=assets, baselineFbx=original["sha256"], blendSha256=geo.digest(scene),
                  changedVertices=len(touched), unchangedAboveZCm=86, contacts=checks,
                  visibleFootAboveDeckCm=[min(seat), max(seat)], testOnly=True)
    (OUT / "geometry.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print(checks, result["visibleFootAboveDeckCm"], flush=True)


if __name__ == "__main__":
    (probe if "--probe" in sys.argv else build)()
