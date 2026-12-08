"""Make the two closed C fronts in ship centimetres, over the continuous galley worktop."""
from pathlib import Path
import json
import sys

import bmesh
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB / "Tools"))
sys.path.insert(0, str(HERE))
from GalleyCounterDoors.make import LOCKERS, load_objects, trace
from GalleyCounterDoors.sheet import Skin
from GalleyCounterDoors.hardware import screw
from forms import MIRROR, RUBBER, joined, material, mesh_object, ring_rect

ROOT = LAB / "Automation/Evidence/K01GalleySinkStudy/lower-cabinets"
PREVIOUS = ROOT / "unified-worktop"
OUT = ROOT / "front-c-louvers"
PAINT = "mat_0001"
WET, DRY = "part_00169", "part_00171"
LOUVER_X = -102.
LEVELS = (30.8, 38.5, 46.2, 53.9)
FIELD_Y = -192.93


def contour(skin, cx, z, hx, hz, radius, y):
    return [skin.bm.verts.new((x, -y, h))
            for x, h in ring_rect(cx, z, hx, hz, radius, 6)]


def discard_outer_return(skin, edge_loop, latch_loops):
    """After lifting both face skins the outside return and latch throat are separate islands."""
    todo = list(edge_loop[0].link_faces)
    removed = set(todo)
    while todo:
        f = todo.pop()
        for e in f.edges:
            for n in e.link_faces:
                if n not in removed:
                    removed.add(n)
                    todo.append(n)
    assert removed and not any(f in removed for ring in latch_loops for v in ring for f in v.link_faces)
    bmesh.ops.delete(skin.bm, geom=list(removed), context="FACES")


def door_skin(ob, dry, stud_centres=()):
    skin = Skin(ob, (0, 2))
    front = -min(v.co.y for v in ob.data.vertices)
    assert abs(front + 192.15) < .015, front
    back = front - .20
    front_rim, front_lock = skin.take_flat(1, -front)
    _, back_lock = skin.take_flat(1, -back)
    if stud_centres:
        # This front is drawn from one sheet. The two new stud bores replace the
        # original paddle throat, including its back wall.
        bmesh.ops.delete(skin.bm, geom=list(skin.bm.verts), context="VERTS")
    else:
        discard_outer_return(skin, front_rim, (front_lock, back_lock))
    # Hinged edges stay on the existing axes. The free edge of the left leaf
    # gains 5 cm over the centre stile, which is still clear of the opposite hinge.
    xmin, xmax = (-136., -67.) if dry else (-56., 8.)
    mid, half = (xmax + xmin)/2, (xmax - xmin)/2
    field_x = LOUVER_X if dry else -24.
    mouths = []
    studs = []
    outward = []
    for y, latch in ((front, front_lock), (back, back_lock)):
        boundary = contour(skin, mid, 55., half-.25, 33.75, 2.65, y)
        outward.append(boundary)
        well = contour(skin, field_x, 42.9, 25.0, 18.0, 2.7, y)
        if stud_centres:
            bores = [[skin.bm.verts.new((x+.27*np.cos(a), -y, h+.27*np.sin(a)))
                      for a in np.linspace(0,2*np.pi,16,endpoint=False)] for x,h in stud_centres]
            studs.append(bores)
        else:
            bores = [latch]
        skin.fill([boundary, *bores, well])
        for inset, depth in ((.20,.03),(.43,.15),(.69,.43),(1.01,.70),(1.31,.78)):
            nxt = contour(skin, field_x, 42.9, 25.-inset, 18.-inset, 2.7-inset*.6, y-depth)
            skin.bridge(well, nxt, True)
            well = nxt
        slits = [contour(skin, field_x, z, 21.25, 2.12, .60, y-.78) for z in LEVELS] if dry else []
        skin.fill([well, *slits])
        mouths.append(slits)
    for a, b in zip(*mouths):
        skin.bridge(a, b)
    for a, b in zip(*studs):
        skin.bridge(a, b)
    # The face, small nose and rear return form a closed sheet, including the latch bore.
    outer = outward[0]
    for cut, radius, y in ((.08,2.80,front-.07),(0.,2.85,front-.23),(0.,2.85,front-1.67),
                           (.19,2.67,front-1.87),(.37,2.49,front-1.87),(.40,2.45,back-.20)):
        nxt = contour(skin, mid, 55., half-cut, 34.-cut, radius, y)
        skin.bridge(outer, nxt, True)
        outer = nxt
    skin.bridge(outer, outward[1], True)
    skin.finish()
    return ob


