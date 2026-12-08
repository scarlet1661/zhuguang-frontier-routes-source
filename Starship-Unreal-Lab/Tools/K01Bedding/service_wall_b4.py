"""Run the sink's folded backsplash into the existing clock shoe, using the B3 wall."""
import json
import os
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import service_wall_b3 as b3
from service_wall_b3 import base, mesh


OUT = b3.OUT.parent / "b4-continuous-liner"
CLOCK_FIT = "--clock-fit" in sys.argv
if CLOCK_FIT:
    OUT = OUT/"r1-clock-fit"
NAME = "part_00198"
LEFT = -35.61
RIGHT = 97.27                 # The actual clock mounting shoe starts at X 97.30.
SEAM = (79.87, 80.13)         # Match the existing structural wall module joint.
MATERIAL_SKIN = base.EDGE
MATERIAL_EDGE = "mat_0001"


def fade(x, a, b):
    return b3.ease(b3.progress(x, a, b))


def limits(x):
    lift = b3.sill(x) - 112.
    lower = b3.sill(x) + 1.32 + 2.55 * fade(x, 56., RIGHT)
    upper = 149.42 + lift * fade(x, LEFT, LEFT + 24.) - 6.25 * fade(x, 57., RIGHT)
    if CLOCK_FIT:
        # One rise from the horizontal splashback to the clock shoe. Removing
        # height in a second bend near the end used to create a local downturn.
        upper_at_clock = 149.42 + b3.sill(RIGHT) - 112. - 6.25
        upper = 149.42 + (upper_at_clock - 149.42) * fade(x, LEFT, RIGHT)
    return lower, upper


def rail_front(x, z):
    """Visible face of the approved B3 extrusion, in the ship's Y direction."""
    height = z - b3.sill(x)
    depth = min(height, base.HEIGHT - height)
    section = ((0., -307.32), (.17, -306.72), (.54, -306.41), (1.02, -306.41),
               (1.35, -306.75), (1.56, -307.91), (2.06, -308.46), (2.67, -308.72))
    for (a, ay), (b, by) in zip(section, section[1:]):
        if depth <= b:
            y = ay + (by - ay) * (depth - a) / (b - a)
            return -308.72 + (y + 308.72) * b3.lip_scale(x)
    return -308.72


def section(x):
    z0, z1 = limits(x)
    # Shallow front face gradually seats deeper as the plate approaches the clock.
    y = -305.83 - 1.65 * fade(x, -16., 92.)
    hem = 1. - .56 * fade(x, -4., 94.)
    return [
        (rail_front(x,z0) + .22, z0),
        (y + .86*hem, z0), (y + 1.34*hem, z0 + .27*hem),
        (y + 1.40*hem, z0 + .60*hem), (y + 1.04*hem, z0 + .97*hem),
        (y + .16*hem, z0 + 1.30*hem), (y, z0 + 1.57*hem),
        (y, z1 - .58), (y - .31, z1 - .17), (y - .85, z1),
        (rail_front(x,z1) + .20, z1), (rail_front(x,z1-.51)+.20, z1-.51),
        (y - .53, z1 - .60), (y - .53, z0 + 1.75*hem),
        (rail_front(x,z0+.60) + .22, z0 + .60),
    ]


def make_sheet():
    piece = mesh.Part(NAME)
    stations = sorted(set(b3.STATIONS) | {LEFT + (RIGHT-LEFT)*i/54. for i in range(55)})
    for start, end in [(LEFT, SEAM[0]), (SEAM[1], RIGHT)]:
        samples = [start, *(x for x in stations if start < x < end), end]
        loops = [piece.loop([(x,y,z) for y,z in section(x)]) for x in samples]
        for row, next_row in zip(loops, loops[1:]):
            for j in range(len(row)):
                k = (j + 1) % len(row)
                mat = MATERIAL_EDGE if j < 5 else base.STAINLESS if j in (10, 14) else MATERIAL_SKIN
                piece.face([row[j], row[k], next_row[k], next_row[j]], mat)
        piece.face(loops[0][::-1], MATERIAL_SKIN)
        piece.face(loops[-1], MATERIAL_SKIN)
    return piece.object()


def tree(obj):
    return BVHTree.FromPolygons([v.co.copy() for v in obj.data.vertices],
                                 [p.vertices[:] for p in obj.data.polygons])


def main():
    OUT.mkdir(exist_ok=True)
    source = b3.OUT/"K01-Living-Service-Wall-B3.blend"
    original = json.loads((b3.OUT/"geometry.json").read_bytes())
    assert mesh.digest(source) == original["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    old = bpy.data.objects[NAME]
    wanted_slots = [s.name for s in old.material_slots]
    bpy.data.objects.remove(old, do_unlink=True)
    part = make_sheet()
    # Keep the identical private slot order used by the mounted B3 piece.
    if [s.name for s in part.material_slots] != wanted_slots:
        material_names = [part.data.materials[p.material_index].name for p in part.data.polygons]
        part.data.materials.clear()
        for name in wanted_slots:
            part.data.materials.append(mesh.material(name))
        for face, name in zip(part.data.polygons, material_names, strict=True):
            face.material_index = wanted_slots.index(name)
    bx = tree(part)
    overlaps = {name:len(bx.overlap(tree(bpy.data.objects[name]))) for name in
                ("part_00199","part_02376","part_02377","part_02373","part_02374")}
    assert not any(overlaps.values()), overlaps
    stations = [LEFT + (RIGHT-LEFT)*i/200 for i in range(201)]
    heights = [hi-lo for lo,hi in (limits(x) for x in stations)]
    top = [limits(x)[1] for x in stations]
    monotone = all(a <= b for a,b in zip(top,top[1:]))
    if CLOCK_FIT:
        assert monotone
    assert min(heights) > 25.
    lo, hi = limits(RIGHT)
    assert 158.94 < lo < hi < 186.96, (lo, hi)
    assert abs(section(LEFT)[7][1] - 148.84) < .001
    scene = OUT/"K01-Living-Service-Wall-B4.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    mesh.OUT = OUT
    assets = mesh.export([part])
    assert assets[NAME]["slots"] == original["assets"][NAME]["slots"]
    data = {"design":"Continuous formed backsplash into the original clock support",
            "baseline":Path(os.path.relpath(b3.OUT,OUT)).as_posix(), "baselineBlendSha256":mesh.digest(source),
            "blendSha256":mesh.digest(scene), "assets":assets, "addCollision":False,
            "geometry":{"shipCm":True,"xStart":LEFT,"xOldStop":22.25,"xNewStop":RIGHT,
                        "minSectionHeight":min(heights),"maxSectionHeight":max(heights),
                        "terminalZ":[lo,hi], "upperEdgeMonotone":monotone,
                        "clockShoeX":97.3, "clockShoeZ":[158.1,187.8],
                        "terminalToShoeXcm":97.30-RIGHT,"flushModuleSeamX":list(SEAM),
                        "changedComponents":[NAME],"visibleConstruction":"one folded skin with an integral lower hem",
                        "nearbyTriangleIntersections":overlaps}}
    (OUT/"geometry.json").write_text(json.dumps(data,indent=2), encoding="utf-8")
    print(data["geometry"], assets[NAME]["triangles"], flush=True)


if __name__ == "__main__":
    main()
