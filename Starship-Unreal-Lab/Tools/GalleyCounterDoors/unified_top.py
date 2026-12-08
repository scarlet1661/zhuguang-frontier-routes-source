"""Form one galley work surface around the approved bowl, keeping the actual drink hardware."""
from pathlib import Path
import json
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / "Tools"))
from GalleyCounterDoors.flush_fit import mesh_tree, z_at
from GalleyCounterDoors.sheet import Skin, area, boundary_loops, _east_weight, _seated_wing_height
from sections import ring_rect
from station import sections_of_mesh

EV = LAB / "Automation/Evidence"
ROOT = EV / "K01GalleySinkStudy/lower-cabinets"
BASE = ROOT / "flush-drainboard"
OUT = ROOT / "unified-worktop"
DRINK = EV / "K01GalleyDrinkStudy/cradles-b/detail-r1"
SOURCE_BOWL = EV / "K01GalleySinkStudy/fixed-a/fit-r2/K01-Galley-Fixed-Tap-A.blend"
TOP = 108.19
SINK = "part_00167"
DRINK_BASE = "part_00178"
DRINK_TAP = "part_01348"
MIRROR = np.array((1., -1., 1.))


def append_objects(file, names):
    with bpy.data.libraries.load(str(file), link=False) as (src, dest):
        assert set(names) <= set(src.objects)
        dest.objects = names
    for obj in dest.objects:
        bpy.context.collection.objects.link(obj)
        for slot in obj.material_slots:
            known = bpy.data.materials.get(slot.material.name.split(".")[0])
            if known:
                slot.material = known
    return dest.objects


