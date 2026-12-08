"""Press twin tapered ribs and a rolled return into the original two moving skins."""
from pathlib import Path
import hashlib, json, sys
import numpy as np
import bpy

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent)]
from K01Mast955 import model as mast
import geometry as src

io=mast.io
out=src.out/"model"
cs,sn=np.cos(np.deg2rad(34)),np.sin(np.deg2rad(34))
closed=np.array([[1,0,0],[0,cs,-sn],[0,sn,cs]])

def edge(x):
    return np.interp(x,[-154,-149,-111,-.4,111,149,154],[436.65,433.7,411.3,390.1,365,363.5,363.3])

def smooth(a,b,t):
    v=np.clip((t-a)/(b-a),0.,1.)
    return v*v*(3.-2.*v)

def cropped_end(p):
    x,y,z=p.T
    # In closed ship coordinates the old rear corner rises to z=-2.5,
    # forming a 17–20 cm rectangular upstand. Fold it down on its existing root.
    base=np.interp(x,[-154,-149,-111,-105],[-23.3,-22.9,-19.9,-19.4])
    above=np.maximum(z-base,0)
    weight=(1.-smooth(-111.,-106.,x))*smooth(-8.,-2.,y-edge(x))
    return above*weight

def form(p,fixed):
    x,y,z=p.T
    h=cropped_end(p)
    q=p.copy()
    q[:,1]-=.20*h
    q[:,2]-=.87*h
    if fixed:return q
    u=abs(x)
    d=edge(x)-y
    # Two swages end completely before the butt joint; progressively narrower
    # toward each tip. The tooling radius rolls the side light over the shoulder.
    taper=smooth(8.,24.,u)*(1.-smooth(89.,103.,u))
    for center in (37.,81.):
        w=2.+3.8*taper
        t=np.clip(abs(d-center)/w,0.,1.)
        q[:,2]-=2.10*taper*(np.cos(np.pi*t)*.5+.5)
    # A continuous, rolled outer hem; formed on the remaining metal of each
    # leaf and tapered out before the centre joint to retain the meeting gap.
    t=np.clip(abs(d-3.0)/3.35,0,1)
    q[:,2]-=1.02*smooth(.8,5.,u)*(.5+.5*np.cos(np.pi*t))
    return q

def bands(polys,axis,levels):
    for level in levels:
        result=[]
        for poly in polys:
            a=axis(poly)-level
            if a.min()>=-1e-7 or a.max()<=1e-7:
                result.append(poly);continue
            sides=[[],[]]
            for j,b in enumerate(a):
                i=j-1
                if b*a[i]<-1e-14:
                    v=poly[i]+(poly[j]-poly[i])*a[i]/(a[i]-b)
                    sides[0].append(v);sides[1].append(v)
                if b>=-1.e-8:sides[0].append(poly[j])
                if b<=1.e-8:sides[1].append(poly[j])
            result.extend(np.asarray(side) for side in sides if len(side)>=3)
        polys=result
    return polys

