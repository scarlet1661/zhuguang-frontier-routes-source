"""Fit paired flush inspection doors to the K-01's actual roof, in ship cm."""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

here = Path(__file__).resolve().parent
lab = here.parents[1]
evidence = lab / "Automation/Evidence"
out = evidence / here.name / "model"
base = evidence / "K01RoofFold984/model"
sys.path.insert(0, str(lab / "Tools"))
from K01Nozzle832.model import build as io

part = "part_02484"
axis = np.array([100., -100., 100.])
row = json.loads((base / "hatches.json").read_bytes())
pivot = np.array(row["pivot"])
src = base / row["fbx"]
assert sha256(src.read_bytes()).hexdigest() == row["sha256"]
raw = io.source.batch_models(src, {part})[part]
faces = raw["corners"].reshape(-1,3)
points = (raw["V"] * axis + pivot)[faces]
old_dir = lab / "Tools/K01Roof840r1/model"
old_row = json.loads((old_dir / "manifest.json").read_bytes())["parts"][part]
old = io.source.batch_models(old_dir / row["fbx"], {part})[part]
old_pts = (old["V"] * axis + pivot)[old["corners"].reshape(-1,3)]
mid = points.mean(1)
ivory = raw["slots"].index("K01_Ivory")

def tree(tris):
    return BVHTree.FromPolygons(tris.reshape(-1,3).tolist(), np.arange(len(tris)*3).reshape(-1,3).tolist(), all_triangles=True)

features = old_row["features"]
first = min(v["firstTriangle"] for v in features.values())
old_lids = tree(old_pts[first:])
roof = io.stern.Roof(io.source.batch_models(io.stern.STOCK, {part})[part], pivot)
def crown(x,y):
    return 344.8 - .163*(np.abs(y)-230.) - .013*(x-196.) - 13.8*(y<0)

