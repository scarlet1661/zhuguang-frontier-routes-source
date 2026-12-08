"""Reshape the existing fried edge and rice in the approved breakfast scene."""
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import breakfast_a_model as previous

OUT = previous.geo.LAB / "Automation/Evidence/K01Breakfast824/model"
HOT_SPOTS = [(-2.73, .23, .85), (-1.59, .37, 1.), (-.94, .10, .75),
             (.19, .24, .66), (1.29, .35, .93), (2.58, .18, .78)]


def heat(angle):
    return max(strength * math.exp(-(math.remainder(angle - centre, math.tau) / width)**2)
               for centre, width, strength in HOT_SPOTS)


def mirror_tile(value):
    return .06 + .88 * (1 - abs(value % 2 - 1))


def egg_white():
    part = previous.Food("Egg-white")
    n = 168
    rng = random.Random(824)
    jagged = [rng.uniform(-1., 1.) for _ in range(n)]
    top, bottom = [], []
    # Radius of the white is stable under the yolk. The thin outer skirt spreads
    # into fingers where pan contact was hot, and folds back at a few tips.
    levels = (.13, .29, .45, .61, .74, .83, .89, .925, .955, .98, 1.)
    for r in levels:
        hi, lo = [], []
        for i in range(n):
            a = math.tau * i / n
            scorch = heat(a)
            tear = .47*jagged[i] + .29*jagged[i-1] + .24*jagged[(i+1) % n]
            rim = previous.outline(a)
            blend = previous.smooth((r-.81)/.19)
            texture = .025*math.sin(13*a+.6) + .017*math.sin(26*a-.3) + .042*tear
            # Let the inner boundary of a fried patch wander independently from
            # the silhouette. The facing side of an egg rarely has parallel edges.
            inner_wave = math.sin(math.pi*previous.guard((r-.83)/.17))
            waviness = .015*math.sin(17*a+.4) + .012*math.sin(39*a) + .008*tear
            reach = (r+inner_wave*waviness)*rim + blend*(.22 + .78*scorch)*texture
            x = previous.EX + previous.EW * reach * math.cos(a)
            y = previous.EY + previous.EH * reach * math.sin(a)
            buckle = blend*scorch*(.12*math.sin(23*a)+.065*tear)
            z = previous.white_height(x, y) + buckle
            thickness = .048 + .16*(1.-r)**.65 + blend*scorch*(.025 + .012*tear)
            hi.append(part.point(x, y, z))
            lo.append(part.point(x, y, z-thickness))
        top.append(hi)
        bottom.append(lo)

    def face(ids, toasted):
        if toasted:
            # Project crust at the scale of individual blisters. Following the
            # entire outline with a strip of UVs produces parallel fried bands.
            uv = [(mirror_tile((x+.32*y)/2.15), mirror_tile((y-.32*x)/2.15))
                  for x, y, _ in (part.verts[j] for j in ids)]
        else:
            uv = [(.5+(x-previous.EX)/(2.23*previous.EW), .5+(y-previous.EY)/(2.23*previous.EH))
                  for x, y, _ in (part.verts[j] for j in ids)]
        part.face(ids, "Lace" if toasted else "EggWhite", uv)

    for sheet in (top, bottom):
        z = previous.white_height(previous.EX, previous.EY) - (.214 if sheet is bottom else 0.)
        centre = part.point(previous.EX, previous.EY, z)
        for i in range(n):
            face((centre, sheet[0][i], sheet[0][(i+1) % n]), False)

    def rim_hole(quad):
        # A tiny blister burst through the crisp skirt. Give the opening an
        # oval perimeter and thickness instead of removing a rectangular face.
        corners = [part.verts[j] for j in quad]
        inner = []
        for k in range(8):
            a = -3*math.pi/4 + k*math.tau/8
            u, v = .5+.44*math.cos(a), .5+.40*math.sin(a)
            weights = ((1-u)*(1-v), u*(1-v), u*v, (1-u)*v)
            inner.append(part.point(*(sum(w*c[d] for w, c in zip(weights, corners)) for d in range(3))))
        for k in range(4):
            j = (k+1) % 4
            face((quad[k], quad[j], inner[2*j], inner[2*k+1], inner[2*k]), True)
        return inner

    holes = 0
    for level in range(len(levels)-1):
        mid = (levels[level]+levels[level+1])*.5
        for i in range(n):
            j = (i+1) % n
            a = math.tau*(i+.5)/n
            scorch = heat(a)
            breakup = .52 + .20*math.sin(19*a+1.5) + .15*math.sin(41*a) + .13*jagged[i]
            width = max(0., scorch*(.08+.13*breakup)-.024)
            toasted = mid > 1.-width
            punched = toasted and level in (8, 9) and (i in (4, 6, 33, 37, 69, 92, 124, 128, 143))
            apertures = []
            for sheet in (top, bottom):
                ids = (sheet[level][i], sheet[level][j], sheet[level+1][j], sheet[level+1][i])
                if punched:
                    apertures.append(rim_hole(ids))
                else:
                    face(ids, toasted)
            if punched:
                hi, lo = apertures
                for k in range(8):
                    l = (k+1) % 8
                    face((hi[k], hi[l], lo[l], lo[k]), True)
                holes += 1
            if level == len(levels)-2:
                face((top[-1][i], top[-1][j], bottom[-1][j], bottom[-1][i]), width > .012)
    return part, holes


