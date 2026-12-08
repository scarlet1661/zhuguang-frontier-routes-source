"""Widen the existing brake on the two MAIN976 nose shoes in ship centimetres."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin950.model import axes, ease, f, fx

ev=here.parents[1]/"Automation/Evidence"
base=ev/"K01NoseSkid976/model"
out=ev/here.name/"model"
key="SM_K01_ForwardShell829"

def area(tri):
    return np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])

def folded_normals(tri,xyz,result,depth,affected,normals):
    """Fair the highlight along a fold while keeping separate normals across it."""
    local=tri[affected]
    d=depth[local]
    for side in (-1,1):
        on_side=result[local[:,0],1]*side>0
        for lo,hi in ((0,.85),(.85,1.75),(1.75,6)):
            sel=on_side & (abs(d.min(1)-lo)<.002) & (abs(d.max(1)-hi)<.002)
            corners=local[sel]
            stations=np.unique(xyz[corners,0])
            if not len(stations):
                continue
            curves=[]
            for drop in (lo,hi):
                ids=np.unique(corners[abs(depth[corners]-drop)<.002])
                order=ids[np.argsort(xyz[ids,0])]
                curves.append(np.column_stack([np.interp(stations,xyz[order,0],result[order,k]) for k in range(3)]))
            # The measured shell carries short ripples in the longitudinal direction.
            # Fit a local tangent over neighbouring sections of this single pressed plate.
            middle=(curves[0]+curves[1])*.5
            weight=np.exp(-.5*((stations[:,None]-stations[None,:])/6.0)**2)
            weight/=weight.sum(1)[:,None]
            centered_x=stations[None,:]-(weight@stations)[:,None]
            tangent=((weight*centered_x)@middle)/((weight*centered_x**2).sum(1)[:,None])
            n=np.cross(tangent,curves[1]-curves[0])
            n*=np.where(n[:,1]*side>=0,1.,-1.)[:,None]
            n/=np.linalg.norm(n,axis=1)[:,None]
            normals[sel]=n[np.searchsorted(stations,xyz[corners,0])]*[1,-1,1]

def main():
    row=json.loads((base/"manifest.json").read_bytes())["parts"][key]
    source=base/row["fbx"]
    assert hashlib.sha256(source.read_bytes()).hexdigest()==row["sha256"]
    mesh=f.batch_models(source,{key})[key]
    assert np.all(mesh["sizes"]==3) and row["pivotCm"]==[0,0,0]
    tri=mesh["corners"].reshape(-1,3)
    xyz=mesh["V"]*axes
    x,y,z=xyz.T
    shoe=np.zeros(len(x),bool)
    shoe[tri[row["originalTriangles"]:]]=True
    profile=np.array([(850,-29),(855,-29.5),(875,-29),(898,-27),(918,-24),(924,-22),
                      (953,-18),(986,-14),(1012,-8),(1035,-1),(1049,5),(1055,9)])
    depth=np.interp(x,*profile.T)-z
    taper=ease(850,875,x)*(1-ease(1039,1055,x))
    result=xyz.copy()
    bands=[]
    # Raise the start of the lit face within the large side sheet. Its toe
    # moves out only slightly; the two lower stations return to the old belly.
    for old_drop,rise,outward in [(0,5.5,0),(.85,-2.4,3.5),(1.75,-2.65,3.1),(6,-1.75,1.2)]:
        use=shoe & np.isclose(depth,old_drop,atol=.001,rtol=0) & (taper>1e-8)
        assert use.sum()>130
        result[use,2]+=rise*taper[use]
        result[use,1]+=np.sign(y[use])*outward*taper[use]
        bands.append(use)
    moved=np.logical_or.reduce(bands)
    assert not moved[tri[:row["originalTriangles"]]].any()
    affected=moved[tri].any(axis=1)
    assert np.all(mesh["mat"][affected]==row["slots"].index("K01_Graphite"))
    before,after=area(xyz[tri[affected]]),area(result[tri[affected]])
    assert np.all((before*after).sum(axis=1)>0)
    # Keep the source corner winding convention, including the FBX axis reflection.
    n=after/np.linalg.norm(after,axis=1)[:,None]
    old_norm=mesh["N"].reshape(-1,3,3)[affected].mean(axis=1)*[1,-1,1]
    assert np.all(np.abs((old_norm*before).sum(axis=1))>1e-8)
    n*=np.sign((old_norm*before).sum(axis=1))[:,None]
    normals=np.repeat((n*[1,-1,1])[:,None,:],3,axis=1)
    folded_normals(tri,xyz,result,depth,affected,normals)
    selected=np.repeat(affected,3)
    doc=fx.read(source)
    geom=next(n for n in doc["top"] if n.name=="Objects").one("Geometry")
    vertices=mesh["V"].copy()
    vertices[moved]=result[moved]/axes
    geom.one("Vertices").props[0]=fx.array("d",vertices.ravel())
    ln=geom.one("LayerElementNormal")
    indices=fx.value(ln.one("NormalsIndex").props[0]).copy()
    direct=fx.value(ln.one("Normals").props[0]).reshape(-1,3)
    extra,remap=np.unique(normals.reshape(-1,3),axis=0,return_inverse=True)
    indices[selected]=len(direct)+remap
    ln.one("NormalsIndex").props[0]=fx.array("i",indices)
    ln.one("Normals").props[0]=fx.array("d",np.concatenate((direct,extra)).ravel())
    out.mkdir(exist_ok=True,parents=True)
    dest=out/source.name
    dest.write_bytes(fx.write_bytes(doc))
    after_mesh=f.batch_models(dest,{key})[key]
    for attr in ("corners","mat","sizes"):
        assert np.array_equal(after_mesh[attr],mesh[attr])
    assert np.array_equal(after_mesh["V"][~moved],mesh["V"][~moved])
    assert np.array_equal(after_mesh["N"][~selected],mesh["N"][~selected])
    assert all(np.array_equal(after_mesh["UV"][k],v) for k,v in mesh["UV"].items())
    # Measure the same two crease stations in the shipped cross section.
    sample=[]
    for side in (-1,1):
        pair=[np.flatnonzero(m & (np.abs(x-953)<.001) & (y*side>0))[0] for m in bands[:2]]
        sample.append(dict(side=side,oldCm=float(np.linalg.norm(np.diff(xyz[pair],axis=0))),
                           newCm=float(np.linalg.norm(np.diff(result[pair],axis=0))),
                           worldBefore=xyz[pair].tolist(),worldAfter=result[pair].tolist()))
    assert abs(sample[0]["newCm"]-sample[1]["newCm"])<.01
    assert 10.8<sample[0]["newCm"]<11.2
    row=dict(row,baseSha256=row["sha256"],sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),sectionAt953=sample)
    (out/"manifest.json").write_text(json.dumps({"parts":{key:row}},indent=2))
    print({"changedVertices":int(moved.sum()),"shadedFaces":int(affected.sum()),"section":sample[1]},flush=True)

if __name__=="__main__":
    main()