def old_rim_loops():
    # Get the two counter-facing boundaries from the pre-press source. The previous
    # iteration stretched this exact contour and left the bowl, rib field and drain intact.
    original, = append_objects(SOURCE_BOWL, [SINK])
    bm = bmesh.new()
    bm.from_mesh(original.data)
    bm.verts.index_update()
    loops = []
    for z, ring_index in ((108.39, 0), (107.83, 1)):
        faces = [f for f in bm.faces if all(abs(v.co.z-z) < .00012 for v in f.verts)]
        rings = sorted(boundary_loops(faces), key=lambda ring: area([v.co.xy[:] for v in ring]), reverse=True)
        assert len(rings) == 2
        path = []
        for v in rings[ring_index]:
            x, y, h = v.co
            if x > -5.7:
                u = min(1., (x+5.7)/5.15)
                x += 19.60*u*u*(3-2*u)
            t = min(1., max(0., (h-107.83)/.56))
            turned = 107.55 + (_seated_wing_height(x,-y)-107.55)*t*t
            path.append(Vector((x,y,h+_east_weight(x)*(turned-h))))
        loops.append(path)
    bm.free()
    mesh = original.data
    bpy.data.objects.remove(original, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    return loops


def worktop(bowl):
    top_ref, bottom_ref = old_rim_loops()
    skin = Skin(bowl, (0,1))
    bm = skin.bm
    bm.verts.ensure_lookup_table()
    tree = KDTree(len(bm.verts))
    for v in bm.verts:
        tree.insert(v.co, v.index)
    tree.balance()
    bounds = []
    for ring in (top_ref, bottom_ref):
        hits = [tree.find(p) for p in ring]
        assert max(d for _,_,d in hits) < .001
        vertices = [bm.verts[i] for _,i,_ in hits]
        assert len(set(vertices)) == len(ring)
        bounds.append(vertices)
    barriers = {bm.edges.get((v, ring[(i+1)%len(ring)])) for ring in bounds for i,v in enumerate(ring)}
    assert None not in barriers

    # Remove only the old turned perimeter. Keep the original pressed field with its
    # four ribs and both faces of the bowl. The two new fields weld to real mesh edges.
    start = min(bm.faces, key=lambda f: f.calc_center_median().x)
    pending = [start]
    strip = {start}
    while pending:
        f = pending.pop()
        for edge in f.edges:
            if edge in barriers:
                continue
            for adjacent in edge.link_faces:
                if adjacent not in strip:
                    pending.append(adjacent)
                    strip.add(adjacent)
    assert 0 < len(strip) < len(bm.faces)*.35
    bmesh.ops.delete(bm, geom=list(strip), context="FACES")
    assert all(v.is_valid for ring in bounds for v in ring)

    # The old dry-side landing was 3.9 mm proud. Bring it onto the same 1.9 mm
    # datum as the right edge. The functional fall between the ribs is untouched.
    for v in bm.verts:
        x, _, z = v.co
        if z > 107.8:
            v.co.z -= .20 * (1.-_east_weight(x)) * min(1., (z-107.8)/.59)
    for v in bounds[0]:
        v.co.z = TOP

    # Dimensions follow the stock 175 cm cabinet nose and the rear return.
    # One light-catching radius runs around all four sides. The bottom lip seats
    # just inside the white folded carrier, including across its panel joints.
    def perimeter(inset, height):
        outline = ring_rect(-65., -249.475, 87.5-inset, 67.025-inset, 2.8-inset, 8)
        return [bm.verts.new((x,-y,height)) for x,y in outline]

    skin.uv_matrix = [np.array(((.125,0.),(0.,.125),(0.,0.))) for _ in skin.layers]
    rings = [perimeter(i,z) for i,z in ((1.17,TOP),(.99,108.17),(.84,108.10),
                                         (.78,108.00),(.80,107.88),(.88,107.77),(1.10,107.71))]
    existing = set(bm.faces)
    skin.fill([rings[0], bounds[0]])
    skin.fill([rings[-1], bounds[1]])
    for a,b in zip(rings,rings[1:]):
        skin.bridge(a,b,True)
    # The drainer uses metric box-projected UVs. Project steep portions of the rolled
    # edge onto a vertical plane, so the fine metal finish also follows the return.
    bm.normal_update()
    for face in set(bm.faces)-existing:
        axis = int(np.argmax(np.abs(face.normal)))
        u,v = ((1,2),(0,2),(0,1))[axis]
        for corner in face.loops:
            for uv in skin.layers:
                corner[uv].uv = (corner.vert.co[u]/8,corner.vert.co[v]/8)
    skin.finish()
    return len(strip)


def seat_fixtures(obj, remove_tray):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    groups = list(sections_of_mesh(bm))
    removed = []
    landings = []
    for group in groups:
        xyz = np.asarray([v.co[:] for v in group])
        low, high = xyz.min(0), xyz.max(0)
        if remove_tray and high[0]-low[0] > 70. and high[1]-low[1] > 54.:
            assert abs(high[2]-109.56) < .01 and abs(low[2]-108.03) < .01
            removed.append(len(group))
            bmesh.ops.delete(bm, geom=list(group), context="VERTS")
        elif 108.70 <= low[2] < 108.81:
            # Draw out just the bottom of the existing feet, leaving the kettle,
            # cup, insert and valve at their tested positions.
            for v in group:
                t = max(0., (110.-v.co.z)/(110.-low[2]))
                v.co.z -= (low[2]-(TOP-.035))*t
            landings.append(round(min(v.co.z for v in group),4))
    assert len(removed) == int(remove_tray) and landings, (obj.name,removed,landings)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return landings


def verify(old, obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    assert all(e.is_manifold for e in bm.edges)
    assert sum(1 for _ in sections_of_mesh(bm)) == 1
    bm.free()
    new = mesh_tree(obj.data)
    # Cross the actual former tray and sink outlines, including the forward joint
    # between the worktop sections. Rays near the equipment sample the bare sheet.
    tracks = [(-207.,-145.,17.),(-232.,-140.,-51.),(-249.,-138.,-51.),(-274.,-140.,-51.)]
    error = max(abs(z_at(new,x,y)-TOP) for y,left,right in tracks for x in np.linspace(left,right,85))
    assert error < .006, error
    for y in (-267.4,-255.7,-243.8,-232.1):
        assert abs(z_at(old,7.,y)-z_at(new,7.,y)) < .003
    slope = {}
    for y in (-261.5,-249.5,-237.8):
        heights = [z_at(new,x,y) for x in (18.7,12.,7.,2.4,-1.8,-6.2,-7.4,-11.)]
        assert all(a >= b-.002 for a,b in zip(heights,heights[1:])) and heights[-1] < 106
        slope[str(y)] = [round(v,4) for v in heights]
    assert z_at(new,-30.,-250.) is None
    return dict(oneConnectedSheet=True, fullWidthCm=round(2*(87.5-.78),2),
                crossSeamMaxDeviationMm=round(error*10,4), dryTopShipZCm=TOP,
                unchangedRibs=4, betweenRibsZCm=slope)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BASE/"K01-Galley-Closed-Detail.blend"))
    bpy.context.preferences.filepaths.save_version = 0
    drink_ids = [DRINK_BASE,"part_00179",*[f"part_{i:05d}" for i in range(1343,1349)]]
    append_objects(DRINK/"K01-Galley-Drink-B-Detail.blend", drink_ids)
    sink = bpy.data.objects[SINK]
    old = mesh_tree(sink.data)
    removed = worktop(sink)
    seats = {k:seat_fixtures(bpy.data.objects[k], k==DRINK_BASE) for k in (DRINK_BASE,DRINK_TAP)}
    checks = verify(old,sink)
    checks.update(removedSinkReturnFaces=removed, drinkFeetShipZCm=seats)
    infos = {}
    for source,keys in ((BASE,[SINK]),(DRINK,[DRINK_BASE,DRINK_TAP])):
        rows = json.loads((source/"geometry.json").read_bytes())["assets"]
        for key in keys:
            mesh = bpy.data.objects[key].data
            row = rows[key].copy()
            mesh.calc_loop_triangles()
            assert [m.name for m in mesh.materials] == row["slots"]
            assert len(mesh.uv_layers)==2 and min(t.area for t in mesh.loop_triangles)>1e-9
            xyz = np.asarray([v.co[:] for v in mesh.vertices])*MIRROR-row["pivot"]
            row.update(triangles=len(mesh.loop_triangles),bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()])
            infos[key] = row
    (OUT/"fbx").mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-Galley-Unified-Worktop.blend"))
    for key,row in infos.items():
        obj = bpy.data.objects[key]
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        pivot=np.array(row["pivot"])*MIRROR
        for v in obj.data.vertices:
            v.co=(np.array(v.co)-pivot)/100
        bpy.ops.export_scene.fbx(filepath=str(OUT/"fbx"/(Path(row["asset"]).name+".fbx")),use_selection=True,
            object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
    (OUT/"geometry.json").write_text(json.dumps(dict(assets=infos,worktopFit=checks),indent=2),encoding="utf8")
    print(json.dumps(checks),flush=True)


if __name__=="__main__":
    main()
