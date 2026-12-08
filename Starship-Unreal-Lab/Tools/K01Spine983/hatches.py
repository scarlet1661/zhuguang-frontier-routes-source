"""Press two shallow fields into the mounted cream covers, retaining their texture coordinates."""
from collections import Counter, defaultdict
import argparse
from hashlib import sha256
from pathlib import Path
import json
import sys
import numpy as np

lab=Path(__file__).resolve().parents[2]
ev=lab/"Automation/Evidence"
default_out=ev/"K01Spine983/model"
args=argparse.ArgumentParser(description=__doc__)
args.add_argument("--out",type=Path,default=default_out)
args.add_argument("--section",action="append",nargs=2,type=float,metavar=("INSET_CM","Z_CM"))
args=args.parse_args()
out=args.out.resolve()
if args.section and out==default_out.resolve():
    raise ValueError("A revised section needs its own candidate directory")
out.mkdir(parents=True,exist_ok=True)
srcdir=lab.parent/"Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
sys.path[:0]=[str(srcdir/"candidate-port-section-p0/source"),str(srcdir/"source-hard-surface-p1")]
import k1_fbx as f
import k6_fbxio as fx

part="part_02484"
recipe=json.loads(next((ev/"K01HullSkin952/assets").glob("*/recipe.json")).read_bytes())
ref=lab/"Tools/K01Roof840r1/model"
prev=json.loads((ref/"manifest.json").read_bytes())["parts"][part]
src=Path(recipe["fbx"])
assert sha256(src.read_bytes()).hexdigest()==recipe["sha256"]
raw=f.batch_models(src,{part})[part]
axis=np.array([100.,-100.,100.])
pivot=np.array(prev["pivot"])
tri=raw["corners"].reshape(-1,3)
v=raw["V"]*axis+pivot
xyz=v[tri]
slot=raw["slots"].index("K01_Ivory")
pmin=xyz.min(1);pmax=xyz.max(1)
norm=raw["N"].reshape(-1,3,3)*[1,-1,1]
def unit(x):return x/np.maximum(1e-15,np.linalg.norm(x,axis=-1,keepdims=True))

# Use the shipped fold geometry to select only the original aprons. Index numbers
# changed as newer station fittings were added to the hull.
def signatures(faces):
    return [tuple(sorted(map(tuple,pts))) for pts in np.round(faces,2)]
