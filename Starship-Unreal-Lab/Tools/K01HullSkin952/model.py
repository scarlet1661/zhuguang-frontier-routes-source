"""Set the numbered side skin onto a single plane between the jamb and nose."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin950.model import axes,ease,f,fx,model,part,output as baseline

out=baseline.parents[1]/"K01HullSkin952/model"
sx,sz=-.0718,-.0035

def fit(x,z):
    # Plane through the rear and forward limits of the original painted side,
    # with the small vertical rake of the sheet at the boarding jamb.
    return 361.17+sx*(x-153.)+sz*(z-150.)

def weight(x,z):
    # Blend back to the forward sheet before its port rather than making a
    # raised annulus around the cutout. The port rim starts beyond this run.
    return (ease(153.2,177.,x)*(1-ease(532.,580.,x))*ease(8,61,z)
            *(1-ease(302.,313.,z)))

def make():
    source=baseline/(part+".fbx")
    before=json.loads((baseline/"check.json").read_bytes())
    assert hashlib.sha256(source.read_bytes()).hexdigest()==before["sha256"]
    m=f.batch_models(source,{part})[part]
    pivot=np.array(json.loads((model/"manifest.json").read_bytes())["parts"][part]["pivotCm"])
    world=m["V"]*axes+pivot
    x,y,z=world.T
    corners=m["corners"]
    owner=np.asarray(m["slots"])[np.repeat(m["mat"],m["sizes"])]
    side=owner=="mat_k01starboardhull"
    owned=np.zeros(len(world),bool)
    owned[corners[side]]=True
    w=weight(x,z)*owned*(y>277.)
    # Trim inward up to the original roof slope. The contact fillet has
    # continuous tangents, so the roof never has to bend back toward the side.
    gap=y-fit(x,z)
    fillet=1.6
    section=np.clip((gap+fillet)/(2*fillet),0,1)
    cut=np.where(gap>=fillet,gap,fillet*section**2)
    delta=-cut
    moved=(w>0.)&(cut>0.)
    assert not np.intersect1d(corners[~side],np.flatnonzero(moved)).size
    new=m["V"].copy()
    new[moved,1]+=w[moved]*delta[moved]/axes[1]
    # One extremely narrow source triangle traverses the shoulder fillet
    # lengthwise. Keep its intermediate corner on the chord representable
    # by that triangle; carry the correction across any duplicated UV corners.
    tri=corners.reshape(-1,3)
    def area_norm(pts,faces):
        a,b,c=pts[faces].transpose((1,0,2))
        return np.cross(b-a,c-a)
    faces=tri[np.any(moved[tri],axis=1)]
    xyz=new*axes+pivot
    winding=np.einsum("ij,ij->i",area_norm(world,faces),area_norm(xyz,faces))
    for ids3 in faces[winding<=0]:
        left,middle,right=ids3[np.argsort(x[ids3])]
        assert abs(gap[middle])<2*fillet and not (section[middle]==1 and w[middle]==1)
        t=(x[middle]-x[left])/(x[right]-x[left])
        between=(1-t)*xyz[left]+t*xyz[right]
        correction=between[1]+sz*(z[middle]-between[2])-xyz[middle,1]
        assert abs(correction)<1.
        copies=np.all(np.isclose(world,world[middle],rtol=0,atol=1e-5),axis=1)
        assert np.all((w[copies]>0)&owned[copies])
        assert not np.intersect1d(corners[~side],np.flatnonzero(copies)).size
        moved[copies]=True
        new[copies,1]+=correction/axes[1]
    ids=corners[side & moved[corners]]
    selected=side & moved[corners]
    n=m["N"][selected]*[1,-1,1]
    h=.03
    wx=(weight(x[ids]+h,z[ids])-weight(x[ids]-h,z[ids]))/(2*h)
    wz=(weight(x[ids],z[ids]+h)-weight(x[ids],z[ids]-h))/(2*h)
    d,wc=delta[ids],w[ids]*section[ids]
    n[:,0]=n[:,0]*(1-wc)-n[:,1]*(wx*d+sx*wc)
    n[:,2]=n[:,2]*(1-wc)-n[:,1]*(wz*d+sz*wc)
    n/=np.linalg.norm(n,axis=1)[:,None]
    norm=n*[1,-1,1]
    doc=fx.read(source)
    mesh=next(o for o in doc["top"] if o.name=="Objects").one("Geometry")
    mesh.one("Vertices").props[0]=fx.array("d",new.ravel())
    layer=mesh.one("LayerElementNormal")
    ind=fx.value(layer.one("NormalsIndex").props[0])
    direct=fx.value(layer.one("Normals").props[0]).reshape(-1,3)
    extra,remap=np.unique(norm,axis=0,return_inverse=True)
    ind[selected]=len(direct)+remap
    layer.one("NormalsIndex").props[0]=fx.array("i",ind)
    layer.one("Normals").props[0]=fx.array("d",np.concatenate((direct,extra)).ravel())
    out.mkdir(parents=True,exist_ok=True)
    path=out/source.name
    path.write_bytes(fx.write_bytes(doc))
    after=f.batch_models(path,{part})[part]
    assert np.array_equal(after["corners"],corners) and np.array_equal(after["mat"],m["mat"])
    assert np.array_equal(after["V"][~moved],m["V"][~moved])
    assert np.array_equal(after["N"][~selected],m["N"][~selected])
    assert all(np.array_equal(after["UV"][k],v) for k,v in m["UV"].items())
    core=(w==1)&(section==1)
    xyz=after["V"]*axes+pivot
    distance=(xyz[:,1]-fit(x,z))/np.linalg.norm((sx,1,sz))
    flat_tri=np.all(core[tri],axis=1)
    assert flat_tri.sum()>140 and max(abs(distance[core]))<1e-8
    faces=tri[np.any(moved[tri],axis=1)]
    old_a,new_a=area_norm(world,faces),area_norm(xyz,faces)
    assert np.all(np.einsum("ij,ij->i",old_a,new_a)>0)
    witness=np.argmax(abs(w*delta)*core)
    (out/"witness.json").write_text(json.dumps((xyz[witness]-pivot).tolist()))
    metrics=dict(fbx=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),source=before["sha256"],
                 triangles=len(m["mat"]),planarTriangles=int(flat_tri.sum()),planarVertices=int(core.sum()),
                 originalMaxDistanceCm=float(max(abs(delta[core]))/np.linalg.norm((sx,1,sz))),
                 finalMaxDistanceCm=float(max(abs(distance[core]))),movedVertices=int(moved.sum()))
    (out/"check.json").write_text(json.dumps(metrics,indent=2))
    return metrics

if __name__=="__main__":
    print(make())
