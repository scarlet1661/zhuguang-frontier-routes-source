"""Check the rendered open doorway and the walking capsule on the real seat-use approach."""
from collections import Counter
import sys
from pathlib import Path
import json
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stock_parts import EVIDENCE, LAB, SOURCE, emit

RADIUS, HALF_HEIGHT = 32., 89.
FOOT_Z = 3.  # Seated fixture entry uses the actual 92 cm centre and the 89 cm stock half-height.
START, STOP = 380, 590  # cm, centreline follows open FlightPressureDoor into the seat-use position.
SPACING = 2.
STILE = "Meeting stile | twin-lip compressible seal"
DOOR = {"part_01075", "part_01078", "part_01079", "part_01081", "part_01084", "part_01085"}


def inside_corridor(corners):
    lo = [min(p[k] for p in corners) for k in range(3)]
    hi = [max(p[k] for p in corners) for k in range(3)]
    return (lo[0] < STOP+80 and hi[0] > START-80 and hi[1] >= -90
            and lo[1] <= 90 and hi[2] > FOOT_Z and lo[2] < FOOT_Z+HALF_HEIGHT*2+32)


def main():
    geo = json.loads((SOURCE / "import-manifest.json").read_bytes())
    inp = {r["id"]:r["sourcePath"] for r in geo["parts"]}
    motion = json.loads((SOURCE/"runtime-bindings.json").read_bytes())["motion"]["doors"]
    door = next(d for d in motion if d["id"]=="n01100")
    assert door["halfWidth"]==.9
    # WayfarerMechanisms::Apply animates each leaf from +/-Half/2 to
    # +/-(Half/2 + Half + .05), with source metres converted to cm.
    open_travel = round((door["halfWidth"]+.05)*100, 6)
    deps = bpy.context.evaluated_depsgraph_get()
    vs=[]; faces=[]; ids=[]
    scene=bpy.context.scene
    for ob in scene.objects:
        if ob.type not in {"MESH","FONT","CURVE","SURFACE"} or ob.hide_render or not ob.visible_camera:
            continue
        if any(c.name.startswith("Photographic stage") for c in ob.users_collection):
            continue
        if not inside_corridor([ob.matrix_world@Vector(q) for q in ob.bound_box]):
            continue
        ev = ob.evaluated_get(deps)
        mesh = ev.to_mesh()
        try:
            points = [ev.matrix_world@v.co for v in mesh.vertices]
            stock = ob.get("source_part","")
            if ob.name==STILE:
                # Static version would run through capsule. Preserve seam on moving stock leaf only.
                continue
            if stock in DOOR:
                side = 1 if "Node_1101" in inp[stock] else -1
                points = [p + Vector((0,open_travel*side,0)) for p in points]
            offset=len(vs);vs.extend(points)
            mesh.calc_loop_triangles()
            for tri in mesh.loop_triangles:
                ix=tri.vertices
                if max(points[k].z for k in ix)<=FOOT_Z:
                    continue  # walking surface, below the feet
                faces.append(tuple(offset+i for i in ix))
                ids.append(ob.name)
        finally:
            ev.to_mesh_clear()
    tree=BVHTree.FromPolygons(vs,faces,all_triangles=True)
    minimum=10000.; witness={}; touched=Counter()
    for x in range(START, STOP+1, int(SPACING)):
        for z in range(int(FOOT_Z+RADIUS),int(FOOT_Z+2*HALF_HEIGHT-RADIUS)+1,int(SPACING)):
            centre=Vector((x,0,z))
            hit,_,i,dist=tree.find_nearest(centre)
            if i is None:continue
            gap=dist-RADIUS
            if gap<minimum:
                minimum=gap
                witness={"axisPoint":list(centre),"closestSurfacePoint":list(hit),"object":ids[i]}
            if gap<0:touched[ids[i]]+=1
    # Distance to a fixed mesh is 1-Lipschitz. Every point of the swept axis
    # rectangle is within a half cell diagonal of a sample, including both ends.
    low=minimum-2**.5*SPACING/2
    rawcolliders=[]
    blocking={r["actor"] for r in json.loads((SOURCE/"runtime-bindings.json").read_bytes())["actors"] if r["blocksPawn"]}
    for r in geo["colliders"]:
        a,b=r["boundsMin"],r["boundsMax"]
        if r["id"] not in blocking or b[2] <= FOOT_Z or a[2] >= FOOT_Z+2*HALF_HEIGHT:
            continue
        if a[0] > STOP+RADIUS or b[0] < START-RADIUS:
            continue
        if "/FlightPressureDoor/" in r["sourcePath"]:
            # Authoring FBX is baked at midpoint for both 90 cm wide closed leaves.
            delta=(45+open_travel) * (-1 if "/Node_1101/" in r["sourcePath"] else 1)
        else:
            delta=0
        if a[1]+delta < RADIUS and b[1]+delta > -RADIUS:
            rawcolliders.append(r)
    sys.path.insert(0,str(Path(bpy.utils.resource_path("LOCAL"))/"scripts/addons_core/io_scene_fbx"))
    import fbx2json
    narrow=[]
    for batch in sorted({r["fbx"] for r in rawcolliders}):
        fbx,_=fbx2json.parse(str(SOURCE/"FBX"/batch),use_namedtuple=True)
        objects=next(e for e in fbx.elems if e.id==b"Objects")
        for r in rawcolliders:
            if r["fbx"]!=batch:continue
            geom=next(e for e in objects.elems if e.id==b"Geometry" and e.props[1].split(b"\0")[0].decode()==r["id"])
            v=np.asarray(next(e for e in geom.elems if e.id==b"Vertices").props[0]).reshape(-1,3)*100
            v+=np.asarray(r["origin"])*(1,-1,1)
            raw=np.asarray(next(e for e in geom.elems if e.id==b"PolygonVertexIndex").props[0])
            idx=np.where(raw<0,-1-raw,raw).reshape(-1,3)
            collider=BVHTree.FromPolygons(v.tolist(),idx.tolist(),all_triangles=True)
            distance=min(collider.find_nearest(Vector((x,0,z)))[3] for x in range(START,STOP+1,int(SPACING))
                         for z in range(int(FOOT_Z+RADIUS),int(FOOT_Z+2*HALF_HEIGHT-RADIUS)+1,int(SPACING)))
            narrow.append({"id":r["id"],"testedTriangles":len(idx),"continuousClearanceLowerBoundCm":round(distance-RADIUS-SPACING*2**.5/2,3)})
    result={"shipCentimetres":True,"approach":[[START,0,FOOT_Z],[STOP,0,FOOT_Z]],
        "realCapsule":{"radius":RADIUS,"halfHeight":HALF_HEIGHT},"doorFullyOpenTravelPerLeaf":open_travel,
        "motionStockParts":sorted(DOOR),"staticStileExcluded":STILE,"samplePitchCm":SPACING,
        "minimumSampleClearanceCm":round(minimum,3),"continuousLowerBoundCm":round(low,3),
        "closest":witness,"negativeSamples":dict(touched),"potentialWorldBlockingColliders":narrow,
        "note":"Floor/contact surfaces at or below the foot plane omitted. Native blocking collider broadphase against the swept capsule's box, then triangle nearest distances for hits. Also verify entry and exit in an ordinary client."}
    emit("entry-clearance.json",result)
    print(result)


main()