def build():
    import rice824

    OUT.mkdir(exist_ok=True, parents=True)
    prior = previous.read(previous.OUT / "geometry.json")
    source = previous.OUT / prior["editableScene"]
    assert previous.geo.digest(source) == prior["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    desk = bpy.data.objects[previous.DESK]
    uv_layers = [layer.name for layer in desk.data.uv_layers]
    bed, grains, rice = rice824.build(previous)
    white, holes = egg_white()
    parts = [bed, grains, white]
    for part in parts:
        bpy.data.objects.remove(bpy.data.objects[part.name], do_unlink=True)
    fixed = [ob for ob in bpy.context.scene.objects if ob.type == "MESH"
             and (ob == desk or not ob.name.startswith("part_"))]
    assert {previous.BOWL, "Breakfast-Egg-yolk", "Breakfast-Seared-pieces", "Breakfast-Leafy-greens"} <= {ob.name for ob in fixed}
    proof = Counter()
    for ob in fixed:
        proof.update(previous.face_key(ob))

    new = [p.emit(uv_layers) for p in parts]
    def collider(ob):
        vertices, triangles = previous.geo.geometry(ob)
        return BVHTree.FromPolygons(vertices.tolist(), triangles, all_triangles=True)
    bowl = collider(bpy.data.objects[previous.BOWL])
    for ob in new:
        assert not bowl.overlap(collider(ob)), ob.name
    scene = OUT / "K01-Breakfast-Loose-Rice.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))

    previous.join(desk, [o for o in fixed if o != desk] + new)
    old_row = prior["assets"][previous.DESK]
    mats = {m.name: m for m in desk.data.materials}
    indices = [old_row["slots"].index(desk.data.materials[p.material_index].name) for p in desk.data.polygons]
    desk.data.materials.clear()
    for slot in old_row["slots"]:
        desk.data.materials.append(mats[slot])
    for polygon, index in zip(desk.data.polygons, indices, strict=True):
        polygon.material_index = index
    assert not proof - previous.face_key(desk)
    desk.data.calc_loop_triangles()
    counts = Counter(desk.data.materials[t.material_index].name for t in desk.data.loop_triangles)
    previous.geo.OUT = OUT
    assets = previous.geo.export([desk])
    row = assets[previous.DESK]
    assert row["slots"] == old_row["slots"] and row["bounds"] == old_row["bounds"]
    for key in ("sourceSlots", "sourceUassetSha256", "sourceTriangles", "bindings"):
        row[key] = old_row[key]
    row.update(sectionTrianglesBySlot=dict(counts), sha256=previous.geo.digest(OUT / "fbx/batch_001_part_00180.fbx"))
    report = dict(assets=assets, editableScene=scene.name, blendSha256=previous.geo.digest(scene),
                  sourceBlendSha256=prior["blendSha256"], retainedTriangleCount=proof.total(),
                  changedGroups=[p.name for p in parts], rice=rice, eggBlisters=holes)
    (OUT/"geometry.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print("Verified breakfast FBX", row["sha256"], row["triangles"], rice, flush=True)


if __name__ == "__main__":
    build()
