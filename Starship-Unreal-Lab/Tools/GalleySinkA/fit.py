"""Fit the fixed tap to the aisle sightline and seat a pressed basin on the actual four counter sections."""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model as original
from model import LAB, MIRROR, STEEL, material, ring_rect, solid, triangles_of, cast_down

BASE=original.OUT
OUT=BASE/"fit-r2"
CENTRE=np.array((-30.,-250.))


def rounded(radians,cx,cy,hx,hy,corner,z):
    points=[]
    for a in radians:
        x,y=math.cos(a),math.sin(a)
        direction=np.abs([x,y])
        distance=min(hx/max(direction[0],1e-12),hy/max(direction[1],1e-12))
        corner_centre=np.array((hx-corner,hy-corner))
        if np.all(direction*distance>corner_centre):
            dot=direction@corner_centre
            distance=dot+math.sqrt(max(0.,corner**2-float(corner_centre@corner_centre)+dot**2))
        points.append([cx+distance*x,cy+distance*y,z])
    return np.array(points)


def pressed_basin():
    # The released right tile starts at X -1.9 at worktop height; the front tile starts at Y -216.35.
    # Form one landing flange around those real edges. The lower bowl fits the existing case pocket.
    a=sorted([v%(2*math.pi) for v in list(np.linspace(0,2*math.pi,48,endpoint=False))+
              [math.atan2(y,x) for w,h,r in [(27.05,35.45,5.0),(20.2,29.4,6.8),(12,20,6.)]
               for x,y in ring_rect(0,0,w,h,r,8)]])
    angles=[a[0]]
    for angle in a[1:]:
        if angle-angles[-1]>.004:
            angles.append(angle)
    if 2*math.pi-angles[-1]+angles[0]<.004:
        angles.pop()
    profile=[
        (-26.25,-248.45,26.77,35.10,4.80,107.83),
        (-26.25,-248.45,27.02,35.37,4.97,107.99),
        (-26.25,-248.45,27.05,35.45,5.00,108.17),
        (-26.25,-248.45,26.94,35.34,4.96,108.32),
        (-26.25,-248.45,26.54,34.94,4.85,108.39),
        (-27.65,-249.15,20.72,30.00,7.10,108.39),
        (-27.65,-249.15,20.42,29.70,6.96,108.32),
        (-27.65,-249.15,20.20,29.48,6.84,108.12),
        (-27.71,-249.20,19.92,29.22,6.78,107.72),
        (-28.05,-249.42,18.86,27.98,6.62,106.10),
        (-29.49,-249.86,15.73,24.01,6.08,100.0),
        (-29.90,-249.96,12.68,20.34,6.04,91.15),
        (-30.00,-250.00,12.12,19.83,5.92,90.32),
        (-30.00,-250.00,11.55,19.26,5.68,89.87),
        (-30.00,-250.00,10.94,18.65,5.35,89.70),
    ]
    rings=[rounded(angles,*p) for p in profile]
    def circle(radius,z):
        return np.array([[CENTRE[0]+radius*math.cos(a),CENTRE[1]+radius*math.sin(a),z] for a in angles])
    rings+= [circle(4.03,89.51),circle(3.24,89.50),circle(3.24,88.15),circle(3.48,88.15),
             circle(3.48,89.24),circle(4.03,89.27)]
    # The underside follows the deep-drawn bowl; return the lip under the back of the flange.
    for i in range(len(profile)-1,6,-1):
        cx,cy,hx,hy,r,z=profile[i]
        rings.append(rounded(angles,cx,cy,hx+.15,hy+.15,r,z-.24))
    rings.append(rounded(angles,-26.25,-248.45,26.56,34.89,4.74,107.83))
    m=len(angles);k=len(rings)
    faces=[(j*m+i,j*m+(i+1)%m,((j+1)%k)*m+(i+1)%m,((j+1)%k)*m+i)
           for j in range(k) for i in range(m)]
    return solid("Seated rolled basin",np.array(rings).reshape(-1,3)*MIRROR,faces,material(STEEL),True)


