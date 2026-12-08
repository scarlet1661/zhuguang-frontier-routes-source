"""Seat the existing broad nose fold against the surveyed shell in ship centimetres."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin950.model import axes,ease,f,fx
from K01NoseFold977.model import area

ev=here.parents[1]/"Automation/Evidence"
previous=ev/"K01NoseFold977/model"
out=ev/here.name/"model"
key="SM_K01_ForwardShell829"


class Flank:
    """Outermost installed casting at the requested X and Z, before the shoe."""
    def __init__(self,tri,side,*,z_range=(-60,32)):
        p=tri.copy()
        p[:,:,1]*=side
        keep=(p[:,:,0].max(1)>=849)&(p[:,:,0].min(1)<=1056)&(p[:,:,1].max(1)>120)&(p[:,:,2].min(1)<z_range[1])&(p[:,:,2].max(1)>z_range[0])
        self.p=p[keep]
        self.low=self.p[:,:,[0,2]].min(1)-.0004
        self.high=self.p[:,:,[0,2]].max(1)+.0004

    def at(self,x,z):
        q=np.array([x,z])
        a,b,c=self.p[((self.low<=q)&(self.high>=q)).all(1)].transpose(1,0,2)
        u,v=b-a,c-a
        det=u[:,0]*v[:,2]-u[:,2]*v[:,0]
        ok=abs(det)>1e-7
        a,u,v,det=a[ok],u[ok],v[ok],det[ok]
        dx,dz=x-a[:,0],z-a[:,2]
        m=(dx*v[:,2]-dz*v[:,0])/det
        n=(u[:,0]*dz-u[:,2]*dx)/det
        hit=(m>=-.0004)&(n>=-.0004)&(m+n<=1.0004)
        if not hit.any():
            raise ValueError(("missing hull",x,z))
        return float((a[:,1]+u[:,1]*m+v[:,1]*n)[hit].max())


def fold(xyz,tri,row):
    # MAIN976 gives the longitudinal stations before the broad MAIN977 crease.
    ref=ev/"K01NoseSkid976/model"
    initial=f.batch_models(ref/row["fbx"],{key})[key]
    assert np.array_equal(initial["corners"],tri.ravel())
    orig=initial["V"]*axes
    x,y,z=orig.T
    stations=np.array([(850,-29),(855,-29.5),(875,-29),(898,-27),(918,-24),(924,-22),
                       (953,-18),(986,-14),(1012,-8),(1035,-1),(1049,5),(1055,9)])
    bend=np.interp(x,*stations.T)
    base=np.interp(x,[850,920,985,1035,1055],[-44,-43,-35,-29,-26])
    target=xyz.copy()
    owner=np.full(len(x),-1)
    sections=[]
    checks=[]
    for side,shoe in zip((-1,1),row["shoes"],strict=True):
        subset=np.unique(tri[shoe["first"]:shoe["first"]+shoe["triangles"]])
        cast=Flank(xyz[tri[:row["originalTriangles"]]],side)
        grid=[]
        for j,h in enumerate((bend,bend-.85,bend-1.75,bend-6,(bend-6)*.45+base*.55,base)):
            ids=subset[abs(z[subset]-h[subset])<.001]
            ids=ids[np.argsort(x[ids])]
            assert len(np.unique(x[ids]))==len(ids)
            if grid:
                assert np.array_equal(x[grid[0]],x[ids])
            grid.append(ids)
            owner[ids]=j
        grid=np.array(grid).T
        for ids in grid:
            first,toe,small,lower,under,land=ids
            xx=float(x[first])
            w=ease(850,873,xx)*(1-ease(1034,1055,xx))
            if w<=1e-8:
                continue
            upper_y=side*xyz[first,1]
            upper_z=xyz[first,2]
            # A 10.1 cm vertical drop retains the width even as the outer lip
            # turns in. Adjust the rake at the nose where the stock stands proud.
            old_drop=upper_z-xyz[toe,2]
            drop=old_drop+(10.1-old_drop)*w
            target[toe,2]=upper_z-drop
            target[small,2]=target[toe,2]-(xyz[toe,2]-xyz[small,2])
            end_y=upper_y-4.35
            for t in (.25,.5,.75,1.):
                stock=cast.at(xx, upper_z-t*drop)
                end_y=max(end_y, upper_y+(stock+1.-upper_y)/t)
            # At a termination the earlier flared lip must not reappear.
            terminal_y=min(upper_y,xyz[toe,1]*side)
            toe_y=terminal_y*(1-w)+end_y*w
            toe_y=max(toe_y,cast.at(xx,target[toe,2])+.75)
            target[toe,1]=side*toe_y
            # Follow the actual casting below the broad chamfer. Reduce its
            # stand-off down the return instead of leaving a second kicked lip.
            for i in (small,lower,under):
                depth=(target[toe,2]-target[i,2])/(target[toe,2]-target[land,2])
                # Carry the underturn continuously to the existing belly landing.
                # The exponent gives the return a softer start at the toe.
                desired=toe_y+(side*xyz[land,1]-toe_y)*depth**1.18
                end_profile=min(xyz[i,1]*side,upper_y)
                target[i,1]=side*max(cast.at(xx,target[i,2])+.78,end_profile*(1-w)+desired*w)
            if 874<xx<1035:
                gap=min((1-t)*upper_y+t*toe_y-cast.at(xx,upper_z-t*drop) for t in np.linspace(0,1,9))
                checks.append([xx,side,gap,toe_y-upper_y])
            if abs(xx-953)<.001:
                pair=[first,toe]
                sections.append(dict(side=side,oldCm=float(np.linalg.norm(np.diff(xyz[pair],axis=0))),
                                 newCm=float(np.linalg.norm(np.diff(target[pair],axis=0))),
                                 worldBefore=xyz[pair].tolist(),worldAfter=target[pair].tolist(),
                                 previousOutsetCm=side*(xyz[toe,1]-xyz[first,1]),newOutsetCm=toe_y-upper_y))
    return target,owner,sections,np.array(checks)


def main():
    row=json.loads((previous/"manifest.json").read_bytes())["parts"][key]
    source=previous/row["fbx"]
    assert hashlib.sha256(source.read_bytes()).hexdigest()==row["sha256"]
    m=f.batch_models(source,{key})[key]
    xyz=m["V"]*axes
    tri=m["corners"].reshape(-1,3)
    target,owner,sections,checks=fold(xyz,tri,row)
    moved=np.any(abs(target-xyz)>1e-8,axis=1)
    changed=moved[tri].any(1)
    assert not changed[:row["originalTriangles"]].any()
    assert np.all(m["mat"][changed]==row["slots"].index("K01_Graphite"))
    corners=tri[changed]
    oldarea,newarea=area(xyz[corners]),area(target[corners])
    assert np.all((oldarea*newarea).sum(1)>0)
    n=newarea/np.linalg.norm(newarea,axis=1)[:,None]
    direction=m["N"].reshape(-1,3,3)[changed].mean(1)*[1,-1,1]
    n*=np.sign((oldarea*direction).sum(1))[:,None]
    ns=np.repeat(n[:,None,:],3,axis=1)
    # Keep the geometric rolls in section; blend their normals longitudinally.
    rows=owner[corners]
    for side in (-1,1):
        for j in range(5):
            sel=(xyz[corners[:,0],1]*side>0)&(rows.min(1)==j)&(rows.max(1)==j+1)
            local=corners[sel]
            if len(local)==0:continue
            stations=np.unique(xyz[local,0])
            curves=[]
            for k in (j,j+1):
                idx=np.unique(local[owner[local]==k])
                idx=idx[np.argsort(xyz[idx,0])]
                curves.append(np.stack([np.interp(stations,xyz[idx,0],target[idx,i]) for i in range(3)],axis=-1))
            mid=(curves[0]+curves[1])/2
            wt=np.exp(-.5*((stations[:,None]-stations[None,:])/5.5)**2)
            wt/=wt.sum(1)[:,None]
            dx=stations[None,:]-(wt@stations)[:,None]
            tangent=((wt*dx)@mid)/((wt*dx**2).sum(1)[:,None])
            norms=np.cross(tangent,curves[1]-curves[0])
            norms*=np.where(norms[:,1]*side>=0,1.,-1.)[:,None]
            norms/=np.linalg.norm(norms,axis=1)[:,None]
            ns[sel]=norms[np.searchsorted(stations,xyz[local,0])]
    doc=fx.read(source)
    g=next(t for t in doc["top"] if t.name=="Objects").one("Geometry")
    verts=m["V"].copy()
    verts[moved]=target[moved]/axes
    g.one("Vertices").props[0]=fx.array("d",verts.ravel())
    layer=g.one("LayerElementNormal")
    direct=fx.value(layer.one("Normals").props[0]).reshape(-1,3)
    ids=fx.value(layer.one("NormalsIndex").props[0]).copy()
    extra,remap=np.unique((ns*[1,-1,1]).reshape(-1,3),axis=0,return_inverse=True)
    ids[np.repeat(changed,3)]=len(direct)+remap
    layer.one("NormalsIndex").props[0]=fx.array("i",ids)
    layer.one("Normals").props[0]=fx.array("d",np.r_[direct,extra].ravel())
    out.mkdir(parents=True,exist_ok=True)
    dest=out/source.name
    dest.write_bytes(fx.write_bytes(doc))
    baked=f.batch_models(dest,{key})[key]
    for k in ("corners","sizes","mat","slots"):
        assert np.array_equal(m[k],baked[k])
    assert np.array_equal(m["V"][~moved],baked["V"][~moved]) and np.array_equal(m["N"][np.repeat(~changed,3)],baked["N"][np.repeat(~changed,3)])
    assert all(np.array_equal(baked["UV"][k],a) for k,a in m["UV"].items())
    assert len(sections)==2 and all(10.4<s["newCm"]<11.1 and s["newOutsetCm"]<0 for s in sections)
    assert checks[:,2].min()>.2
    result=dict(row,baseSha256=row["sha256"],sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),sectionAt953=sections,
                profileChecks=dict(stations=len(checks),minGapCm=float(checks[:,2].min()),
                                   peakOutsetCm=float(checks[:,3].max()),movedVertices=int(moved.sum())))
    (out/"manifest.json").write_text(json.dumps({"parts":{key:result}},indent=2))
    print(sections[1],result["profileChecks"])

if __name__=="__main__":
    main()
