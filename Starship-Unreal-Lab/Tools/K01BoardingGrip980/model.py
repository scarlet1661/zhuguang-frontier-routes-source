"""Form a fixed return rail on the two actual mount patches of the MAIN979 jamb."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01NoseReturn978.model import axes, ev, f, fx, key

out = ev / here.name / "model"
baseline = ev / "K01NoseSkin979/model"
nseg = 32
theta = np.arange(nseg) * 2 * np.pi / nseg
bottom = np.array([134.8, 0., 103.])
top = np.array([145.6, 0., 157.])
run = np.linalg.norm(top-bottom)
axis = (top-bottom)/run
across = np.array([axis[2], 0., -axis[0]])
outward = np.array([0., 1., 0.])
rail_y = 381.8

def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)

def make_grip(raw):
    xyz = raw["V"]*axes
    face = xyz[raw["corners"].reshape(-1,3)]
    select = ((face[:,:,0].min(1)<151)&(face[:,:,0].max(1)>128)&
              (face[:,:,2].min(1)<163)&(face[:,:,2].max(1)>97)&
              (face[:,:,1].max(1)>355))
    a,b,c = face[select].transpose(1,0,2)
    u,v = b-a,c-a
    det = u[:,0]*v[:,2]-v[:,0]*u[:,2]
    def skin(x,z):
        dx,dz=x-a[:,0],z-a[:,2]
        inv=1/np.where(abs(det)>1e-7,det,np.inf)
        s=(dx*v[:,2]-dz*v[:,0])*inv
        t=(u[:,0]*dz-u[:,2]*dx)*inv
        inside=(abs(det)>1e-7)&(s>=-.00002)&(t>=-.00002)&(s+t<=1.00002)
        return max((a+s[:,None]*u+t[:,None]*v)[inside,1])
    steel=raw["slots"].index("K01_FootSteel")
    rubber=raw["slots"].index("K01_WindowSeal")
    def ring(center, radial, radius):
        return center+radius*(np.cos(theta)[:,None]*across+np.sin(theta)[:,None]*radial)
    def foot(at,sign):
        # The reverse ends use an identical circumferential ordering at the tube joins.
        rings=[]
        for radius, depth in [(3.25,-.15),(3.60,.04),(3.60,.32),(3.46,.49),(3.10,.58),(2.35,.68),(1.83,.91),(1.60,1.26)]:
            pts=ring(at,-axis*sign,radius)
            pts[:,1]=[skin(x,z)+depth for x,_,z in pts]
            rings.append(pts)
        bend=4.65
        for angle in np.linspace(0,np.pi/2,13):
            h=bend*(1-np.cos(angle))
            center=at+axis*sign*h+outward*(rail_y-bend+bend*np.sin(angle))
            rings.append(ring(center,-axis*sign*np.cos(angle)+outward*np.sin(angle),1.60))
        return rings
    rings=foot(bottom,1)
    slots=[steel]*(len(rings)-1)
    # The moulded sleeve grows directly around the continuous bent tube.
    for s,r,finish in [(7.,1.60,steel),(7.14,1.77,rubber),(7.42,1.87,rubber),
                        (7.78,1.89,rubber),(run-7.78,1.89,rubber),(run-7.42,1.87,rubber),
                        (run-7.14,1.77,rubber),(run-7.,1.60,rubber)]:
        rings.append(ring(bottom+axis*s+outward*rail_y,outward,r))
        slots.append(finish)
    tail=foot(top,-1)[::-1]
    rings.extend(tail)
    slots.extend([steel]*len(tail))
    p=np.array(rings)
    # Ring normals from the actual conformal flanges and bends.
    dc=np.gradient(p,axis=0)
    dr=np.roll(p,-1,axis=1)-np.roll(p,1,axis=1)
    normals=unit(np.cross(dr,dc))
    mid=len(foot(bottom,1))+3
    if np.dot(normals[mid,0],across)<0: normals=-normals
    faces=[]; mats=[]; uv=[]
    for i,mat in enumerate(slots):
        for j in range(nseg):
            k=(j+1)%nseg
            for corners in (((i,j),(i+1,j),(i+1,k)),((i,j),(i+1,k),(i,k))):
                faces.append([a*nseg+b for a,b in corners])
                uv.append([((j+int(b==k))/nseg,a/(len(p)-1)) for a,b in corners])
                mats.append(mat)
    # Back faces are seated inside the pillar. The visible rings share their seam vertices.
    for i in (0,len(p)-1):
        for j in range(1,nseg-1):
            corners=[0,j,j+1] if i==0 else [0,j+1,j]
            faces.append([i*nseg+k for k in corners])
            uv.append([(.5+.5*np.cos(theta[k]),.5+.5*np.sin(theta[k])) for k in corners])
            mats.append(steel)
    verts=p.reshape(-1,3)
    ids=np.array(faces)
    ns=normals.reshape(-1,3)[ids]
    ns[-2*(nseg-2):]=-outward
    tri=verts[ids]
    # FBX coordinates have the opposite handedness to the ship basis.
    reverse=(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])*ns.mean(1)).sum(1)>0
    ids[reverse]=ids[reverse,::-1]
    ns[reverse]=ns[reverse,::-1]
    uv=np.array(uv)
    uv[reverse]=uv[reverse,::-1]
    gap=min(pt[1]-skin(pt[0],pt[2]) for t in np.linspace(7.78,run-7.78,65)
            for pt in ring(bottom+axis*t+outward*rail_y,outward,1.89))
    stats=dict(centresCm=[bottom[[0,2]].tolist(),top[[0,2]].tolist()],distanceBetweenFeetCm=run,
               gripDiameterCm=3.78,gripClearanceSampleMinCm=gap,gripLengthCm=run-15.56,
               endRingInsetCm=.15,addedTriangles=len(ids),boundsCm=[verts.min(0).tolist(),verts.max(0).tolist()])
    assert gap>4 and np.isfinite(ns).all()
    return verts,ids,ns,uv,np.array(mats),stats

def append_values(node,more):
    prop=node.props[0]
    old=fx.value(prop)
    node.props[0]=fx.array(chr(prop[0]),np.concatenate([old,np.asarray(more).ravel()]))
    return len(old)

def main():
    row=json.loads((baseline/"manifest.json").read_bytes())["parts"][key]
    src=baseline/row["fbx"]
    assert hashlib.sha256(src.read_bytes()).hexdigest()==row["sha256"]
    raw=f.batch_models(src,{key})[key]
    v,ids,ns,uv,mats,fit=make_grip(raw)
    doc=fx.read(src)
    g=next(n for n in doc["top"] if n.name=="Objects").one("Geometry")
    vertex=append_values(g.one("Vertices"),v/axes)//3
    faces=ids+vertex
    faces[:,2]=-faces[:,2]-1
    corner=append_values(g.one("PolygonVertexIndex"),faces)
    edges={}
    for i,tri in enumerate(ids):
        for j in range(3):
            edge=tuple(sorted((tri[j],tri[(j+1)%3])))
            edges.setdefault(edge,corner+3*i+j)
    append_values(g.one("Edges"),list(edges.values()))
    layer=g.one("LayerElementNormal")
    normal=append_values(layer.one("Normals"),ns*[1,-1,1])//3
    append_values(layer.one("NormalsIndex"),normal+np.arange(ids.size))
    append_values(g.one("LayerElementMaterial").one("Materials"),mats)
    dp1,dp2=(v[ids[:,i]]-v[ids[:,0]] for i in (1,2))
    du1,du2=(uv[:,i]-uv[:,0] for i in (1,2))
    sign=np.sign(du1[:,0]*du2[:,1]-du1[:,1]*du2[:,0])[:,None]
    tang=(dp1*du2[:,1,None]-dp2*du1[:,1,None])*sign
    tang=unit(tang[:,None,:]-ns*np.sum(ns*tang[:,None,:],axis=2,keepdims=True))
    assert np.isfinite(tang).all()
    for layer in g.kids:
        if layer.name=="LayerElementUV":
            start=append_values(layer.one("UV"),uv)//2
            append_values(layer.one("UVIndex"),start+np.arange(ids.size))
        if layer.name=="LayerElementTangent": append_values(layer.one("Tangents"),tang*[1,-1,1])
        if layer.name=="LayerElementBinormal": append_values(layer.one("Binormals"),np.cross(ns,tang)*[1,-1,1])
    out.mkdir(parents=True,exist_ok=True)
    dst=out/src.name
    dst.write_bytes(fx.write_bytes(doc))
    after=f.batch_models(dst,{key})[key]
    for field in ("V","corners","mat","N"):
        assert np.array_equal(raw[field],after[field][:len(raw[field])])
    for field,values in raw["UV"].items(): assert np.array_equal(values,after["UV"][field][:len(values)])
    assert np.allclose(after["V"][vertex:]*axes,v)
    report=dict(row,baseSha256=row["sha256"],sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),
                triangles=row["triangles"]+len(ids),importWitnessesLocalCm=v[[0,len(v)//2,-1]].tolist(),
                sectionTriangles={s:int((after["mat"]==i).sum()) for i,s in enumerate(row["slots"])})
    (out/"manifest.json").write_text(json.dumps({"parts":{key:report}},indent=2))
    (out/"fit.json").write_text(json.dumps(fit,indent=2))
    print(fit)

if __name__=="__main__":
    main()
