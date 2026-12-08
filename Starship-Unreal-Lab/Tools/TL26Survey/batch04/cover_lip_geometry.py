"""Check the two reopened native parts against G1b render buffers in the ship frame."""
import math
import sys

import numpy as np

from cover_lips import ART, BASE, HERE, OUT, PACKS, UP, read, write
from reveal_sight import nearest, ray_field, unit
sys.path.insert(0, str(HERE.parent/"batch02"))
import surfaces
from measure import transform
from plan import about


def native_triangles(buf):
    return np.ascontiguousarray(np.asarray(buf["points"],float)[np.asarray(buf["indices"]).reshape(-1,3)])


def directions(camera, xy, height):
    xy = np.asarray(xy, dtype=float)
    width = height*16//9
    eye = np.asarray(camera["eye"],float)
    front = unit(np.asarray(camera["target"],float)-eye)
    right = unit(np.cross([0.,0.,1.],front))
    up = np.cross(front,right)
    f = width/(2*math.tan(math.radians(camera["fov"])/2))
    forward = front + np.outer((xy[:,0]+.5-width/2)/f,right) + np.outer((height/2-.5-xy[:,1])/f,up)
    return eye, forward/np.linalg.norm(forward,axis=1)[:,None]


def through_selected_pixels(eye, rays, triangles):
    # Nearest front or back face on the new fixed return, for the originally open pixel centres.
    blocked = np.zeros(len(rays),bool)
    for a,b,c in triangles:
        e1,e2 = b-a,c-a
        pv = np.cross(rays,e2)
        det = pv@e1
        inv = np.divide(1.,det,out=np.zeros_like(det),where=np.abs(det)>1.e-10)
        s = eye-a
        u = (pv@s)*inv
        q = np.cross(s,e1)
        v = (rays@q)*inv
        depth = (e2@q)*inv
        blocked |= (np.abs(det)>1.e-10)&(u>=0)&(v>=0)&(u+v<=1)&(depth>.01)
    return int((~blocked).sum())


def sweep(door, lips):
    m = next(q for q in read(BASE/"after/mechanisms.json")["mechanisms"] if q["id"]=="boarding_ramp")
    assert m["extendCm"]==107.5 and len(door)==840
    pivot = np.asarray(m["pivotUECm"])
    axis = unit(np.array(m["axisUE"],float))
    step=.125
    angles = np.r_[np.arange(0.,abs(m["angleDeg"]),step),abs(m["angleDeg"])]
    radius = np.linalg.norm(np.cross(door.reshape(-1,3)-pivot,axis),axis=1).max()
    motion_to_nearest_pose = 2*radius*math.sin(math.radians(step)/4)
    closest={name:(float("inf"),0.) for name in lips}
    counts={name:0 for name in lips}
    for angle in angles:
        moving = np.ascontiguousarray(transform(door,about(pivot,axis,np.copysign(angle,m["angleDeg"]))))
        for name,mesh in lips.items():
            d = float(surfaces.distance(moving,mesh)[0])
            if d<closest[name][0]:
                closest[name] = (d,float(angle))
            counts[name] += int(d<1.e-6)
    return {name:dict(upperTriangles=len(door),angleEndDeg=float(angles[-1]),stepDeg=step,poses=len(angles),
          intersectingPoses=counts[name],nearestCm=d,angleAtNearestDeg=a,
          continuousLowerBoundCm=float(d-motion_to_nearest_pose)) for name,(d,a) in closest.items()}


def fixed_crossings(edges_from, faces):
    # Count strict edge-through-face events in one direction, excluding touching at an edge end.
    a,b,c = faces.transpose(1,0,2)
    e1,e2=b-a,c-a
    counts = np.zeros(len(faces),int)
    eps=1.e-7
    for tri in edges_from:
        for start,end in zip(tri,np.roll(tri,-1,axis=0)):
            direct=end-start
            pv=np.cross(direct,e2)
            det=np.einsum("ij,ij->i",e1,pv)
            inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>eps)
            s=start-a
            u=np.einsum("ij,ij->i",s,pv)*inv
            q=np.cross(s,e1)
            v=(q@direct)*inv
            t=np.einsum("ij,ij->i",e2,q)*inv
            counts+=((abs(det)>eps)&(u>eps)&(v>eps)&(u+v<1-eps)&(t>eps)&(t<1-eps)).astype(int)
    return counts


