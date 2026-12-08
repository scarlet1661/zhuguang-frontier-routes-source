"""Form the boarding-side shoulder end and a fitted underside to the threshold."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
import bpy
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent)]
from section import islands
from locate import g,ev,out,orig,inventory,read
from K01Mast955 import model as mast
from K01Belly966.model import bands,smooth
io=mast.io

def skin_table(tris):
    # Find the outer skin at the same longitudinal station as the pressing.
    a,b,c=tris.transpose(1,0,2);u=b-a;v=c-a
    de=u[:,0]*v[:,2]-u[:,2]*v[:,0];ok=abs(de)>1e-7;de=np.where(ok,de,1.)
    stations=np.arange(-281.,-159.,1.)
    ys=[]
    for x in stations:
        h=((x-a[:,0])*v[:,2]+a[:,2]*v[:,0])/de
        j=(-a[:,2]*u[:,0]-(x-a[:,0])*u[:,2])/de
        ys.append(max((a[:,1]+u[:,1]*h+v[:,1]*j)[ok&(h>=0)&(j>=0)&(h+j<=1)]))
    return stations,ys

def shoulder_piece():
    key="part_02488";_,r,_=inventory()[key];base=Path(r["fbx"])
    assert hashlib.sha256(base.read_bytes()).hexdigest()==r["sha256"]
    pivot=np.array(r["pivotCm"]);raw=g.k1_fbx.batch_models(base,{key})[key]
    stock=io.read_surface(raw,100,pivot)
    faces=np.asarray(stock.faces);cc=islands(faces[:,:,:3]);slots=np.asarray(stock.slots)
    rail,frame,wall=cc[[30649,22507,29542]]
    assert [sum(cc==i) for i in (rail,frame,wall)]==[996,2488,9374]
    xx,yy=skin_table(faces[cc==wall,:,:3])
    def warp(p,lower):
        x,y,z=p.T
        w=smooth(-279.,-193.,x) if lower else smooth(-261.,-184.,x)*(1-smooth(19.,76.,z))
        target=np.interp(x,xx,yy)
        q=p.copy()
        if lower:
            q[:,1]=target+(y-target)*(1-.956*w)-2.45*w
            q[:,2]=z*(1-.77*w)+1.75*w
        else:
            # Only tuck the outside skin and lower return. Preserve the inside
            # of the upright and its fitted foot against the shoulder.
            proud=y-target
            q[:,1]-=w*(np.maximum(proud-1.75,0)*.91)
        return q
    new=io.Surface();affected=0
    for f,s,label in zip(faces,slots,cc):
        lower=label==rail
        if label not in (rail,frame) or f[:,0].max()<=-279 or (not lower and f[:,2].min()>=76):
            new.add(f,s);continue
        pieces=bands([f],lambda a:a[:,0],np.arange(-279,-164,3.))
        if not lower:pieces=bands(pieces,lambda a:a[:,2],np.arange(18,77,5.))
        for a in pieces:
            p=a[:,:3].copy()
            pos=warp(p,lower)
            if np.max(abs(pos-p))>1e-7:
                jac=np.stack([(warp(p+v,lower)-warp(p-v,lower))/.002 for v in np.eye(3)*.001],axis=2)
                a[:,3:6]=io.norm(np.linalg.solve(jac.transpose(0,2,1),a[:,3:6,None])[:,:,0])
                a[:,:3]=pos;affected+=1
            # Fold the ivory finish around the local shoe. The dark underside
            # ends on a transverse break underneath, before the rail turns in.
            # Otherwise the old graphite end-cap becomes a black spear across
            # the paint as the two surfaces turn tangent.
            finish=6 if lower and s==4 and p[:,0].min()>=-252.-1e-6 else s
            new.add(a,finish)
    live=read(ev/"K01HullSkin941/assets/e464549cd9a8/reopen.json")[key]
    assert live["triangles"]==r["triangles"] and live["slots"]==r["slots"]
    io.ASSET=live["asset"].split("/Meshes/")[0];io.ORIGINS[key]=pivot
    return io.register(key,new,dict(zip(live["slots"],live["materials"])),list(raw["UV"]),r["sha256"],
                       dict(changedSurfacePatches=affected))

def sill():
    part="part_01125";r=orig[part];key="batch_005_"+part
    f=g.lab/"SourceData/FBX"/r["fbx"];raw=g.k1_fbx.batch_models(f,{part})[part]
    assert len(g.k1_fbx.triangles(raw))==2
    # The installed threshold spans y=322..350. Its underside is z=-16.
    # Both ends turn inside that outline and the top flange seats into it.
    new=io.Surface()
    cross=np.array([[329.8,-15.38],[348.7,-15.38],[349.3,-15.72],
                    [349.5,-16.11],[349.31,-16.68],[348.65,-17.26],
                    [347.5,-17.62],[331.3,-17.62],[330.15,-17.18],[329.8,-16.63]])
    # Leave the moving stair its full central sweep. The solid stock sill
    # already spans the opening; only its two corner returns need a flange.
    for center in (-110.75,110.75):
        rings=[]
        for dx in (-7.5,-7.,-6.,-4.5,-3.,3.,4.5,6.,7.,7.5):
            w=smooth(3.,7.5,np.array(abs(dx)))
            prof=cross.copy()
            prof[:,0]=337+(prof[:,0]-337)*(1-.50*w)
            prof[:,1]=-15.38+(prof[:,1]+15.38)*(1-.52*w)
            rings.append(np.column_stack((np.full(len(prof),center+dx/3.),prof)))
        for a,b in zip(rings,rings[1:]):
            for j in range(len(a)):
                k=(j+1)%len(a);q=[a[j],a[k],b[k],b[j]]
                outward=np.cross(b[j]-a[j],a[k]-a[j])
                io.stern.facet(new,q,outward,0)
        for ring,normal in ((rings[0],-mast.X),(rings[-1],mast.X)):
            io.stern.facet(new,ring.tolist(),normal,0)
    io.ASSET="/Game/Wayfarer";io.ORIGINS[key]=np.zeros(3)
    return io.register(key,new,{"mat_0123":mast.stair.hinge.material(123)},list(raw["UV"]),
                       hashlib.sha256(f.read_bytes()).hexdigest(),dict(oldTipY=417.,newMaxY=349.5))

if __name__=="__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE=out/"model";io.HERE.mkdir(parents=True,exist_ok=True)
    rows=[shoulder_piece(),sill()]
    (io.HERE/"manifest.json").write_text(json.dumps({"parts":{r["part"]:r for r in rows}},indent=2))