def connected_groups(mesh):
    links=[set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a,b=edge.vertices
        links[a].add(b);links[b].add(a)
    unseen=set(range(len(links)))
    while unseen:
        first=unseen.pop(); group=[first]
        for v in group:
            more=unseen.intersection(links[v])
            unseen.difference_update(more)
            group.extend(more)
        yield group


def aim_tap(ob,control):
    old=np.array((-30.,-290.))
    new=old+np.array((8.,0.))
    heading=np.array((-.48,math.sqrt(1-.48**2)))
    delta=math.atan2(*heading[::-1])-math.atan2(*original.DIRECTION[::-1])
    rotation=np.array(((math.cos(delta),-math.sin(delta)),(math.sin(delta),math.cos(delta))))
    for group in connected_groups(ob.data):
        ztop=max(ob.data.vertices[i].co.z for i in group)
        for i in group:
            v=ob.data.vertices[i]
            p=np.asarray(v.co)*MIRROR
            if ztop>125:
                p[:2]=new+rotation@(p[:2]-old)
            elif ztop<109.20:
                # Both inlet and new riser land on the same small plate.
                p[0]=-25.1+(p[0]+29.1)*1.16
            else:
                p[0]+=8.
            v.co=p*MIRROR
    for v in control.data.vertices:
        v.co.x+=8.
    ob.data.update()
    control.data.update()
    return new+35.1*heading


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BASE/"K01-Galley-Fixed-Tap-A.blend"))
    bpy.context.preferences.filepaths.save_version=0
    (OUT/"fbx").mkdir(parents=True,exist_ok=True)
    old=bpy.data.objects["part_00167"]
    oldmesh=old.data
    bpy.data.objects.remove(old,do_unlink=True)
    if oldmesh.users==0:
        bpy.data.meshes.remove(oldmesh)
    basin=pressed_basin()
    basin.name=basin.data.name="part_00167"
    tap=bpy.data.objects["part_01332"];control=bpy.data.objects["part_01333"]
    jet=aim_tap(tap,control)
    bvh=BVHTree.FromPolygons(*triangles_of(basin),all_triangles=True)
    # Every tested point of the two former rim-to-counter gaps must meet the top of the stainless landing flange.
    probes=[(x,y) for x in np.linspace(-49.6,-1.9,99) for y in (-217.8,-217.15,-216.4)]
    probes.extend((x,y) for y in np.linspace(-279.5,-218,124) for x in (-6.8,-4.5,-2.0))
    seam=[cast_down(bvh,xy,109.) for xy in probes]
    assert all(z is not None and z>=107.75 for z in seam),[(pt,z) for pt,z in zip(probes,seam) if z is None or z<107.75][:4]
    floor=cast_down(bvh,jet,129.)
    assert 89.5<=floor<=90.
    assert cast_down(bvh,CENTRE,101.) is None
    base=json.loads((BASE/"geometry.json").read_bytes())
    checks=dict(base["clearance"],outletShipCm=[*jet.tolist(),130.1],jetHitsBowlFloorCm=floor,
                originalFeedShipCm=[-30,-290,108],riserShipCm=[-22,-290,108],rimSamples=len(seam),
                minimumLandingHeightCm=min(seam),rimHighestCm=108.39,rimToOutletCm=21.71)
    checks.pop("stockBasinFacesRetained")
    info={}
    for ob in (basin,tap,control):
        part=ob.name
        v,t=triangles_of(ob)
        assert min(tri.area for tri in ob.data.loop_triangles)>1e-8
        row=dict(base["assets"][part]); xyz=np.array([list(p) for p in v])*MIRROR-row["pivot"]
        row.update(triangles=len(t),slots=[m.name for m in ob.data.materials],bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()])
        assert len(ob.data.uv_layers)==2
        info[part]=row
    (OUT/"geometry.json").write_text(json.dumps(dict(assets=info,clearance=checks,reused=["part_00162","part_01331"]),indent=2),encoding="utf8")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-Galley-Fixed-Tap-A.blend"))
    for ob in (basin,tap,control):
        row=info[ob.name]
        for v in ob.data.vertices:
            v.co=(np.asarray(v.co)-np.asarray(row["pivot"])*MIRROR)/100
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True);bpy.context.view_layer.objects.active=ob
        bpy.ops.export_scene.fbx(filepath=str(OUT/"fbx"/(Path(row["asset"]).name+".fbx")),use_selection=True,
            object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
    print("Fixed A seating",checks,flush=True)


if __name__=="__main__":
    main()