def cover_groups():
    # The old hatches are disconnected solids, including separate latch straps.
    # Select whole components seeded by the registered 840r1 cover surface.
    region=(mid[:,0]>55)&(mid[:,0]<680)&(abs(mid[:,1])<390)&(mid[:,2]>215)&np.isin(raw["mat"],[7,8,9])
    neighbors=defaultdict(list)
    ids=set(np.flatnonzero(region))
    keys={i:[tuple(v) for v in points[i].round(2)] for i in ids}
    for i in ids:
        for v in keys[i]:neighbors[v].append(i)
    mask=np.zeros(len(points),bool)
    while ids:
        first_id=ids.pop(); todo=[first_id]; group=[first_id]
        while todo:
            for v in keys[todo.pop()]:
                for j in neighbors[v]:
                    if j in ids:
                        ids.remove(j);todo.append(j);group.append(j)
        if max(old_lids.find_nearest(mid[k])[3] for k in group[::max(1,len(group)//60)])<9 and min(old_lids.find_nearest(mid[k])[3] for k in group[::max(1,len(group)//60)])<1:
            mask[group]=True
    assert mask.sum()>11000
    return mask

def halfclip(poly,a,b):
    edge=b-a
    d=(poly[:,0]-a[0])*(-edge[1])+(poly[:,1]-a[1])*edge[0]
    d[abs(d)<1.e-7]=0
    if d.min()>=0:return poly,None
    if d.max()<=0:return None,poly
    inside=[];outside=[]
    for j,v in enumerate(poly):
        if d[j-1]*d[j]<0:
            p=poly[j-1]+(v-poly[j-1])*d[j-1]/(d[j-1]-d[j])
            inside.append(p);outside.append(p)
        if d[j]>=0:inside.append(v)
        if d[j]<=0:outside.append(v)
    return np.array(inside),np.array(outside)

def section(poly,loop):
    strips=[]
    for a,b in zip(loop,np.roll(loop,-1,axis=0)):
        poly,other=halfclip(poly,a,b)
        if other is not None and len(other)>=3:strips.append(other)
        if poly is None or len(poly)<3:return None,[]
    return poly,strips

def outline(side):
    inner=151 if side<0 else 111
    xy=np.array([[123,inner+20],[144,inner],[515,inner],[552,inner+13],[565,inner+40],
                 [565,248],[544,291],[460,319],[186,335],[153,326],[138,293]],float)
    xy[:,1]*=side
    return xy if side>0 else xy[::-1]

@lru_cache(maxsize=100000)
def deck(x,y):
    return roof.hit(float(x),float(y))

def make_side(side,drop,extra,cut_payload):
    S=io.stern; loop=outline(side)
    holes=[S.clipped(x-23,x+23,side*y-20,side*y+20,3.) for x,y in ((200,232),(518,216))]
    rad=np.arange(64)*2*np.pi/64
    centre=np.array([397,282*side])
    ring=centre+np.column_stack((30.25*np.cos(rad),19.95*np.sin(rad)))
    # Preserve the rolled nozzle lip at its operational height. A continuous
    # fixed seat blends into the deck, without moving the nozzle or its plume.
    rho=((points[:,:,0]-397)/30.25)**2+((points[:,:,1]-282*side)/19.95)**2
    dz=points[:,:,2]-crown(points[:,:,0],points[:,:,1])
    lip=drop&(rho.max(axis=1)<=1.0002)&(dz.min(axis=1)>-.02)&(dz.max(axis=1)<.90)
    assert lip.sum()>350,lip.sum()
    drop[lip]=False
    candidates=np.flatnonzero(~drop & np.isin(raw["mat"],[0,1,2,3,4]) & (points[:,:,2].max(1)>260)&
       np.all(points[:,:,:2].max(1)>=loop.min(0),1)&np.all(points[:,:,:2].min(1)<=loop.max(0),1))
    boundary=[[] for _ in loop]
    for i in candidates:
        poly,remnants=section(cut_payload[i],loop)
        if poly is None:continue
        m=poly[:,:3].mean(0)
        if abs(m[2]-deck(*m[:2]))>3:continue
        drop[i]=True
        for p in remnants:extra.add(p,raw["mat"][i])
        for k,(a,b) in enumerate(zip(loop,np.roll(loop,-1,axis=0))):
            e=b-a
            for q in poly[:,:2]:
                t=float((q-a)@e/(e@e))
                if 0<t<1 and np.linalg.norm(q-(a+t*e))<.002:boundary[k].append(t)
    # Set the seam into the sheet itself. Each of its four bands shares
    # vertices with the face and the roof, including at underlying roof folds.
    def sampled(poly):
        result=[]
        for i,(a,b) in enumerate(zip(poly,np.roll(poly,-1,axis=0))):
            ts=sorted([0.,*boundary[i],*np.arange(1,max(1,int(np.ceil(np.linalg.norm(b-a)/10))))/max(1,int(np.ceil(np.linalg.norm(b-a)/10)))])
            last=-1
            for t in ts:
                if (t-last)*np.linalg.norm(b-a)>.005 and (1-t)*np.linalg.norm(b-a)>.005:
                    result.append(a+t*(b-a));last=t
        return np.array(result)
    perimeter=sampled(loop)
    # All bands have identical parameterization even where inset edges shorten.
    def matched(poly):
        res=[]
        for i,(a,b) in enumerate(zip(loop,np.roll(loop,-1,axis=0))):
            e=b-a
            t=(perimeter-a)@e/(e@e)
            d=np.linalg.norm(perimeter-a-t[:,None]*e,axis=1)
            for v in sorted(t[(t>=-1e-8)&(t<1-1e-8)&(d<.00005)]):
                res.append(poly[i]+v*(poly[(i+1)%len(poly)]-poly[i]))
        return np.array(res)
    loops=[matched(S.inset(loop,w)) for w in (0.,.45,1.22,1.62)]
    def skin(q):
        x,y=q
        z=deck(x,y)
        dx,dy=q-centre
        inner=np.hypot(dx/30.25,dy/19.95)
        if inner<1.000001:return crown(x,y)
        # Limit the blend to the available space on the outboard side.
        outer=np.hypot(dx/102.,dy/(35.5 if dy*side>0 else 88.))
        if outer>=1:return z
        t=np.clip((1-outer)/(1-outer/inner),0,1)
        return z+(crown(x,y)-z)*t*t*(3-2*t)
    def corners(mesh,xy,mat,h=0.):
        vals=[]
        for q in xy:
            z=skin(q);d=.10
            n=io.norm(np.array([skin(q-[d,0])-skin(q+[d,0]),skin(q-[0,d])-skin(q+[0,d]),2*d]))
            vals.append([*q,z+h,*n,*(q/70),*(q/70)])
        mesh.add(np.array(vals),mat)
    heights=(0,-.58,-.58,-.05)
    for k in range(3):
        for a,b,c,d in zip(loops[k],np.roll(loops[k],-1,axis=0),np.roll(loops[k+1],-1,axis=0),loops[k+1]):
            h0,h1=heights[k:k+2]
            pts=[[*q,skin(q)+h] for q,h in ((a,h0),(b,h0),(c,h1),(d,h1))]
            for ix in ((0,1,2),(0,2,3)):S.facet(extra,[pts[j] for j in ix],[0,0,1],8 if k==1 else ivory)
    # Retain the nozzle collar's exact outer ring and both latch openings.
    # CDT constraints keep every adjoining curve and the surface grid continuous.
    coords=[];polys=[]
    for poly in [loops[-1],*holes,ring]:
        ix=len(coords);coords.extend(poly.tolist());polys.append(list(range(ix,len(coords))))
    for x in np.arange(124.4,565,10.):
        for y in np.arange(108.2,336,8.):coords.append([x,side*y])
    vs,_,ff,_,_,regions=delaunay_2d_cdt([Vector(p) for p in coords],[],polys,0,1e-5)
    begin=len(extra.faces)
    for ids,owners in zip(ff,regions):
        if owners==[0]:
            corners(extra,np.array([list(vs[j]) for j in ids]),ivory,-.05)
    # Transfer the original complete cups and U-grips onto the projected deck.
    for name,span in features.items():
        if not name.startswith("port" if side<0 else "starboard") or "latch" not in name:continue
        i=span["firstTriangle"];count=span["triangles"]
        tid=old["corners"].reshape(-1,3)[i:i+count]
        n=old["N"].reshape(-1,3,3)[i:i+count]*[1,-1,1]
        uv=[v.reshape(-1,3,2)[i:i+count] for v in old["UV"].values()]
        data=np.concatenate([(old["V"]*axis+pivot)[tid],n,*uv],axis=2)
        for poly,mat in zip(data,old["mat"][i:i+count]):
            p=poly.copy()
            for v in p:
                q=v[:2];d=.1
                v[2]+=skin(q)-crown(*q)-.05
                def offset(q):return skin(q)-crown(*q)
                grad=np.array([offset(q+[d,0])-offset(q-[d,0]),offset(q+[0,d])-offset(q-[0,d])])/(2*d)
                v[3:5]-=v[5]*grad;v[3:6]=io.norm(v[3:6])
            extra.add(p,mat)
    return dict(nozzleLipTrianglesRetained=int(lip.sum()),doorTrianglesWithLatches=len(extra.faces)-begin,
                seamWidthCm=1.62,seamFloorBelowSkinCm=.58,doorBelowSkinCm=.05,
                handleDropCm=[round(float(crown(x,side*y)-skin(np.array([x,side*y]))+.05),2) for x,y in ((200,232),(518,216))])

def write_mesh(keep,extra,*,src=src,raw=raw,faces=faces,row=row,out=out):
    sys.path.insert(0,str(lab.parent/"Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/source-hard-surface-p1"))
    import k6_fbxio as fx
    doc=fx.read(src);geo=next(n for n in doc["top"] if n.name=="Objects").one("Geometry")
    def get(node,key):return fx.value(node.one(key).props[0])
    def put(node,key,t,data):node.one(key).props[0]=fx.array(t,np.asarray(data).ravel())
    add=np.asarray(extra.faces)[:,[0,2,1]].copy()
    pos,inv=np.unique(((add[:,:,:3]-pivot)/axis).reshape(-1,3).round(9),axis=0,return_inverse=True)
    existing={tuple(p):i for i,p in enumerate(raw["V"].round(9))}
    idx=[];added=[]
    for p in pos:
        k=existing.get(tuple(p))
        if k is None:k=len(raw["V"])+len(added);added.append(p)
        idx.append(k)
    tri=np.vstack((faces[keep],np.array(idx)[inv].reshape(-1,3)))
    put(geo,"Vertices","d",np.vstack((raw["V"],added)))
    encoded=tri.copy();encoded[:,-1]=~encoded[:,-1];put(geo,"PolygonVertexIndex","i",encoded)
    edges=np.sort(np.stack((tri,np.roll(tri,-1,axis=1)),axis=-1).reshape(-1,2),1)
    put(geo,"Edges","i",np.sort(np.unique(edges,axis=0,return_index=True)[1]))
    normal=add[:,:,3:6]*[1,-1,1]
    uv_layer=0
    for layer in geo.kids:
        if layer.name in ("LayerElementNormal","LayerElementUV"):
            if layer.name=="LayerElementNormal":field,ik,dim,vals="Normals","NormalsIndex",3,normal
            else:
                field,ik,dim="UV","UVIndex",2
                vals=add[:,:,6+2*uv_layer:8+2*uv_layer];uv_layer+=1
            orig=get(layer,field).reshape(-1,dim);indices=get(layer,ik).reshape(-1,3)[keep]
            v,lookup=np.unique(vals.reshape(-1,dim).round(9),axis=0,return_inverse=True)
            put(layer,field,"d",np.vstack((orig,v)));put(layer,ik,"i",np.r_[indices.ravel(),len(orig)+lookup.ravel()])
        elif layer.name in ("LayerElementTangent","LayerElementBinormal"):
            field=layer.name[len("LayerElement"):]+"s"
            orig=get(layer,field).reshape(-1,3,3)[keep]
            hint=np.broadcast_to([1.,0.,0.],normal.shape).copy()
            hint[np.abs(normal[:,:,0])>.9]=[0.,1.,0.]
            t=io.norm(hint-normal*np.sum(hint*normal,axis=2,keepdims=True))
            vals=t if field=="Tangents" else np.cross(normal,t)
            put(layer,field,"d",np.concatenate([orig,vals]))
        elif layer.name=="LayerElementMaterial":
            put(layer,"Materials","i",np.r_[raw["mat"][keep],extra.slots])
    out.mkdir(parents=True,exist_ok=True)
    path=out/row["fbx"];path.write_bytes(fx.write_bytes(doc))
    actual=io.source.batch_models(path,{part})[part]
    n=int(keep.sum())
    assert np.array_equal(actual["corners"][:n*3],faces[keep].ravel())
    assert np.array_equal(actual["V"][:len(raw["V"])],raw["V"])
    for a,b in [(raw["N"],actual["N"]),*[(v,actual["UV"][k]) for k,v in raw["UV"].items()]]:
        assert np.array_equal(a.reshape(len(keep),3,-1)[keep],b[:n*3].reshape(n,3,-1))
    assert actual["slots"]==raw["slots"] and np.array_equal(actual["mat"][:n],raw["mat"][keep])
    receipt=dict(row,sha256=sha256(path.read_bytes()).hexdigest(),baseSha256=row["sha256"],triangles=len(tri),
                 sectionTriangles=dict(Counter(raw["slots"][int(m)] for m in actual["mat"])))
    where=[i for i,s in enumerate(extra.slots) if s==ivory]
    receipt["orientationWitnessesLocalCm"]=[(extra.faces[where[j]][0,:3]-pivot).tolist() for j in (0,len(where)//2,-1)]
    (out/"hatches.json").write_text(json.dumps(receipt,indent=2))

def main():
    drop=cover_groups()
    payload=np.concatenate([points,raw["N"].reshape(-1,3,3)*[1,-1,1],*[uv.reshape(-1,3,2) for uv in raw["UV"].values()]],axis=2)
    extra=io.Surface()
    metrics={str(s):make_side(s,drop,extra,payload) for s in (-1,1)}
    keep=~drop
    write_mesh(keep,extra)
    result=dict(retainedTriangles=int(keep.sum()),sides=metrics)
    (out/"fit.json").write_text(json.dumps(result,indent=2))
    print(result,flush=True)

if __name__=="__main__":
    main()