old=f.batch_models(ref/(part+".fbx"),{part})[part]
orig=(old["V"]*axis+pivot)[old["corners"].reshape(-1,3)]
groups={}
for name,span in prev["features"].items():
    if "continuous folded apron" not in name and "deck landing" not in name:continue
    n=span["triangles"];a=span["firstTriangle"]
    bands=5 if "apron" in name else 4
    for i in range(bands):
        for sig in signatures(orig[a+i*n//bands:a+(i+1)*n//bands]):
            groups[sig]=(name,i)
region=np.where((pmax[:,0]>65)&(pmin[:,0]<640)&(pmin[:,2]>220)&(raw["mat"]==slot))[0]
edges=defaultdict(list)
for idx,sig in zip(region,signatures(xyz[region])):
    if sig in groups:
        face=xyz[idx];normal=unit(np.cross(face[2]-face[0],face[1]-face[0]))
        if normal@norm[idx].mean(0)<0:normal=-normal
        for k in range(3):
            u=unit(face[(k+1)%3]-face[k]);w=unit(face[(k+2)%3]-face[k])
            edges[(groups[sig],tuple(np.round(face[k],2)))].append((idx,k,normal,np.arccos(np.clip(u@w,-1,1))))
smooth=norm.copy();adjusted=set()
for neighbors in edges.values():
    for idx,k,direction,_ in neighbors:
        ns=[n*angle for _,_,n,angle in neighbors if n@direction>.75]
        if ns:
            blend=unit(sum(ns))
            if np.linalg.norm(blend-norm[idx,k])>.004:
                smooth[idx,k]=blend;adjusted.add(idx)
assert len(adjusted)>80,len(adjusted)

# Clip each original crown triangle in its own barycentric coordinates. The
# pressed shoulder is one continuous skin, even across an original atlas edge.
def clip(poly,d):
    inside=[];outside=[]
    for k,b in enumerate(poly):
        a=poly[k-1]; da,db=d[k-1],d[k]
        if (da>1e-9 and db< -1e-9) or (da< -1e-9 and db>1e-9):
            hit=a+(b-a)*(da/(da-db));inside.append(hit);outside.append(hit)
        if db>=-1e-9:inside.append(b)
        if db<=1e-9:outside.append(b)
    return np.array(inside),np.array(outside)

def intersect(poly,xy,loop):
    remnants=[]
    for a,b in zip(loop,np.roll(loop,-1,axis=0)):
        if len(poly)<3: break
        edge=b-a
        pts=poly@xy-a
        poly,external=clip(poly,edge[0]*pts[:,1]-edge[1]*pts[:,0])
        if len(external)>=3:remnants.append(external)
    return poly,remnants

def ring(inset):
    # Taller inboard edge, with shoulders drawn back from both original latches.
    cx,cy=359.,198.
    hx,hy=101.-inset,30.-inset
    radius=18.-inset
    loop=[]
    for sx,sy,angle in [(1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)]:
        middle=np.array([cx+sx*(hx-radius),cy+sy*(hy-radius)])
        for deg in np.linspace(angle,angle+90,5):
            a=np.radians(deg);loop.append(middle+radius*np.array([np.cos(a),np.sin(a)]))
    return np.array(loop)

profile=args.section or [(0,0),(.8,-.06),(2.,-.40),(5.2,-2.45),(7.,-2.90),(8.2,-2.96)]
assert tuple(profile[0])==(0,0) and profile[-1][0]<18
assert all(x1>x0 and h1<h0 for (x0,h0),(x1,h1) in zip(profile,profile[1:]))
rings=[ring(inset) for inset,_ in profile]
stamp=[]
for j in range(len(rings)-1):
    for k in range(len(rings[j])):
        a,b=rings[j][k-1],rings[j][k]; c,d=rings[j+1][k],rings[j+1][k-1]
        for verts,z in (([a,b,c],[profile[j][1],profile[j][1],profile[j+1][1]]),
                         ([a,c,d],[profile[j][1],profile[j+1][1],profile[j+1][1]])):
            pts=np.array(verts)
            if abs(np.linalg.det(pts[1:]-pts[0]))<1e-7:continue
            coeff=np.linalg.solve(np.column_stack((pts,np.ones(3))),z)
            stamp.append((pts,coeff))
stamp.append((rings[-1],np.array([0.,0.,profile[-1][1]])))
kept=np.ones(len(tri),bool); owners=[];weights=[];points=[];normals=[]
areas={}
for side in (-1,1):
    plane=344.8-.163*(np.abs(xyz[:,:,1])-230)-.013*(xyz[:,:,0]-196)-(13.8 if side<0 else 0)
    absY=xyz[:,:,1]*side
    ids=np.where((raw["mat"]==slot)&(pmax[:,0]>258)&(pmin[:,0]<460)&(absY.max(1)>168)&
                 (absY.min(1)<228)&(np.max(abs(xyz[:,:,2]-plane),axis=1)<.012))[0]
    area=0.
    for idx in ids:
        xy=xyz[idx][:,:2]*[1,side]
        inside,remnants=intersect(np.eye(3),xy,rings[0])
        if len(inside)<3:continue
        q=inside@xy
        ar=abs(np.sum(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)))/2
        if ar<1e-6:continue
        area+=ar;kept[idx]=False
        pieces=[(p,np.zeros(3)) for p in remnants]
        for loop,coeff in stamp:
            if np.any(q.max(0)<loop.min(0)) or np.any(q.min(0)>loop.max(0)):continue
            poly,_=intersect(inside,xy,loop)
            if len(poly)>=3:pieces.append((poly,coeff))
        result_area=0.
        for poly,coeff in pieces:
            for k in range(1,len(poly)-1):
                w=poly[[0,k,k+1]]
                if abs(np.linalg.det(w))<1e-11:continue
                p=w@xyz[idx];a=p[1,:2]-p[0,:2];b=p[2,:2]-p[0,:2]
                ar_piece=abs(a[0]*b[1]-a[1]*b[0])/2
                if ar_piece<3e-7:continue
                result_area+=ar_piece
                p[:,2]+=np.column_stack((w@xy,np.ones(3)))@coeff
                n=unit(w@norm[idx]);n[:,0]-=n[:,2]*coeff[0];n[:,1]-=n[:,2]*coeff[1]*side
                owners.append(idx);weights.append(w);points.append((p-pivot)/axis);normals.append(unit(n)*[1,-1,1])
        aa,bb=xy[1:]-xy[0]
        assert abs(result_area-abs(aa[0]*bb[1]-aa[1]*bb[0])/2)<.005,(idx,result_area)
    qa=rings[0]; want=abs(np.sum(qa[:,0]*np.roll(qa[:,1],-1)-qa[:,1]*np.roll(qa[:,0],-1)))/2
    assert abs(area-want)<.06,(side,area,want)
    areas[str(side)]=round(area,3)

owners=np.array(owners);weights=np.array(weights)
doc=fx.read(src);geo=next(t for t in doc['top'] if t.name=='Objects').one('Geometry')
def get(node,name):return fx.value(node.one(name).props[0])
def put(node,name,kind,data):node.one(name).props[0]=fx.array(kind,np.asarray(data).ravel())
def append_direct_index(layer,field,index,dim,newvalues,oldidx):
    direct=get(layer,field).reshape(-1,dim)
    new,inv=np.unique(np.asarray(newvalues).reshape(-1,dim).round(10),axis=0,return_inverse=True)
    put(layer,field,'d',np.concatenate((direct,new)))
    put(layer,index,'i',np.concatenate((oldidx.ravel(),len(direct)+inv)))

# Weld the two sides of each cut to the existing control points where possible.
new,inv=np.unique(np.asarray(points).reshape(-1,3).round(9),axis=0,return_inverse=True)
orig_idx={tuple(p):i for i,p in enumerate(raw['V'].round(9))}
lookup=np.empty(len(new),int);added=[]
for i,p in enumerate(new):
    ix=orig_idx.get(tuple(p))
    if ix is None:ix=len(raw['V'])+len(added);added.append(p)
    lookup[i]=ix
faces=np.vstack((tri[kept],lookup[inv].reshape(-1,3)))
put(geo,'Vertices','d',np.vstack((raw['V'],added)))
ix=faces.copy();ix[:,-1]=~ix[:,-1];put(geo,'PolygonVertexIndex','i',ix)
edge=np.sort(np.stack((faces,np.roll(faces,-1,axis=1)),axis=-1).reshape(-1,2),axis=1)
put(geo,'Edges','i',np.sort(np.unique(edge,axis=0,return_index=True)[1]))
for layer in geo.kids:
    if layer.name=='LayerElementNormal':
        oldix=get(layer,'NormalsIndex').reshape(-1,3).copy()
        direct=get(layer,'Normals').reshape(-1,3)
        changed=np.array(sorted(adjusted));new_norm=smooth[changed]*[1,-1,1]
        nd,inv=np.unique(new_norm.reshape(-1,3).round(10),axis=0,return_inverse=True)
        oldix[changed]=len(direct)+inv.reshape(-1,3)
        put(layer,'Normals','d',np.vstack((direct,nd)))
        append_direct_index(layer,'Normals','NormalsIndex',3,normals,oldix[kept])
    elif layer.name=='LayerElementUV':
        uv=get(layer,'UV').reshape(-1,2); idx=get(layer,'UVIndex').reshape(-1,3)
        append_direct_index(layer,'UV','UVIndex',2,weights@uv[idx[owners]],idx[kept])
    elif layer.name in ('LayerElementBinormal','LayerElementTangent'):
        field=layer.name.removeprefix('LayerElement')+'s'
        vec=get(layer,field).reshape(-1,3,3)
        tgt=weights@vec[owners];n=np.array(normals)
        tgt=unit(tgt-n*np.sum(tgt*n,axis=-1,keepdims=True))
        put(layer,field,'d',np.concatenate((vec[kept],tgt)))
    elif layer.name=='LayerElementMaterial':
        put(layer,'Materials','i',np.r_[raw['mat'][kept],raw['mat'][owners]])
path=out/(part+'.fbx');path.write_bytes(fx.write_bytes(doc))
after=f.batch_models(path,{part})[part]
ret=kept.sum(); assert np.array_equal(after['corners'][:ret*3],tri[kept].ravel())
assert after['slots']==raw['slots'] and np.array_equal(after['V'][:len(v)],raw['V'])
assert all(np.array_equal(after['UV'][k][:ret*3],v0.reshape(-1,3,2)[kept].reshape(-1,2)) for k,v0 in raw['UV'].items())
check=kept.copy();check[list(adjusted)]=False
assert np.array_equal(after['N'].reshape(-1,3,3)[:ret][check[kept]],raw['N'].reshape(-1,3,3)[check])
row=dict(prev)
mats=recipe['expected']['materials']
row.update(sha256=sha256(path.read_bytes()).hexdigest(),baseSha256=recipe['sha256'],triangles=len(faces),
           sectionTriangles=dict(Counter(raw['slots'][int(i)] for i in after['mat'])),
           slotAssets=dict(zip(raw['slots'],mats)),asset=recipe['expected']['asset'])
vec=after['V']*axis
row['orientationWitnessesLocalCm']=[vec[np.argmax(vec@d)].tolist() for d in [[1,0,0],[0,1,0],[-1,0,0]]]
for k in ('features','retainedTriangles'):row.pop(k,None)
(out/'hatches.json').write_text(json.dumps(row,indent=2))
(out/'hatch-scope.json').write_text(json.dumps(dict(pressedAreaCm2=areas,depthCm=-profile[-1][1],eachLengthCm=202,
    eachWidthCm=60,apronFacesNormalsRefined=len(adjusted),originalCrownFacesSplit=int((~kept).sum()),
    outsideCornersVerified=True, baseline=recipe['sha256']),indent=2))
