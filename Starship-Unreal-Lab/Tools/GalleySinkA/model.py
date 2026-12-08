"""K-01 fixed basin spout, side control and the actual drain, in ship centimetres."""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = LAB / "Automation/Evidence/K01GalleySinkStudy/fixed-a"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(LAB/"Tools/GalleyDrinkStudy/detail"))
from forms import STEEL, RUBBER, MIRROR, circle, material, mesh_object, joined, ring_rect, solid, rod, orientable_block, radial_frame
from stock_cut import open_sheet, triangulate, inside_convex

UP=np.array((0.,0.,1.))
BASE=np.array((-30.,-290.))
DIRECTION=np.array((-.255, math.sqrt(1-.255**2)))
ACROSS=np.array((-DIRECTION[1],DIRECTION[0],0.))
DIR3=np.array([*DIRECTION,0.])


def rect_ring(center, half, corner, z):
    return [(x,y,z) for x,y in ring_rect(*center,*half,corner,8)]


def turned_ring(name,center,profile,finish,n=40):
    rings=[circle(center,r,z,n) for r,z in profile]
    verts=np.array(rings).reshape(-1,3)*MIRROR
    faces=[(j*n+i, j*n+(i+1)%n, ((j+1)%len(rings))*n+(i+1)%n, ((j+1)%len(rings))*n+i)
           for j in range(len(rings)) for i in range(n)]
    return solid(name,verts,faces,material(finish),True)


def disc(name,center,profile,finish):
    return mesh_object(name,[circle(center,r,z,40) for r,z in profile],material(finish),True)


def tap():
    plate_center=BASE+(.9,0)
    foot=mesh_object("Grounded deck flange",[rect_ring(plate_center,(x,y),r,z) for z,x,y,r in [
        (108.10,8.15,4.8,3.4),(108.20,8.4,5.0,3.56),(108.79,8.4,5.0,3.56),
        (109.12,8.14,4.78,3.4)]],material(STEEL))
    gasket=mesh_object("Flange gasket",[rect_ring(plate_center,(8.02,4.76),3.3,z) for z in (107.96,108.17)],material(RUBBER))
    casting=disc("Cast valve body",BASE,[(3.85,109.04),(4.02,109.27),(4.03,111.15),
        (3.9,111.61),(3.85,115.85),(3.56,117.05),(2.54,117.45)],STEEL)
    gland=turned_ring("Spindle nut",BASE,[(2.67,117.29),(2.84,117.51),(2.84,118.13),
        (2.59,118.38),(1.99,118.38),(1.99,117.29)],STEEL)
    seal=turned_ring("Pipe packing",BASE,[(2.23,118.28),(2.28,118.39),(2.24,118.56),
        (1.97,118.56),(1.97,118.28)],RUBBER)

    # Each bend is tangent to both straight sections. The outlet points vertically into the bowl.
    stations=[(0.,117.7,0.),(0.,132.3,0.)]
    for t in np.linspace(0.,math.pi/2,19)[1:]:
        stations.append((7.2*(1-math.cos(t)),132.3+7.2*math.sin(t),t))
    stations.append((30.3,139.5,math.pi/2))
    for t in np.linspace(0.,math.pi/2,17)[1:]:
        stations.append((30.3+4.8*math.sin(t),139.5-4.8*(1-math.cos(t)),math.pi/2+t))
    stations.append((35.1,132.0,math.pi))
    rings=[]
    for reach,z,t in stations:
        center=np.array([*(BASE+reach*DIRECTION),z])
        tangent=DIR3*math.sin(t)+UP*math.cos(t)
        side=np.cross(tangent,ACROSS)
        rings.append([center+2.08*(math.cos(a)*ACROSS+math.sin(a)*side)
                      for a in np.linspace(0,math.tau,36,endpoint=False)])
    pipe=mesh_object("Continuous satin bend",rings,material(STEEL),True,False)
    outlet=BASE+35.1*DIRECTION
    nose=turned_ring("Aerator rolled lip",outlet,[(2.06,133.06),(2.24,132.93),(2.26,130.3),
        (2.11,130.10),(1.79,130.10),(1.66,130.36),(1.66,132.30),(2.06,132.35)],STEEL)
    insert=perforated("Recessed nozzle face",outlet,1.76,131.34,.16,
                      [(0.,0.,.15)]+polar_holes(6,.56,.14)+polar_holes(10,1.14,.14),RUBBER)
    return joined([foot,gasket,casting,gland,seal,pipe,nose,insert],STEEL),outlet


def side_control():
    # The stock dummy stands by the left beverage faucet; its visual actor now carries this side lever.
    spindle=rod("Side spindle",[(-26.45,-290,114),(-24.75,-290,114),(-24.16,-290,114)],
                [1.63,1.63,1.38],material(STEEL),32)
    packing=rod("Side spindle gasket",[(-26.52,-290,114),(-26.15,-290,114)],1.8,material(RUBBER),32)
    axis=radial_frame(0.)
    neck=orientable_block("Lever tang",np.array((-24.75,-290.)),axis,0,3.20,1.72,113.1,114.95,STEEL,.45)
    tip=orientable_block("Rounded thumb paddle",np.array((-23.25,-290.)),axis,0,6.7,3.45,112.86,115.10,RUBBER,.89)
    return joined([spindle,packing,neck,tip],STEEL)


def polar_holes(n,r,hole):
    return [(r*math.cos(a),r*math.sin(a),hole) for a in np.linspace(0,math.tau,n,endpoint=False)]


