"""Read the exported FBXs through the two measured Shipping cameras; check the drive apertures."""
from collections import Counter
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
sys.path.insert(0,str(LAB/"Tools/K01FacetedShell828"))
from review_model import load, fbx
sys.argv.append("--stern-r1")
OLD = LAB/"Tools/K01ShellMatch830"
VIEWS = {"boarding":((1266.193,2310.751,515.188),-8.435337,-120.825222,76.,(360,450,490,640)),
         "stern":((-3000.,2100.,1000.),-13.810273,-35.246130,64.,(355,545,936,847))}


def reference():
    rows,parts,*_=load()
    for directory in (OLD/"stern", OLD/"shoulder", OLD/"gear", LAB/"Tools/K01Windshield831/model"):
        m=json.loads((directory/"manifest.json").read_bytes())
        for key in m.get("hideVisualIds",[]):parts.pop(key,None)
        for key,p in m["parts"].items():
            parts[key]=fbx.batch_models(directory/p["fbx"],{key})[key]
    batch=LAB/"SourceData/FBX"
    for name,row in rows.items():
        if row["kind"]=="visual" and row["sourcePath"].startswith(("Kestrel/PortDrive/","Kestrel/StarboardDrive/")):
            if row["boundsMin"][0]<-900 and row["boundsMax"][0]>-1290 and name not in parts:
                part=fbx.batch_models(batch/row["fbx"],{name});parts.update(part)
    return rows,parts


def tree(rows,parts):
    vertices=[];indices=[];face_names=[];n=0
    for key,m in parts.items():
        o=np.array(rows.get(key,{"origin":[0,0,0]})["origin"])
        v=m["V"]*[100,-100,100]+o
        if v[:,0].min()>-820:continue
        tri=m["corners"][fbx.triangles(m)]
        vertices.append(v);indices.append(n+tri);n+=len(v)
        names=np.array(m["slots"])[np.repeat(m["mat"],m["sizes"]-2)]
        face_names.extend((key,x) for x in names)
    return BVHTree.FromPolygons(np.concatenate(vertices).tolist(),np.concatenate(indices).tolist(),all_triangles=True),face_names


def read_view(data,cam):
    (eye,pitch,yaw,fov,box)=cam;p,y=np.radians([pitch,yaw])
    forward=np.array([np.cos(y)*np.cos(p),np.sin(y)*np.cos(p),np.sin(p)])
    right=np.array([-np.sin(y),np.cos(y),0]);up=np.cross(forward,right)
    focal=960/np.tan(np.radians(fov/2)); eye=Vector(eye)
    bvh,labels=data; hits={}
    x0,y0,x1,y1=box
    dirs=(forward[None,None,:]+right*(np.arange(x0,x1)[None,:,None]+.5-960)/focal-
          up*(np.arange(y0,y1)[:,None,None]+.5-540)/focal)
    for iy,row in enumerate(dirs):
        for ix,ray in enumerate(row):
            _,_,idx,_=bvh.ray_cast(eye,Vector(ray))
            if idx is not None: hits[(ix+x0,iy+y0)]=labels[idx]
    return hits


def runs(hits,y):
    result=[];start=0;prev=None
    for x in range(359,492):
        hit=hits.get((x,y),("-","-")); key,slot=hit
        if hit!=prev:
            if prev is not None:result.append([start,x-1,*prev])
            start=x
        prev=(key,slot)
    return result


def unchanged_hull(original,candidate,count):
    """Compare all protected FBX corners to MAIN830, independent of their ordering."""
    def geometry(part):
        corners=fbx.triangles(part)
        coords=part["V"][part["corners"][corners]]
        keys=[tuple(sorted(tuple(p) for p in t)) for t in coords]
        return corners,coords,keys
    a,va,ka=geometry(original);b,vb,kb=geometry(candidate)
    index={key:i for i,key in enumerate(ka)}
    assert len(index)==len(ka) and len(set(kb[:count]))==count
    max_normal=0.
    for j,key in enumerate(kb[:count]):
        i=index[key]
        perm=((vb[j,:,None,:]-va[i,None,:,:])**2).sum(2).argmin(1)
        assert np.array_equal(va[i,perm],vb[j])
        assert original["slots"][original["mat"][i]]==candidate["slots"][candidate["mat"][j]]
        for layer in original["UV"]:
            assert np.array_equal(original["UV"][layer][a[i,perm]],candidate["UV"][layer][b[j]])
        delta=np.linalg.norm(original["N"][a[i,perm]]-candidate["N"][b[j]],axis=1).max()
        max_normal=max(max_normal,delta)
    max_angle=float(np.rad2deg(2*np.arcsin(max_normal/2)))
    assert max_angle<1.
    return {"comparedTriangles":count,"positionsAndBothUVsExact":True,"sameMaterialLabels":True,
            "maximumReencodedCornerNormalAngleDeg":round(max_angle,4)}


