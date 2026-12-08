"""Two K-01 galley-only, right-edge bridge pulls and their pierced door skins."""
from pathlib import Path
import json
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from GalleyCounterDoors.doors_c import DRY, WET, LAB, LOCKERS, door_skin, export_meshes, load_objects, trace
from GalleyCounterDoors.louver_finish import OUT as BASE
from forms import MIRROR, STEEL, RUBBER, joined, material, mesh_object, ring_rect, rod

OUT = BASE.parent / "right-edge-pulls"
FACE = -192.15
HEIGHT = 63.0
PITCH = 16.4
GRIP = "mat_0233"
# Leaf, kitchen-specific fitting, free edge and previous latch centre in ship cm.
LEAVES = ((DRY, "part_01335", -67., -104.), (WET, "part_01334", 8., -24.))


def grip_body(x):
    # A bowed rectangular grip, softened along its long edges, returning towards
    # both mounting feet. Radius is measured outwards from the door surface.
    curves = (
        ([(.23,-8.20),(1.43,-8.20),(2.52,-8.10),(3.23,-7.55)], 6),
        ([(3.23,-7.55),(3.87,-7.05),(4.04,-6.43),(4.04,-5.60)], 7),
        ([(4.04,-5.60),(4.04,-4.35),(4.18,-1.90),(4.18,0.)], 8),
    )
    lower = []
    for segment,(points,count) in enumerate(curves):
        p = np.array(points)
        for t in np.linspace(0.,1.,count+1)[int(segment>0):]:
            u = 1.-t
            r,z = u**3*p[0]+3*u*u*t*p[1]+3*u*t*t*p[2]+t**3*p[3]
            d = u*u*(p[1]-p[0])+2*u*t*(p[2]-p[1])+t*t*(p[3]-p[2])
            dr,dz = d/np.linalg.norm(d)
            lower.append((r,z,dr,dz))
    path = lower + [(r,-z,-dr,dz) for r,z,dr,dz in reversed(lower[:-1])]
    rings = []
    for r,z,dr,dz in path:
        grip = max(0., min(1.,(5.6-abs(z))/.55))
        width = 1.04 + .19*grip + .14*(1.-min(1.,r/2.))**2
        thickness = .73+.08*grip
        rings.append([(x+across, FACE+r+cross*dz, HEIGHT+z-cross*dr)
                      for across,cross in ring_rect(0.,0.,width,thickness,.58,4)])
    ob = mesh_object("Returned pull with eased metal shoulders", rings, material(STEEL), True)
    ob.data.materials.append(material(GRIP))
    steps = len(rings[0])
    for i in range(len(path)-1):
        if abs((path[i][1]+path[i+1][1])*.5)<5.60:
            for f in ob.data.polygons[i*steps:(i+1)*steps]:
                f.material_index = 1
    return ob


def mounting_foot(x,z):
    def plate(name,finish,sections):
        rings = [[(u,FACE+d,v) for u,v in ring_rect(x,z,w,h,r,5)] for d,w,h,r in sections]
        return mesh_object(name,rings,material(finish),True)
    gasket = plate("Mounting gasket", RUBBER, [(-.035,1.43,1.72,.79),(.025,1.52,1.81,.84),
                                               (.13,1.52,1.81,.84),(.17,1.46,1.75,.80)])
    foot = plate("Tapered cast foot", STEEL, [(.13,1.46,1.74,.80),(.18,1.48,1.76,.83),
                                              (.28,1.39,1.68,.80),(.43,1.17,1.49,.73)])
    stud = rod("Concealed stud",[(x,FACE-.44,z),(x,FACE+.26,z)],.235,material(STEEL),16)
    return (foot,gasket,stud)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BASE/"K01-Galley-Front-C.blend"))
    bpy.context.preferences.filepaths.save_version = 0
    released = json.loads((LOCKERS/"geometry.json").read_bytes())["assets"]
    bindings = json.loads((LAB/"SourceData/runtime-bindings.json").read_bytes())["actors"]
    flags = {entry["actor"]:entry for entry in bindings}
    for leaf,key,_,_ in LEAVES:
        for name in (leaf,key):
            old = bpy.data.objects.get(name)
            if old:
                bpy.data.objects.remove(old,do_unlink=True)
    shells = load_objects(LOCKERS/"K01-CabinetFronts-A.blend", [DRY,WET])
    models, assets, measured = {}, {}, {}
    for leaf,key,right,old_x in LEAVES:
        x = right-4.5
        bores = [(x,HEIGHT-PITCH/2),(x,HEIGHT+PITCH/2)]
        door = door_skin(shells[leaf],leaf==DRY,stud_centres=bores)
        body = grip_body(x)
        pull = joined([body,*mounting_foot(*bores[0]),*mounting_foot(*bores[1])],STEEL)
        pull.name = pull.data.name = key
        models[leaf],models[key] = door,pull

        for dx in (-7.,0.,7.):
            for z in (70.5,75.5,80.5):
                hit = trace(door,(old_x+dx,-175.,z),(0,-1,0))
                assert hit and abs(hit[1]-FACE)<.006,(leaf,dx,z,hit)
        for bx,bz in bores:
            assert trace(door,(bx,-175.,bz),(0,-1,0)) is None
            rim = trace(door,(bx+.41,-175.,bz),(0,-1,0))
            assert rim and abs(rim[1]-FACE)<.006
            assert trace(pull,(bx,FACE-.65,bz),(0,1,0))
        gaps = []
        for z in (HEIGHT-5.,HEIGHT,HEIGHT+5.):
            inner = trace(pull,(x,FACE+.02,z),(0,1,0))
            assert inner
            gaps.append(inner[1]-FACE)
            assert trace(pull,(x+3.,FACE+2.,z),(-1,0,0)) is None
        assert min(gaps)>3.0
        outer = max(-v.co.y for v in pull.data.vertices)
        counter = max(-v.co.y for v in bpy.data.objects["part_00164"].data.vertices)
        assert counter>outer
        measured[leaf] = dict(handleActor=key,centreXcm=x,centreZcm=HEIGHT,freeEdgeXcm=right,
                              insetFromRightEdgeCm=right-x,mountPitchCm=PITCH,
                              fingerGapCm=[round(v,2) for v in gaps],projectionCm=round(outer-FACE,2),
                              behindCounterEdgeCm=round(counter-outer,2),formerOpeningSolid=True)

    for key,ob in models.items():
        stock = released[key]
        mats = [s.material.name.split(".")[0] for s in ob.material_slots]
        assert mats==stock["slots"], (key,mats,stock["slots"])
        assert not flags[key]["mechanism"] and not flags[key]["collisionEnabled"]
        for slot,name in zip(ob.material_slots,mats):
            slot.material = material(name)
        ob.data.calc_loop_triangles()
        assert min(t.area for t in ob.data.loop_triangles)>1e-8
        assert len(ob.data.uv_layers)==2
        xyz = np.asarray([v.co[:] for v in ob.data.vertices])*MIRROR-stock["pivot"]
        assets[key] = dict(asset=stock["asset"],pivot=stock["pivot"],slots=mats,
                           sourceSlots=stock["slots"],sourceTriangles=stock["triangles"],
                           triangles=len(ob.data.loop_triangles),uvChannels=2,
                           bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()])
    (OUT/"fbx").mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-Galley-Right-Pulls.blend"))
    export_meshes(OUT/"fbx",models,assets)
    (OUT/"geometry.json").write_text(json.dumps(dict(assets=assets,measurements=measured),indent=2),encoding="utf8")
    print("Kitchen-only bridge pulls",measured,flush=True)


if __name__=="__main__":
    main()