def mounting(scene,hull_labels,lip):
    groups={}
    lo,hi=lip.min((0,1))-.01,lip.max((0,1))+.01
    for part,mesh in scene.items():
        if part in (UP,UP+"Lower") or np.shares_memory(mesh,lip):
            continue
        near=((mesh.max(1)>=lo)&(mesh.min(1)<=hi)).all(1)
        if not near.any():
            continue
        labels=hull_labels[near] if part=="SM_TL26_Hull_Crew" else np.full(near.sum(),part)
        for label in np.unique(labels):
            fixed=mesh[near][labels==label]
            crossings=int(fixed_crossings(lip,fixed).sum()+fixed_crossings(fixed,lip).sum())
            if crossings:
                groups[part+"/"+str(label)]=crossings
    return groups


def run():
    selection=read(OUT/"selection.json")["after"]
    base={k:native_triangles(v) for k,v in read(BASE/"after/native-geometry.json").items()}
    lips={}
    full=dict(base)
    for name in PACKS:
        part="SM_TL26_Boarding"+name+"Lip"
        spec=selection[part]
        child=OUT/name.lower()
        delta,=read(child/"native-delta.json").values()
        native=read(child/"native-reopen.json")
        assert native==read(child/"native-import.json") and native[spec["asset"]]["simpleCollision"]==0
        mount=read(child/"package-receipt.json")["mount"]
        assert np.max(abs(np.asarray(native[spec["asset"]]["bounds"])-mount["boundsUECm"]))<.005
        lips[name]=full[part]=native_triangles(delta)
    swept=sweep(base[UP],lips)
    surfaces.OUT=OUT/"sill"
    surfaces.G3=ART/PACKS["Sill"][0]
    _,lab=surfaces.native_meshes({"SM_TL26_Hull_Crew"})
    hits={name:mounting(full,lab["SM_TL26_Hull_Crew"],mesh) for name,mesh in lips.items()}
    photos=read(BASE/"originals.json")
    st=read(BASE/"standing/originals.json")
    pixelchecks=read(BASE/"review/sill-rays.json")
    headpack=ART/("handoff-"+PACKS["Head"][0].removeprefix("candidate-")+".json")
    headchecks=read(headpack)["sight"]["reviewRays"]
    fields=[]
    for scene in (base,full):
        names=np.concatenate([np.full(len(tri),name,dtype=object) for name,tri in scene.items()])
        fields.append((ray_field(np.concatenate(list(scene.values()))),names))
    review={};masks={}
    for name,mesh in lips.items():
        close=name.lower()+"_inside"
        with np.load(ART/PACKS[name][0]/"data/see-out-pixels.npz", allow_pickle=False) as coordinates:
            for key in coordinates.files:
                if not key.endswith("_before"):
                    continue
                camera_name, resolution, _=key.rsplit("_",2)
                h=int(resolution.rstrip("p"))
                camera=(st["standing-sill.png"] if camera_name=="standing_sill" else photos[f"{h}/{camera_name}.png"])["after"]
                xy=coordinates[key][:,::-1]
                eye,rays=directions(camera,xy,h)
                masks[key]=dict(source="author G1b through-pixel centres, checked against reopened native lip",count=len(xy),
                                missedByNativeLip=through_selected_pixels(eye,rays,mesh))
        for h in (720,1080):
            sub=str(h)
            pixels=[r["pixel"] for r in pixelchecks[sub]] if name=="Sill" else headchecks[sub]["pixels"]
            assert len(pixels)==len(set(map(tuple,pixels)))==15
            eye,rays=directions(photos[f"{h}/{close}.png"]["after"],pixels,h)
            rows=[dict(pixel=xy,before=nearest(*fields[0],eye,d),after=nearest(*fields[1],eye,d)) for xy,d in zip(pixels,rays,strict=True)]
            review[f"{name}/{h}"]=rows
    write(OUT/"native-check.json",dict(source="reopened Unreal LOD0 render geometry of the assembled G1b ship and both static assets",
          sweep=swept,fixedMountEdgeFaceCrossings=hits,reviewRays=review,oldThroughPixels=masks))
    for name,expected in (("Sill",.64),("Head",.60)):
        r=swept[name]
        assert r["intersectingPoses"]==0 and r["continuousLowerBoundCm"]>0 and r["angleAtNearestDeg"]==0 and abs(r["nearestCm"]-expected)<.012,(name,r)
        assert set(hits[name])=={"SM_TL26_Hull_Crew/reveal_boarding_door"},(name,hits[name])
    for key,rows in review.items():
        side,_=key.split("/")
        assert all(r["after"] and r["after"]["part"]=="SM_TL26_Boarding"+side+"Lip" for r in rows),key
        assert sum(r["before"] is None for r in rows)==(14 if side=="Sill" else 15),key
    assert all(r["missedByNativeLip"]==0 for r in masks.values()),masks
    print("Sweep",swept,"mount",hits,"reviewed rays",sum(map(len,review.values())),"through pixels",masks,flush=True)

if __name__=="__main__":
    run()
