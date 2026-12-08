"""Fair the fixed jamb skin into the existing rail; keep the shoe and its sole intact."""
from pathlib import Path
import json
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01JambShoe889.model.build import prior,KEY,find_group,smooth,assembly,site,actual_ring

BASE='K01JambShoe889'
OUT=TOOLS.parent/'Automation/Evidence'/HERE.parent.name

def edge_key(a,b):
    u,v=tuple(a[:3].round(4)),tuple(b[:3].round(4))
    return (u,v) if u<v else (v,u)

def subdivide(f,s,offset):
    # Split the same marked edge in both incident triangles, retaining UV seams.
    for level in range(8):
        p=f[:,:,:3];lo=p.min(1);hi=p.max(1)
        local=(hi[:,0]>118)&(lo[:,0]<156)&(hi[:,2]>18)&(lo[:,2]<90)&(hi[:,1]>352)
        marks=set()
        for tri in f[local]:
            if max(offset(q[:3]) for q in [*tri,tri.mean(0),*(.5*(tri+np.roll(tri,1,axis=0)))])<.035:
                continue
            for j,k in ((0,1),(1,2),(2,0)):
                a,b=tri[j],tri[k]
                if abs(a[0]-b[0])>5.5 or abs(a[2]-b[2])>7.5:
                    marks.add(edge_key(a,b))
        if not marks:return f,s
        # Only incident rings around the selected cell need to be examined.
        reach=local|((hi[:,0]>105)&(lo[:,0]<175)&(hi[:,2]>5)&(lo[:,2]<112)&(hi[:,1]>340))
        faces=list(f[~reach]);mats=list(s[~reach])
        for tri,mat in zip(f[reach],s[reach]):
            flags=[edge_key(tri[j],tri[(j+1)%3]) in marks for j in range(3)]
            n=sum(flags)
            if n==0:
                faces.append(tri);mats.append(mat);continue
            k=flags.index(True) if n==1 else (flags.index(False)+1)%3 if n==2 else 0
            a,b,c=np.roll(tri,-k,axis=0)
            ab=(a+b)*.5;bc=(b+c)*.5;ca=(c+a)*.5
            if n==1:new=[[a,ab,c],[ab,b,c]]
            elif n==2:new=[[a,ab,c],[ab,bc,c],[ab,b,bc]]
            else:new=[[a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]]
            faces.extend(new);mats.extend([mat]*len(new))
        f,s=np.asarray(faces),np.asarray(mats)
    raise RuntimeError('Jamb subdivision did not converge')

def main():
    mesh,row,uv=prior.load(BASE,KEY)
    f=np.array(mesh.faces);s=np.asarray(mesh.slots);p=f[:,:,:3];g=prior.islands(p)
    post=find_group(p,g,lambda lo,hi:abs(hi[0]-156)<.2 and lo[0]<-170 and lo[1]>330 and hi[2]>300)
    rail=find_group(p,g,lambda lo,hi:abs(lo[0]-125)<.01 and hi[0]>900 and lo[1]>200 and hi[2]<90)
    substrate=prior.tree(f[post]);shoe=prior.tree(f[rail])
    from functools import lru_cache
    @lru_cache(maxsize=45000)
    def shift(x,y,z):
        lateral=smooth((x-117.8)/8.)*smooth((156.-x)/14.)
        vertical=smooth((z-8.)/20.)*(1-smooth((z-43.)/45.))
        if lateral*vertical==0:return 0.
        outer=substrate.ray_cast((x,500.,z),(0,-1,0),200)[0]
        if outer is None:return 0.
        # Continue the rail side below the fold in x, including the last few
        # centimetres of the jamb immediately beside its end.
        target=shoe.ray_cast((max(x,125.02),500.,25.),(0,-1,0),200)[0]
        assert target is not None,(x,z)
        skin=smooth((y-outer.y+13)/11.8)
        # Cross the front face at grazing incidence; avoid a visible lip where
        # the presswork meets the existing plane.
        bias=np.clip((z-36.)*.035,-.45,.35)
        return float(lateral*vertical*skin*max(0.,target.y+bias-outer.y))
    def offset(v):
        return shift(*map(float,v))
    faces,mats=subdivide(f[post].copy(),s[post].copy(),offset)
    q=faces[:,:,:3].reshape(-1,3).copy()
    ns=faces[:,:,3:6].reshape(-1,3).copy()
    local=(q[:,0]>117.8)&(q[:,0]<156)&(q[:,1]>348)&(q[:,2]>8)&(q[:,2]<89)
    unique,inv=np.unique(q[local].round(5),axis=0,return_inverse=True)
    delta=np.array([offset(v) for v in unique])
    # The jacobian transforms original split normals as well as positions.
    gradient=np.array([[(offset(v+.035*d)-offset(v-.035*d))/.07 for d in np.eye(3)] for v in unique])
    grad=gradient[inv]
    q[local,1]+=delta[inv]
    normals=ns[local].copy()
    normals[:,1]/=1.+grad[:,1]
    normals[:,[0,2]]-=normals[:,1:2]*grad[:,[0,2]]
    ns[local]=prior.unit(normals)
    faces[:,:,:3]=q.reshape(-1,3,3)
    faces[:,:,3:6]=ns.reshape(-1,3,3)
    other=np.ones(len(f),bool);other[post]=False
    surf=prior.io.Surface();surf.faces=list(f[other])+list(faces);surf.slots=list(s[other])+list(mats)
    prior.io.HERE=HERE;prior.io.ASSET=row['asset'].split('/Meshes/')[0];prior.io.ORIGINS[KEY]=np.array(row['pivotCm'])
    spec=prior.io.register(KEY,surf,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts={KEY:spec}),indent=2))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'construction.json').write_text(json.dumps(dict(source=BASE,sourceHash=row['sha256'],oldJambTriangles=len(post),
        newJambTriangles=len(faces),untouchedRailTriangles=len(rail),maxFormCm=float(delta.max())),indent=2))
if __name__=='__main__':main()
