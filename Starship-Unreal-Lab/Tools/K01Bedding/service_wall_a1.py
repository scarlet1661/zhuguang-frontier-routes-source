"""Flush galley sheets tied to the K-01 structural module datums (ship centimetres)."""
import json
import math
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import service_wall_b4 as b4
from service_wall_b4 import b3, base, mesh

OUT = b3.OUT.parent / "a1-flush-panels"
BASELINE = b3.OUT.parent / "b4-continuous-liner/r1-clock-fit"
GAP = .26
LOW = 65.8
FIRST = -151.9
LAST = 97.3 - GAP
JOINS = (-80., 80.)
PANELS = (("part_00200", FIRST, -80.13),
          ("part_00199", -79.87, 79.87),
          ("part_00198", 80.13, LAST))
HOUSINGS = ("part_02380", "part_02377", "part_02374")


def samples(a, b):
    return [a, *(x for x in b3.STATIONS if a < x < b), b]


def installed_sill(x):
    # Match the *tessellated* upper sheet between B3 stations, including the
    # two structural joints. This remains true at the end of the clock panel.
    for _, _, a, b in base.MODULES:
        if a <= x <= b:
            seq = samples(a, b)
            for p, q in zip(seq, seq[1:]):
                if x <= q:
                    slope = (b3.sill(q) - b3.sill(p)) / (q - p)
                    return b3.sill(p) + slope * (x-p), slope
    raise ValueError(x)


def outer_z(x):
    sill, slope = installed_sill(x)
    # The leading tangent of the upper folded skin is 0.56 above its raw
    # edge. Align the raw edges first; both reveal corners then turn inward.
    return sill + base.HEIGHT + .22 - GAP * math.hypot(1., slope)


def section(x):
    high = outer_z(x)
    sill, _ = installed_sill(x)
    # At the lower wall the existing sheet remains as the backing. The new
    # face is 1.4 mm proud there; at the upper seam it meets the upper plane.
    lo_y, hi_y = -308.14, -308.80
    gauge = .075
    return [(lo_y-.035, LOW), (lo_y, LOW+.045), (lo_y, sill+3.0),
            (hi_y, high-.10), (hi_y-.055, high),
            (hi_y-.055-gauge, high), (hi_y-gauge, high-.10),
            (lo_y-gauge, sill+3.0), (lo_y-gauge, LOW+.045),
            (lo_y-.035-gauge, LOW)]


def new_panel(name, a, b):
    sheet = mesh.Part(name)
    base.sweep(sheet, samples(a,b), section, base.EDGE)
    return sheet.object()


def opened_channel(part, xs, line, lip_scale):
    # Cut out the old green side lips and channel behind the three new faces.
    for a, b in ((xs[0], min(xs[-1], FIRST-GAP)),
                 (max(xs[0], LAST+GAP), xs[-1])):
        if b > a:
            xlist = [a, *(x for x in xs if a < x < b), b]
            original_channel(part, xlist, line, lip_scale)


original_channel = base.channel


def preserve_slots(obj, slots):
    names = [obj.data.materials[p.material_index].name for p in obj.data.polygons]
    obj.data.materials.clear()
    for name in slots:
        obj.data.materials.append(mesh.material(name))
    for face, name in zip(obj.data.polygons, names, strict=True):
        face.material_index = slots.index(name)
    # Unreal builds its static-mesh slot list from sections with triangles.
    # Retain the existing assignments on the visible room face; put stock
    # finishes that are no longer exposed on real rear returns instead.
    missing = [i for i in range(len(slots)) if i not in {p.material_index for p in obj.data.polygons}]
    rear = sorted((p for p in obj.data.polygons if p.normal.y > .9 and p.area > .01),
                  key=lambda p: (-p.center.y, p.area))
    for i in missing:
        counts = [sum(p.material_index == j for p in obj.data.polygons) for j in range(len(slots))]
        selected = next(p for p in rear if counts[p.material_index] > 1)
        selected.material_index = i
        rear.remove(selected)
    assert {p.material_index for p in obj.data.polygons} == set(range(len(slots)))


def main():
    OUT.mkdir(exist_ok=True)
    baseline = BASELINE / "K01-Living-Service-Wall-B4.blend"
    baseline_sha = mesh.digest(baseline)
    assert baseline_sha == json.loads((BASELINE / "geometry.json").read_bytes())["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(baseline))
    bpy.context.preferences.filepaths.save_version = 0
    ids = [name for name, _, _ in PANELS] + list(HOUSINGS)
    slots = {name:[s.name for s in bpy.data.objects[name].material_slots] for name in ids}
    for name in ids:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    base.channel = opened_channel
    try:
        walls = base.main_wall(b3.STATIONS, b3.sill, b3.lip_scale)
    finally:
        base.channel = original_channel
    parts = []
    for obj in walls:
        if obj.name in HOUSINGS:
            parts.append(obj)
        else:
            bpy.data.objects.remove(obj, do_unlink=True)
    parts += [new_panel(name,a,b) for name,a,b in PANELS]
    for obj in parts:
        preserve_slots(obj, slots[obj.name])
    bpy.context.view_layer.update()
    obstructions = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    trees = {obj.name:b4.tree(obj) for obj in obstructions}
    intersections = {name:{other:len(trees[name].overlap(tree)) for other,tree in trees.items()
                           if other != name} for name,_,_ in PANELS}
    hits = [(p, o, n) for p, ns in intersections.items() for o,n in ns.items() if n]
    assert not hits, hits
    width_samples = []
    for _,a,b in PANELS:
        for left,right in zip(samples(a,b),samples(a,b)[1:]):
            x=(left+right)/2
            s, slope = installed_sill(x)
            width_samples.append((s+base.HEIGHT+.22-outer_z(x))/math.hypot(1., slope))
    assert all(abs(w-GAP)<1e-6 for w in width_samples)
    assert all(abs(PANELS[i+1][1]-PANELS[i][2]-GAP)<1e-6 and
               abs((PANELS[i+1][1]+PANELS[i][2])*.5-x)<1e-6 for i,x in enumerate(JOINS))
    scene = OUT/"K01-Living-Service-Wall-A1.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    mesh.OUT = OUT
    counts = {part.name:{slot.name:sum(p.material_index==i for p in part.data.polygons)
                         for i,slot in enumerate(part.material_slots)} for part in parts}
    assets = mesh.export(parts)
    assert set(assets) == set(ids)
    report = dict(design="A flush sheets aligned with the two structural wall joints",
                  baselineBlendSha256=baseline_sha, blendSha256=mesh.digest(scene),
                  assets=assets, addCollision=False, materialPolygonCounts=counts,
                  geometry=dict(panels=PANELS, jointAxesXcm=JOINS, clearJointCm=GAP,
                                upperCurveNormalGapCm=[min(width_samples),max(width_samples)],
                                lowerEdgeZcm=LOW, lowerFaceYcm=-308.14, lowerStockYcm=-308.28,
                                upperFaceYcm=-308.80, skinGaugeCm=.075,
                                clockShoeClearanceXcm=97.30-LAST,
                                panelTriangleIntersectionCounts=intersections))
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2), encoding="utf8")
    print("A1", {k:v["triangles"] for k,v in assets.items()}, flush=True)


if __name__ == "__main__":
    main()