def formed_louver(z):
    # Section goes down and out, then rolls back under the blade. The ends draw
    # into the skin. A shorter return behind the upper lip leaves the underside open.
    path = [(-.14,2.87),(.01,2.74),(.16,2.54),(.47,2.07),(1.12,1.19),
            (1.78,.18),(1.94,-.34),(1.91,-.59),(1.68,-.78),(1.49,-.74),
            (1.51,-.53),(1.62,-.34),(1.47,.10),(.88,1.07),(.24,1.93),(-.17,2.46)]
    ribs = []
    for x, factor in ((-22.25,.025),(-21.8,.16),(-21.1,.48),(-20.2,.82),(-19.,1.),
                      (19.,1.),(20.2,.82),(21.1,.48),(21.8,.16),(22.25,.025)):
        ribs.append([(LOUVER_X+x, FIELD_Y-.10 + (reach+.10)*factor, z+h) for reach,h in path])
    lip = mesh_object("Drawn louver with returned edge", ribs, material(PAINT))
    profile = [(-.42,2.02),(-.23,2.02),(-.23,2.27),(-1.35,3.29),(-1.53,3.15)]
    backing = mesh_object("Upper stand-off behind louver",
                          [[(LOUVER_X+x, FIELD_Y+dy, z+dz) for dy,dz in profile]
                           for x in (-20., 20.)], material(RUBBER))
    return joined([backing, lip], RUBBER)


def apertured_frame(label, finish, outer, holes, y, depth):
    mesh = bpy.data.meshes.new(label)
    ob = bpy.data.objects.new(label, mesh)
    bpy.context.collection.objects.link(ob)
    mesh.materials.append(material(finish))
    mesh.uv_layers.new(name="UVMap")
    mesh.uv_layers.new(name="SurfaceUV")
    skin = Skin(ob, (0, 2))
    skin.uv_matrix = [np.array(((.125,0.),(0.,.125),(0.,0.))) for _ in skin.layers]
    def ring(rect, inset, pos):
        cx, z, half, height, radius = rect
        return contour(skin, cx, z, half-inset, height-inset, radius-inset*.65, pos)
    previous = None
    for inset, at in ((.40, y),(.16,y-.08),(0.,y-.30),(0.,y-depth+.24),(.22,y-depth)):
        exterior = ring(outer, inset, at)
        openings = [ring(rect, -inset, at) for rect in holes]
        if previous is None or at == y-depth:
            skin.fill([exterior, *openings])
        if previous is not None:
            for a,b in zip(previous, [exterior,*openings]):
                skin.bridge(a,b,True)
        previous = [exterior,*openings]
    skin.finish()
    return ob


def verify(models):
    ray = (0,-1,0)
    for z, key in zip(LEVELS, [f"part_{n:05d}" for n in range(1336,1340)]):
        for x in (LOUVER_X-17., LOUVER_X, LOUVER_X+17.):
            through = (x,-180.,z-1.55)
            assert trace(models[DRY],through,ray) is None
            assert trace(models[key],through,ray) is None
            assert trace(models["part_00170"],through,ray) is None
            lip = trace(models[key],(x,-180.,z+.42),ray)
            assert lip and lip[1] > FIELD_Y+.65, (key,lip)
    for cx,key in ((-24.,WET),(-104.,DRY)):
        assert trace(models[key],(cx,-180.,75.5),ray) is None
    pan = trace(models[WET],(-24.,-180.,41.),ray)
    assert pan and abs(pan[1]-FIELD_Y)<.012
    for x in (-61.,-63.):
        centre = trace(models["part_00170"],(x,-180.,55.),ray)
        assert centre and abs(centre[1]+194.97)<.02
    return dict(openLouverCount=len(LEVELS),openingHeightCm=4.24,clearRaySamplesPerLouver=3,
                wetPressDepthMm=7.8,alignedFieldLowerEdgeZcm=24.9,
                retainedLatchBores=2,commonFrontFrame=True)