def perforated(name,center,radius,z,depth,holes,finish):
    outer=np.array(circle(center,radius,z,48))[:,:2]
    loops=[outer]+[np.array(circle(center+(dx,dy),r,z,12))[:,:2] for dx,dy,r in holes]
    points=[]; indices=[]
    for ring in loops:
        indices.append(list(range(len(points),len(points)+len(ring))))
        points.extend(ring.tolist())
    coords,tris=triangulate(points,indices)
    n=len(coords)
    vertices=np.array([[x,y,zz] for zz in (z,z-depth) for x,y in coords])*MIRROR
    faces=[]; edges={}
    for ids in tris:
        ids=list(ids)
        if any(inside_convex(coords[ids].mean(0),p) for p in loops[1:]):
            continue
        faces.extend([ids,[n+i for i in reversed(ids)]])
        for a,b in zip(ids,ids[1:]+ids[:1]):
            edge=tuple(sorted((a,b)))
            edges[edge]=edges.get(edge,0)+1
    faces.extend((a,b,b+n,a+n) for (a,b),count in edges.items() if count==1)
    return solid(name,vertices,faces,material(finish))


def strainer():
    c=np.array((-30.,-250.))
    seat=turned_ring("Drain throat",c,[(3.27,89.36),(3.36,89.68),(3.10,89.83),
        (2.88,89.77),(2.82,89.42),(1.24,87.72),(1.03,85.8),(.82,85.8),
        (1.0,88.04),(2.99,89.52)],RUBBER)
    lip=turned_ring("Pressed drain flange",c,[(3.35,89.43),(3.8,89.49),(3.85,89.72),
        (3.73,89.90),(3.15,89.90),(2.99,89.75),(2.96,89.54)],STEEL)
    grid=perforated("Removable strainer",c,3.04,89.64,.16,[(0.,0.,.38)]
                    +polar_holes(6,1.14,.34)+polar_holes(10,2.30,.38),STEEL)
    return joined([seat,lip,grid],RUBBER)


def triangles_of(ob):
    m=ob.data
    m.calc_loop_triangles()
    return [v.co for v in m.vertices],[f.vertices[:] for f in m.loop_triangles]


def cast_down(bvh,xy,z):
    pos,_,_,_=bvh.ray_cast(Vector((xy[0],-xy[1],z)),Vector((0,0,-1)))
    return None if pos is None else round(pos.z,3)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    (OUT/"fbx").mkdir(parents=True,exist_ok=True)
    rows={r["id"]:r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    actors={r["actor"]:r for r in json.loads((LAB/"SourceData/runtime-bindings.json").read_bytes())["actors"]}
    corpus,ncase=open_sheet(LAB,rows["part_00162"],100.,ring_rect(-30,-250,17.6,26.5,4.7,7),17.0)
    basin,nwash=open_sheet(LAB,rows["part_00167"],89.5,[p[:2] for p in circle((-30,-250),3.24,89.5,48)],1.45)
    spout,outlet=tap()
    parts={162:corpus,167:basin,1331:strainer(),1332:spout,1333:side_control()}
    trees={n:BVHTree.FromPolygons(*triangles_of(ob),all_triangles=True) for n,ob in parts.items()}
    assert cast_down(trees[162],(-30.,-250.),108.)==83.
    assert cast_down(trees[167],(-30.,-250.),101.) is None
    assert cast_down(trees[1331],(-30.,-250.),100.) is None
    assert cast_down(trees[167],outlet,129.)==89.5
    body_top=max(v.co.z for v in spout.data.vertices)
    clearance={"oldCarcassTopCm":100,"oldDrainTopCm":90.4,"stockCarcassObscuredDrainByCm":9.6,
               "stockCarcassFacesRetained":ncase,"stockBasinFacesRetained":nwash,
               "basinLipCm":108,"basinFloorCm":89.5,"pocketBottomCm":83,"drainHoles":17,
               "outletShipCm":[*outlet.tolist(),130.1],"jetHitsBowlFloorCm":89.5,
               "rimToOutletCm":22.1,"cabinetUndersideCm":155,
               "overheadClearCm":round(155-body_top,2)}
    assets={}
    for n,ob in parts.items():
        part=f"part_{n:05d}"
        row=rows[part]
        ob.name=ob.data.name=part
        verts,faces=triangles_of(ob)
        ob.data.calc_loop_triangles()
        assert all(f.area>1e-8 for f in ob.data.loop_triangles),(part,"degenerate")
        assert len(ob.data.uv_layers)==2 and not actors[part]["collisionEnabled"] and not actors[part]["mechanism"]
        slots=[m.name for m in ob.data.materials]
        assert slots[0]==row["slots"][0] and len(slots)==len(set(slots))
        xyz=np.array([tuple(v) for v in verts])*MIRROR-row["origin"]
        assets[part]=dict(asset="/Game/Wayfarer/Meshes/"+Path(row["fbx"]).stem+"_"+part,
                          sourceTriangles=row["triangles"],triangles=len(faces),slots=slots,
                          uvChannels=2,pivot=row["origin"],bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()])
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-Galley-Fixed-Tap-A.blend"))
    (OUT/"geometry.json").write_text(json.dumps(dict(assets=assets,clearance=clearance),indent=2),encoding="utf8")
    for n,ob in parts.items():
        a=assets[f"part_{n:05d}"]
        shift=np.asarray(a["pivot"])*MIRROR
        for v in ob.data.vertices:
            v.co=(np.asarray(v.co)-shift)/100
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True);bpy.context.view_layer.objects.active=ob
        bpy.ops.export_scene.fbx(filepath=str(OUT/"fbx"/(Path(a["asset"]).name+".fbx")),use_selection=True,
                object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
                apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
    print("Fixed A",clearance,flush=True)


if __name__=="__main__":
    main()
