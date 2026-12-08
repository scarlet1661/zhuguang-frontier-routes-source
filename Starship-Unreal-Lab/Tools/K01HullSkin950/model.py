"""Fair the small upper jamb landing into the numbered sheet in ship centimetres."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

lab=Path(__file__).resolve().parents[2]
art=lab.parent/"Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
sys.path[:0]=[str(art/"candidate-port-section-p0/source"),str(art/"source-hard-surface-p1")]
import k1_fbx as f
import k6_fbxio as fx

part="part_02484"
model=lab/"Automation/Evidence/K01VentBay936/model"
stock=lab/"Tools/K01Roof840r1/model"
output=lab/"Automation/Evidence/K01HullSkin950/model"
axes=np.array([100.,-100.,100.])

def load(folder):
    row=json.loads((folder/"manifest.json").read_bytes())["parts"][part]
    path=folder/row["fbx"]
    assert hashlib.sha256(path.read_bytes()).hexdigest()==row["sha256"]
    return path,row,f.batch_models(path,{part})[part]

def ease(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)

def make():
    source,row,m=load(model)
    _,stockrow,clean=load(stock)
    pivot=row["pivotCm"]
    xyz=m["V"]*axes+pivot
    ct=f.triangles(clean)
    ref=(clean["V"]*axes+stockrow["pivotCm"])[clean["corners"][ct]]
    allowed=np.isin(np.asarray(clean["slots"])[np.repeat(clean["mat"],clean["sizes"]-2)],
                    ["mat_k01starboardhull","mat_0239"])
    lo,hi=ref.min(1),ref.max(1)
    ref=ref[allowed&(lo[:,0]<221)&(hi[:,0]>99)&(lo[:,2]<316)&(hi[:,2]>222)&(hi[:,1]>321)]
    a,b,c=ref[:,0],ref[:,1]-ref[:,0],ref[:,2]-ref[:,0]
    det=b[:,0]*c[:,2]-b[:,2]*c[:,0]
    ok=np.abs(det)>1.e-6
    a,b,c,det=a[ok],b[ok],c[ok],det[ok]
    def sheet(x,z):
        x2,z2=x[:,None]-a[:,0],z[:,None]-a[:,2]
        u=(x2*c[:,2]-z2*c[:,0])/det
        v=(b[:,0]*z2-b[:,2]*x2)/det
        h=np.where((u>=-.00001)&(v>=-.00001)&(u+v<=1.00001),a[:,1]+u*b[:,1]+v*c[:,1],-1000).max(1)
        assert np.all(h>290),(float(h.min()),x[h.argmin()],z[h.argmin()])
        return h
    # Fit the line where the existing frame intersects the side panel.
    zs=np.array([240,247,253,259,265,271,277,283,287,292,297])
    edges=[153,151.25,149.5,146.75,144.25,140,135.25,129.25,123.75,118,108.75]
    edge=np.polyfit(zs-270,edges,3)
    def formed(x,z):
        # Round the upper fold of the original, unstamped skin. Blend the
        # concave junction outboard, leaving the visible outer door frame intact.
        support=sum(w*sheet(x,z+d) for d,w in [(-6,1),(-3,4),(0,6),(3,4),(6,1)])/16
        slope=1.4-1.1*ease(247,288,z)
        d=(x-np.polyval(edge,z-270))*slope
        radius=11.
        lip=np.maximum(-d,0.)+np.maximum(radius-np.abs(d),0.)**2/(4.*radius)
        return support+(lip-.12*np.maximum(-d,0.))*ease(-13.,-4.,d)
    x,y,z=xyz.T
    region=ease(109.,124.,x)*(1.-ease(184.,207.,x))*ease(239.,257.,z)*(1.-ease(292.,301.,z))
    verts=np.flatnonzero((region>0)&(y>324)&(y<381))
    base=sheet(x[verts],z[verts])
    verts=verts[np.abs(base-y[verts])<1.4]
    X,Z=x[verts],z[verts]
    weight=region[verts]
    target=formed(X,Z)
    dy=weight*(target-y[verts])
    assert abs(dy).max()<8 and len(verts)>20
    new_v=m["V"].copy()
    new_v[verts,1]+=dy/axes[1]
    step=.2
    dx=(formed(X+step,Z)-formed(X-step,Z))/(2*step)
    dz=(formed(X,Z+step)-formed(X,Z-step))/(2*step)
    normalise=lambda n: n/np.linalg.norm(n,axis=1)[:,None]
    surface=normalise(np.column_stack([-dx,np.ones(len(X)),-dz]))
    # Carry the frame's measured change of tangent through the whole scarf.
    # The pressed source has irregular triangle spacing at the paint boundary.
    # One continuous normal fan avoids two unrelated highlight endpoints there.
    d=X-np.polyval(edge,Z-270)
    roof=ease(274.,298.,Z)
    sheet_n=normalise(np.column_stack([np.zeros_like(X),1.-.35*roof,.012+.75*roof]))
    frame_n=normalise(np.column_stack([
        np.interp(Z,zs,[.80,.79,.75,.69,.64,.57,.38,.33,.25,.18,.10]),
        np.interp(Z,zs,[.59,.58,.58,.61,.65,.72,.84,.77,.60,.50,.51]),
        np.interp(Z,zs,[.15,.22,.31,.38,.40,.39,.37,.52,.74,.85,.85])]))
    reach=(1.-ease(-8.,31.,d))[:,None]
    fan=normalise(sheet_n*(1.-reach)+frame_n*reach)
    mask=(ease(-18.,-6.,d)*(1.-ease(32.,63.,d)))[:,None]
    normals=normalise(surface*(1.-mask)+fan*mask)
    old_n=m["N"]
    targets=np.zeros_like(xyz);targets[verts]=normals*[1,-1,1]
    weights=np.zeros(len(xyz));weights[verts]=weight
    corners=m["corners"]
    owner=np.asarray(m["slots"])[np.repeat(m["mat"],m["sizes"])]
    chosen=(weights[corners]>0)&np.isin(owner,["mat_k01starboardhull","K01_Ivory"])&(old_n[:,1]<-.32)
    mixed=old_n[chosen]*(1-weights[corners[chosen],None])+targets[corners[chosen]]*weights[corners[chosen],None]
    mixed/=np.linalg.norm(mixed,axis=1)[:,None]
    doc=fx.read(source);geom=next(n for n in doc["top"] if n.name=="Objects").one("Geometry")
    geom.one("Vertices").props[0]=fx.array("d",new_v.ravel())
    layer=geom.one("LayerElementNormal")
    old=fx.value(layer.one("Normals").props[0]).reshape(-1,3)
    if fx.value(layer.one("ReferenceInformationType").props[0])==b"IndexToDirect":
        ind=fx.value(layer.one("NormalsIndex").props[0])
        extra,idx=np.unique(mixed,axis=0,return_inverse=True)
        ind[chosen]=len(old)+idx
        layer.one("NormalsIndex").props[0]=fx.array("i",ind)
        new=np.concatenate([old,extra])
    else:
        assert np.array_equal(old,old_n)
        new=old.copy();new[chosen]=mixed
    layer.one("Normals").props[0]=fx.array("d",new.ravel())
    output.mkdir(parents=True,exist_ok=True)
    dest=output/source.name
    dest.write_bytes(fx.write_bytes(doc))
    result=f.batch_models(dest,{part})[part]
    assert np.array_equal(result["corners"],corners) and np.array_equal(result["mat"],m["mat"])
    assert np.array_equal(result["N"][~chosen],old_n[~chosen]) and np.allclose(result["N"][chosen],mixed)
    assert np.array_equal(result["V"],new_v)
    assert all(np.array_equal(result["UV"][k],m["UV"][k]) for k in m["UV"])
    info=dict(vertices=len(verts),corners=int(chosen.sum()),minShiftCm=float(dy.min()),maxShiftCm=float(dy.max()),
              source=row["sha256"],sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),fbx=str(dest))
    (output/"check.json").write_text(json.dumps(info,indent=2))
    (output/"witness.json").write_text(json.dumps((new_v[verts[np.argmax(dy)]]*axes).tolist()))
    return info

if __name__=="__main__":
    print(make())
