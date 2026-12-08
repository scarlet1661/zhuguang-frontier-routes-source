"""Round the rice kernels and give the intact egg a continuous colour field."""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import breakfast_model824 as last
from breakfast_model824 import previous as meal

ROOT = meal.geo.LAB / "Automation/Evidence/K01Breakfast825"
OUT, FINISH = ROOT / "model", ROOT / "finish"


def open_previous():
    meta = meal.read(last.OUT/"geometry.json")
    path = last.OUT/meta["editableScene"]
    assert meal.geo.digest(path) == meta["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(path))
    bpy.context.preferences.filepaths.save_version = 0
    return meta


def local_xy(vertex):
    return meal.CX-vertex.co.x, -meal.CY-vertex.co.y


def extract_edge():
    open_previous()
    white = bpy.data.objects["Breakfast-Egg-white"].data
    radii = [0.]*168
    for vertex in white.vertices:
        x,y = local_xy(vertex)
        nx,ny = (x-meal.EX)/meal.EW, (y-meal.EY)/meal.EH
        i = round(math.atan2(ny,nx)*len(radii)/math.tau) % len(radii)
        radii[i] = max(radii[i],math.hypot(nx,ny))
    assert min(radii)>.84 and max(radii)<1.18
    FINISH.mkdir(exist_ok=True, parents=True)
    result = dict(halfWidthCm=meal.EW, halfHeightCm=meal.EH, radii=radii, hotspots=last.HOT_SPOTS)
    (FINISH/"edge.json").write_text(json.dumps(result,indent=2),encoding="utf8")


def remap_egg(white):
    mesh = white.data
    top = {}
    for vertex in mesh.vertices:
        xy = local_xy(vertex)
        top[xy] = max(top.get(xy,-math.inf),vertex.co.z)
    uv_layer = mesh.uv_layers[0]
    for loop in mesh.loops:
        vertex = mesh.vertices[loop.vertex_index]
        x,y = local_xy(vertex)
        # Wrap the thin sidewall into the colour just under the top edge rather
        # than collapsing the top and bottom of a vertical quad to the same UV.
        inset = 1.-min(.011, .046*(top[x,y]-vertex.co.z))
        u = .5+inset*(x-meal.EX)/(2.23*meal.EW)
        v = .5+inset*(y-meal.EY)/(2.23*meal.EH)
        uv_layer.data[loop.index].uv = meal.atlas("EggWhite",u,v)
    mesh.update()


def build():
    import rice825

    prior = open_previous()
    OUT.mkdir(exist_ok=True, parents=True)
    desk = bpy.data.objects[meal.DESK]
    white = bpy.data.objects["Breakfast-Egg-white"]
    bed, grain_form, profile = rice825.build(meal)
    assert bed.name == "Breakfast-Rice-bed" and profile["individualGrains"] == prior["rice"]["individualGrains"]
    bpy.data.objects.remove(bpy.data.objects[grain_form.name], do_unlink=True)
    retained = [o for o in bpy.context.scene.objects if o.type == "MESH" and
                (o == desk or not o.name.startswith("part_"))]
    protected = Counter()
    for ob in retained:
        if ob != white:
            protected.update(meal.face_key(ob))
    remap_egg(white)
    grains = grain_form.emit([l.name for l in desk.data.uv_layers])
    assert grains.data.has_custom_normals
    def tree(ob):
        v,t = meal.geo.geometry(ob)
        return BVHTree.FromPolygons(v.tolist(),t,all_triangles=True)
    assert not tree(bpy.data.objects[meal.BOWL]).overlap(tree(grains))

    source = FINISH / "T_K01_Breakfast_BC.png"
    material = bpy.data.materials[meal.MAT]
    target = material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].links[0].from_node
    target.image = bpy.data.images.load(str(source))
    target.image.pack()
    scene = OUT / "K01-Breakfast-Steamed-Rice.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    meal.join(desk,[o for o in retained if o!=desk]+[grains])
    prior_row = prior["assets"][meal.DESK]
    slots = prior_row["slots"]
    mats = {m.name: m for m in desk.data.materials}
    assignments = [slots.index(desk.data.materials[p.material_index].name) for p in desk.data.polygons]
    desk.data.materials.clear()
    for s in slots:
        desk.data.materials.append(mats[s])
    for p,s in zip(desk.data.polygons,assignments,strict=True):
        p.material_index = s
    assert not protected - meal.face_key(desk)
    desk.data.calc_loop_triangles()
    counts = Counter(slots[t.material_index] for t in desk.data.loop_triangles)
    meal.geo.OUT = OUT
    assets = meal.geo.export([desk])
    row = assets[meal.DESK]
    assert row["slots"] == slots and row["bounds"] == prior_row["bounds"]
    for key in ("sourceSlots","sourceTriangles","sourceUassetSha256","bindings"):
        row[key] = prior_row[key]
    row.update(sectionTrianglesBySlot=dict(counts),sha256=meal.geo.digest(OUT/"fbx/batch_001_part_00180.fbx"))
    report = dict(assets=assets,editableScene=scene.name,blendSha256=meal.geo.digest(scene),
                  sourceBlendSha256=prior["blendSha256"],foodColourSha256=meal.geo.digest(source),
                  retainedTriangleCount=protected.total(),changedGroups=[grain_form.name,"Breakfast-Egg-white"],
                  rice=profile)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("Breakfast FBX",row["sha256"],row["triangles"],profile,flush=True)


if __name__ == "__main__":
    extract_edge() if "--edge" in sys.argv else build()