def export_meshes(folder, models, assets):
    for key,ob in models.items():
        row = assets[key]
        pivot = np.asarray(row["pivot"])*MIRROR
        for v in ob.data.vertices:
            v.co = (np.asarray(v.co)-pivot)/100
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=str(folder/(Path(row["asset"]).name+".fbx")),
            use_selection=True,object_types={"MESH"},axis_forward="-Y",axis_up="Z",
            apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(PREVIOUS/"K01-Galley-Unified-Worktop.blend"))
    bpy.context.preferences.filepaths.save_version = 0
    rows = {r["id"]:r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    actors = {r["actor"]:r for r in json.loads((LAB/"SourceData/runtime-bindings.json").read_bytes())["actors"]}
    original = json.loads((ROOT/"closed-detail/geometry.json").read_bytes())["assets"]
    models = {}
    for k in (DRY,WET,*[f"part_{n:05d}" for n in range(1336,1340)]):
        bpy.data.objects.remove(bpy.data.objects[k],do_unlink=True)
    shells = load_objects(LOCKERS/"K01-CabinetFronts-A.blend",[DRY,WET])
    for k in (DRY,WET):
        models[k] = door_skin(shells[k],k==DRY)
    for n,z in enumerate(LEVELS,1336):
        models[f"part_{n:05d}"] = formed_louver(z)
    # The continuous visible surround is one pierced sheet. The other stock
    # frame actor carries the inboard return around the sink door.
    doors = [(-101.5,55.,32.5,32.,2.1),(-24.,55.,30.,32.,2.1)]
    models["part_00170"] = apertured_frame("Common outer carcass",rows["part_00170"]["slots"][0],
                                            (-64.,55.,75.3,37.7,3.5), doors, -194.97,2.0)
    models["part_00168"] = apertured_frame("Sink door inner return",rows["part_00168"]["slots"][0],
                                            (-24.,55.,32.9,35.2,2.7),[doors[1]],-197.00,1.5)
    # The old rubber palm blocks now sit on the inside of the free edges as
    # quiet closing stops. Their retained meshes and material are still used.
    for key in ("part_00202","part_00203"):
        ob = bpy.data.objects[key]
        for v in ob.data.vertices:
            v.co.x += 9.4 if key=="part_00202" else 13.7
            v.co.y += 2.36
        models[key] = ob
    # The eight fasteners secure the common frame under the closed edges. With
    # the smooth pressed skins they should no longer float in front of the doors.
    for n in (*range(1385,1389),*range(1393,1397)):
        key = f"part_{n:05d}"
        x, _, old_z = rows[key]["origin"]
        models[key] = screw(x, -195.04, 22.1 if old_z < 55. else 87.9)
    measurements = verify(models)
    assets = {}
    for key,ob in models.items():
        row = rows[key]
        assert not actors[key]["mechanism"] and not actors[key]["collisionEnabled"],key
        ob.name = ob.data.name = key
        ob.data.calc_loop_triangles()
        mats = [s.material.name.split(".")[0] for s in ob.material_slots]
        for s,mat in zip(ob.material_slots,mats):
            s.material = material(mat)
        expected = original.get(key,{})
        assert mats == expected.get("slots",row["slots"]), (key,mats)
        assert len(ob.data.uv_layers)==2 and min(t.area for t in ob.data.loop_triangles)>1e-9, key
        xyz = np.array([v.co[:] for v in ob.data.vertices])*MIRROR-row["origin"]
        assets[key] = dict(asset="/Game/Wayfarer/Meshes/"+Path(row["fbx"]).stem+"_"+key,
                           sourceTriangles=expected.get("sourceTriangles",row["triangles"]),
                           triangles=len(ob.data.loop_triangles), slots=mats, uvChannels=2,
                           pivot=row["origin"],bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()])
    (OUT/"fbx").mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-Galley-Front-C.blend"))
    export_meshes(OUT/"fbx",models,assets)
    (OUT/"geometry.json").write_text(json.dumps(dict(assets=assets,formedFronts=measurements),
                                               indent=2),encoding="utf8")
    print("C fronts",measurements,flush=True)


if __name__ == "__main__":
    main()