def main():
    rows,parts=reference();stock=tree(rows,parts)
    old_hull=parts["part_02484"]
    manifest=json.loads((HERE/"manifest.json").read_bytes())
    for key,spec in manifest["parts"].items():
        parts[key]=fbx.batch_models(HERE/spec["fbx"],{key})[key]
    fitted=tree(rows,parts)
    result={"views":{},"meshSha256":{k:v["sha256"] for k,v in manifest["parts"].items()}}
    result["protectedHull"]=unchanged_hull(old_hull,parts["part_02484"],manifest["parts"]["part_02484"]["protectedTriangles"])
    for v,cam in VIEWS.items():
        before=read_view(stock,cam);after=read_view(fitted,cam)
        metrics={}
        for key in ("part_02475","part_02476","part_02513","part_02514"):
            masks=[{p for p,(k,s) in hits.items() if k==key} for hits in (before,after)]
            metrics[key]={"stockVisiblePixels":len(masks[0]),"candidateVisiblePixels":len(masks[1]),
                          "lostPriorPixels":len(masks[0]-masks[1])}
            if masks[1]:
                px=np.array(list(masks[1]))
                metrics[key]["candidateBoundsPx"]=np.array([px.min(0),px.max(0)]).tolist()
        slots=Counter(k+"."+s for _,(k,s) in after.items() if k in ("part_02475","part_02476"))
        data={"parts":metrics,"outletSlotsPixels":dict(slots),"roi1080":cam[-1]}
        if v=="stern":
            eye,p,y,fov,_=cam;eye=np.array(eye);p,y=np.radians([p,y])
            f=np.array([np.cos(y)*np.cos(p),np.sin(y)*np.cos(p),np.sin(p)])
            r=np.array([-np.sin(y),np.cos(y),0.]);u=np.cross(f,r);fl=960/np.tan(np.radians(fov/2))
            for key,sgn in (("part_02513",-1),("part_02514",1)):
                px=np.array([pt for pt,(k,_) in before.items() if k==key])
                d=f+r*(px[:,0:1]+.5-960)/fl-u*(px[:,1:2]+.5-540)/fl
                stations=[-1266,-1262,-1258,-1254,-1250,-1246,-1243,-1238,-1235,-1224]
                envelope={}
                for x in stations:
                    q=eye+d*((x-eye[0])/d[:,0:1])
                    envelope[x]=round(float(np.linalg.norm(q[:,1:]-[sgn*470,78],axis=1).max()),2)
                data.setdefault("stockCoreRayEnvelopeRadiusCmByX",{})[key]=envelope
                print("core envelope",key,envelope)
        if v=="boarding":
            data["scanlines"]={str(y):runs(after,y) for y in (530,550,565,575,585,595)}
            assert metrics["part_02476"]["candidateVisiblePixels"]>metrics["part_02476"]["stockVisiblePixels"]
        if v=="stern":
            assert all(metrics[k]["stockVisiblePixels"]>0 and metrics[k]["lostPriorPixels"]==0
                       for k in ("part_02513","part_02514"))
        print(v,metrics,slots,flush=True)
        result["views"][v]=data
    # A longitudinal ray through the original centre of each lit quadrant must
    # still reach the identical factory component. These check the full model.
    center_results={}
    for sgn,key in ((-1,"part_02513"),(1,"part_02514")):
        rays=[]
        for yz in ((34,26),(-34,26),(34,-26),(-34,-26)):
            d=Vector((1,0,0));eye=Vector((-1410,sgn*470+yz[0],78+yz[1]))
            old=stock[1][stock[0].ray_cast(eye,d)[2]];new=fitted[1][fitted[0].ray_cast(eye,d)[2]]
            assert old==new and old[0]==key,(old,new)
            rays.append(list(yz))
        center_results[key]=rays
    result["axialCoreWitnessesYZcm"]=center_results
    # Frontal lip has no geometry inside the original core/plug envelope.
    for side,key in ((-1,"part_02475"),(1,"part_02476")):
        m=parts[key]; v=m["V"]*[100,-100,100]+rows[key]["origin"]
        tri=v[m["corners"][fbx.triangles(m)]];smin=1.e8
        for i,j in ((0,1),(1,2),(2,0)):
            a=tri[:,i,1:]-[side*470,78];edge=tri[:,j,1:]-[side*470,78]-a
            t=np.clip(-(a*edge).sum(1)/np.maximum((edge*edge).sum(1),1e-12),0,1)
            smin=min(smin,np.linalg.norm(a+edge*t[:,None],axis=1).min())
        assert smin>114.
        result.setdefault("minimumBoreRadiusCm",{})[key]=round(float(smin),3)
    (HERE/"visibility.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":main()
