"""Seat the stainless draining wing on the existing K-01 counter, in ship centimetres."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB / "Tools"))
sys.path.insert(0, str(LAB / "Tools/GalleyDrinkStudy/detail"))
sys.path.insert(0, str(LAB / "Tools/PilotSeat756"))
from GalleyCounterDoors.sheet import form_drainboard
from GalleySinkA.stock_cut import source_surface

EV = LAB / "Automation/Evidence/K01GalleySinkStudy"
BASE = EV / "lower-cabinets/closed-detail"
OUT = BASE.parent / "flush-drainboard"
BOWL = EV / "fixed-a/fit-r2/K01-Galley-Fixed-Tap-A.blend"
ASSEMBLY = "K01-Galley-Closed-Detail.blend"
PART = "part_00167"


def mesh_tree(mesh):
    mesh.calc_loop_triangles()
    return BVHTree.FromPolygons([v.co.copy() for v in mesh.vertices],
                                 [t.vertices[:] for t in mesh.loop_triangles], all_triangles=True)


def z_at(tree, x, y, underside=False):
    start, direction = (107., 1.) if underside else (130., -1.)
    pos, _, _, _ = tree.ray_cast(Vector((x, -y, start)), Vector((0, 0, direction)))
    return None if pos is None else float(pos.z)


def inspect(old, new):
    rows = {r["id"]: r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    support, _, _ = source_surface(LAB, rows["part_00165"])
    tile = BVHTree.FromPolygons(support.reshape((-1,3)), np.arange(support.size//3).reshape((-1,3)), all_triangles=True)
    readings = {}
    for name, tree in (("previous", old), ("flush", new)):
        # Same straight rim, clear of the ribs and the worktop panel joints.
        top = [(z_at(tree, x, y)-z_at(tile, x, y))*10
               for x in np.linspace(19.,20.15,24) for y in (-275.,-261.5,-249.5,-237.8,-222.)]
        gap = [(z_at(tree,20.38,y,True)-z_at(tile,20.38,y))*10
               for y in np.linspace(-275.,-222.,54)]
        readings[name] = {"maxRightRimAboveTileMm": round(max(top),3),
                          "outerReturnAirGapMm": round(max(0.,max(gap)),3)}
    assert readings["previous"]["maxRightRimAboveTileMm"] > 17
    assert readings["previous"]["outerReturnAirGapMm"] > 5
    assert readings["flush"]["maxRightRimAboveTileMm"] <= 2
    assert readings["flush"]["outerReturnAirGapMm"] == 0
    xs = [18.7, 16.5, 12., 7., 2.4, -1.8, -3.6, -6.2, -7.4, -11.]
    channels = {}
    for y in (-261.5,-249.5,-237.8):
        h = [z_at(new,x,y) for x in xs]
        assert all(a >= b-.002 for a,b in zip(h,h[1:])), (y,h)
        assert h[0]-h[6] > .1 and h[-1] < 106
        channels[str(y)] = [round(v,4) for v in h]
    clearance = [z_at(new,x,y)-z_at(tile,x,y)
                 for x in np.linspace(-1.8,18.7,26) for y in np.linspace(-278.,-219.,28)]
    assert min(clearance) > .01, min(clearance)
    return {"rightRim":readings, "betweenRibsXcm":xs, "betweenRibsZcm":channels,
            "minimumTopOverSupportMm":round(min(clearance)*10,3)}


def main():
    before_sha = hashlib.sha256((BASE/ASSEMBLY).read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(BASE/ASSEMBLY))
    bpy.context.preferences.filepaths.save_version = 0
    obj = bpy.data.objects[PART]
    previous = obj.data
    old = mesh_tree(previous)
    unchanged = {tuple(round(n,4) for n in v.co) for v in previous.vertices if v.co.z < 107.8}
    material = previous.materials[0]
    with bpy.data.libraries.load(str(BOWL), link=False) as (src, dst):
        assert PART in src.objects
        dst.objects = [PART]
    imported = dst.objects[0]
    obj.data = imported.data
    bpy.data.objects.remove(imported, do_unlink=True)
    assert previous.users == 0
    bpy.data.meshes.remove(previous)
    obj.data.name = PART
    obj.data.materials[0] = material
    form_drainboard(obj, level_edge=True)
    mesh = obj.data
    mesh.calc_loop_triangles()
    assert unchanged <= {tuple(round(n,4) for n in v.co) for v in mesh.vertices}
    assert len(mesh.uv_layers)==2 and min(t.area for t in mesh.loop_triangles)>1e-9
    result = inspect(old, mesh_tree(mesh))
    row = json.loads((BASE/"geometry.json").read_bytes())["assets"][PART].copy()
    assert [m.name for m in mesh.materials] == row["slots"]
    xyz = np.array([v.co[:] for v in mesh.vertices])*(1,-1,1)-row["pivot"]
    row.update(triangles=len(mesh.loop_triangles), bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()])
    (OUT/"fbx").mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/ASSEMBLY))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    pivot=np.array(row["pivot"])*(1,-1,1)
    for v in mesh.vertices:
        v.co=(np.asarray(v.co)-pivot)/100
    bpy.ops.export_scene.fbx(filepath=str(OUT/"fbx"/(Path(row["asset"]).name+".fbx")),
        use_selection=True, object_types={"MESH"}, axis_forward="-Y", axis_up="Z", apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="OFF", bake_anim=False)
    result["upstreamAssemblySha256"]=before_sha
    result["unchangedLowerBowlVertices"]=len(unchanged)
    (OUT/"geometry.json").write_text(json.dumps({"assets":{PART:row},"fitMeasurements":result},indent=2),encoding="utf8")
    print(json.dumps(result,indent=2), flush=True)


if __name__=="__main__":
    main()