def build_part(key,r,raw,fixed):
    pivot=np.asarray(r["origin"])
    xf=np.eye(3) if fixed else closed
    orig=io.read_surface(raw,100,pivot)
    m=io.Surface()
    changed=0
    if fixed:
        # The old square ear has a separate upper U strap on the fixed seat.
        # Keep the compression rail and close its end with a short rounded fold.
        xyz,inv=np.unique(np.round(np.asarray(orig.faces)[:,:,:3].reshape(-1,3),2),axis=0,return_inverse=True)
        indices=inv.reshape(-1,3);groups=np.arange(len(xyz))
        for tri in indices:
            ids=groups[tri];groups[np.isin(groups,ids)]=min(ids)
        terminal=[i for i in np.unique(groups) if np.max(xyz[groups==i,0])< -105 and np.min(xyz[groups==i,1])>410 and np.max(xyz[groups==i,2])> -3]
        assert len(terminal)==1
        for tri,f,slot in zip(indices,orig.faces,orig.slots):
            if groups[tri[0]]==terminal[0]:changed+=1
            elif f[:,0].max()<-144 and f[:,1].max()>414:
                # Narrow the last length of the fixed rail away from the rotating
                # leaf. Keep its outboard arris and its attachment in place.
                for a in bands([f],lambda a:a[:,1],[414.,418.,422.,426.,429.]):
                    x,y=a[:,0].copy(),a[:,1].copy()
                    fac=1.-.61*smooth(414.,429.,y)
                    slope=-.61*(smooth(414.,429.,y+.001)-smooth(414.,429.,y-.001))/.002
                    nx=a[:,3]/fac
                    a[:,4]-=nx*(x+152.62)*slope
                    a[:,3]=nx;a[:,3:6]=io.norm(a[:,3:6])
                    a[:,0]=-152.62+(x+152.62)*fac
                    m.add(a,slot)
            else:m.add(f,slot)
        plane=mast.frame(m,np.array([-150.7,438.15,-21.94]),mast.X,mast.Y)
        profile=np.array([[-1.20,-.40],[.25,-.65],[1.35,-.18],[1.48,.55],
                          [1.08,1.16],[-.15,1.62],[-1.36,1.51],[-1.56,.95],[-1.40,.05]])
        plane.loft([-1.71,-1.49,1.04,1.24],[profile*.82,profile,profile,profile*.78],[0]*3)
    for f,slot in zip(orig.faces,orig.slots):
        if fixed:break
        q=f.copy()
        q[:,:3]=(q[:,:3]-pivot)@xf.T+pivot
        q[:,3:6]=q[:,3:6]@xf.T
        if fixed and (np.min(q[:,0])>-106 or np.max(q[:,1])<397):
            m.add(f,slot);continue
        sign=-1 if "AftCover" in r["sourcePath"] or fixed else 1
        xx=[-111,-106] if fixed else sorted(sign*np.array([.8,5.,8.,12.,17.,23.,89.,95.,100.,103.,106.,111.]))
        polys=bands([q],lambda a:a[:,0],xx)
        output=[]
        for poly in polys:
            dlevels=[-2.,0.,1.2,3.,4.8,6.35,8.]
            if not fixed and abs(poly[:,0].mean())<104:
                for center in (37.,81.):
                    dlevels.extend(center+np.array([-5.8,-4.5,-3.,-1.6,0.,1.6,3.,4.5,5.8]))
            output+=bands([poly],lambda a:edge(a[:,0])-a[:,1],dlevels)
        if all(np.max(abs(form(a[:,:3],fixed)-a[:,:3]))<1e-7 for a in output):
            m.add(f,slot);continue
        changed+=1
        for a in output:
            p=a[:,:3].copy()
            # Transform imported custom normals by the gradient of the same die.
            j=np.stack([(form(p+b,fixed)-form(p-b,fixed))/.002 for b in np.eye(3)*.001],axis=2)
            normals=np.linalg.solve(j.transpose(0,2,1),a[:,3:6,None])[:,:,0]
            a[:,3:6]=io.norm(normals)@xf
            a[:,:3]=(form(p,fixed)-pivot)@xf+pivot
            m.add(a,slot)
    if not changed:return
    name="batch_003_"+key
    io.ORIGINS[name]=pivot
    slots={s:mast.stair.hinge.material(int(s[-4:])) for s in raw["slots"]}
    return io.register(name,m,slots,list(raw["UV"]),digest,dict(formedSourceFaces=changed))

if __name__=="__main__":
    out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE,io.ASSET=out,"/Game/Wayfarer"
    digest=hashlib.sha256(src.fbx.read_bytes()).hexdigest()
    rows=dict(src.rows)
    rows["part_00719"]=next(r for r in src.read(src.lab/"SourceData/import-manifest.json")["parts"] if r["id"]=="part_00719")
    raw=src.k1_fbx.batch_models(src.fbx,set(rows))
    result={}
    for key,r in rows.items():
        a=build_part(key,r,raw[key],key=="part_00719")
        if a:result[a["part"]]=a
    assert all("batch_003_part_"+k in result for k in ("00695","00710","00709","00719"))
    (out/"manifest.json").write_text(json.dumps(dict(parts=result),indent=2))
    print("Formed parts",[(k,v["triangles"]) for k,v in result.items()])
