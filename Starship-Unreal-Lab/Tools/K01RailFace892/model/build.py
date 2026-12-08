"""Form the visible return into the pillar, including its contact at the threshold."""
from pathlib import Path
from functools import lru_cache
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01RailTurn891.model.build import KEY, prior, actual_ring, rail_faces, find_group
from K01JambBlend890.model.build import subdivide, smooth

BASE = 'K01RailTurn891'
OUT = TOOLS.parent / 'Automation/Evidence' / HERE.parent.name

def outer(x):
    # Tangent to the doorway at the buried end and to the existing shoulder at x=145.
    t = np.clip((x-125.)/20., 0., 1.)
    return 356.3 + (379.6-356.3)*smooth(t) + 20*t*(1-t)*(1.08*(1-t)-.25*t)

def jamb_group(f):
    return find_group(f[:,:,:3],prior.islands(f[:,:,:3]),lambda lo,hi:abs(hi[0]-156)<.2 and lo[0]<-170 and lo[1]>330 and hi[2]>300)

def form_post(surface, slots, shoe):
    wall = prior.tree(surface)
    @lru_cache(maxsize=60000)
    def offset(x,y,z):
        gain=smooth((x-117.8)/8.)*smooth((156.-x)/14.)*smooth((z-8.)/20.)*(1-smooth((z-43.)/45.))
        if gain==0: return 0.
        hit=wall.ray_cast((x,500.,z),(0,-1,0),200)[0]
        if hit is None:return 0.
        target=shoe.ray_cast((max(x,125.02),500.,25.),(0,-1,0),200)[0]
        skin=smooth((y-hit.y+13)/11.8)
        return float(gain*skin*max(0.,target.y+np.clip((z-36.)*.035,-.45,.35)-hit.y))
    def shift(v):return offset(*map(float,v))
    faces,mats=subdivide(surface.copy(),slots.copy(),shift)
    q=faces[:,:,:3].reshape(-1,3).copy()
    normals=faces[:,:,3:6].reshape(-1,3).copy()
    m=(q[:,0]>117.8)&(q[:,0]<156)&(q[:,1]>348)&(q[:,2]>8)&(q[:,2]<89)
    u,inv=np.unique(q[m].round(5),axis=0,return_inverse=True)
    d=np.array([shift(v) for v in u])
    jac=np.array([[(shift(v+.035*a)-shift(v-.035*a))/.07 for a in np.eye(3)] for v in u])[inv]
    n=normals[m];n[:,1]/=1+jac[:,1];n[:,[0,2]]-=n[:,1:2]*jac[:,[0,2]]
    q[m,1]+=d[inv];normals[m]=prior.unit(n)
    # The jamb and rail meet diagonally across their skins. Carry the tangent
    # through that line on both parts, limited to the painted outward face.
    x,y,z=q.T
    nx,ny,nz=normals.T
    near=(x>122)&(x<145)&(z>-7)&(z<52)&(ny>.33)&(abs(nz)<.65)
    xx=x[near];zz=z[near];yy=y[near]
    grad=(outer(xx+.01)-outer(xx-.01))/.02
    front=outer(xx)
    n=prior.unit(np.column_stack((-grad,np.ones_like(grad),np.zeros_like(grad))))
    w=(smooth((xx-122.)/4)*smooth((145.-xx)/4)*
       smooth((52-zz)/11)*smooth((zz+7)/6)*smooth((4-abs(yy-front))/3)*
       smooth((.65-abs(nz[near]))/.32))[:,None]
    normals[near]=prior.unit((1-w)*normals[near]+w*n)
    faces[:,:,:3]=q.reshape(-1,3,3);faces[:,:,3:6]=normals.reshape(-1,3,3)
    return faces,mats

def main():
    mesh,row,uv=prior.load(BASE,KEY)
    f=np.asarray(mesh.faces);s=np.asarray(mesh.slots);rail=rail_faces(f);post=jamb_group(f)
    old=actual_ring(f,rail,145)
    dep=(old[:,1]-old[:,1].min())/np.ptp(old[:,1])
    height=(old[:,2]-old[:,2].min())/np.ptp(old[:,2])
    def ring(x):
        t=(x-125)/20.
        inner=353.5+.5*t*t*t*t
        bottom=np.interp(x,[125,132,145],[-10.,-12.,-12.])
        r=np.column_stack((np.full(7,x),inner+(outer(x)-inner)*dep,bottom+(48.5-bottom)*height))
        return old if x==145 else r
    def emit(tri,mat):
        tri=np.array(tri)
        cross=np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3])
        assert np.linalg.norm(cross)>.002
        if cross@tri[:,3:6].mean(0)<0:tri=tri[[0,2,1]]
        new_faces.append(tri);new_slots.append(mat)
    # Use the original corner UVs and material layout at each station.
    body_span=rail[(f[rail,:,0].max(1)<=145.001)&(np.ptp(f[rail,:,0],axis=1)>.01)]
    a125=f[body_span,:,:3].reshape(-1,3)
    end125=np.unique(a125[abs(a125[:,0]-125)<.003].round(4),axis=0)
    org={125:end125[np.argsort(-np.arctan2(end125[:,2]-end125[:,2].mean(),end125[:,1]-end125[:,1].mean()))]}
    org[125]=np.roll(org[125],-np.argmax(org[125][:,2]),axis=0)
    org.update({x:actual_ring(f,rail,x) for x in (132,141,145)})
    attrib={}
    for i in body_span:
        ids=[]
        for v in f[i]:
            x=round(v[0]);ids.append(int(np.linalg.norm(org[x]-v[:3],axis=1).argmin()))
        band=next(j for j in range(7) if set(ids)=={j,(j+1)%7})
        for v,k in zip(f[i],ids):
            attrib[round(v[0]),band,k]=v
    new_faces=[];new_slots=[]
    stations=list(range(125,146))
    def vertex(x,band,k):
        a,b=next((a,b) for a,b in [(125,132),(132,141),(141,145)] if a<=x<=b)
        n0=attrib[a,band,k][3:6]
        i=(band+1)%7
        long=ring(min(145,x+.001))[k]-ring(max(125,x-.001))[k]
        normal=prior.unit(np.cross(long,ring(x)[i]-ring(x)[band]))
        if normal@n0<0:normal=-normal
        if x==145:normal=attrib[x,band,k][3:6]
        t=(x-a)/(b-a)
        tex=(1-t)*attrib[a,band,k][6:]+t*attrib[b,band,k][6:]
        return np.r_[ring(x)[k],normal,tex]
    for a,b in zip(stations,stations[1:]):
        for j,mat in enumerate([0,0,0,0,1,1,0]):
            k=(j+1)%7
            p,q,r,t=vertex(a,j,j),vertex(b,j,j),vertex(b,j,k),vertex(a,j,k)
            emit([p,q,r],mat);emit([p,r,t],mat)
    h=ring(125);cn=np.array([-1,0,0])
    for j in range(7):
        emit([np.r_[v,cn,v[1:]/70,v[1:]/70] for v in (h.mean(0),h[j],h[(j+1)%7])],0)
    removed=rail[f[rail,:,0].max(1)<145.002]
    remaining=np.setdiff1d(rail,removed)
    shoe=prior.tree(np.concatenate((f[remaining],new_faces)))
    # Construct from the unformed jamb so its blend lands on this actual new face.
    neutral,_,_=prior.load('K01JambShoe889',KEY);neutral_f=np.asarray(neutral.faces)
    g=jamb_group(neutral_f)
    jamb,js=form_post(neutral_f[g],np.asarray(neutral.slots)[g],shoe)
    keep=np.ones(len(f),bool);keep[post]=False;keep[removed]=False
    surf=prior.io.Surface()
    surf.faces=list(f[keep])+new_faces+list(jamb);surf.slots=list(s[keep])+new_slots+list(js)
    prior.io.HERE=HERE;prior.io.ASSET=row['asset'].split('/Meshes/')[0];prior.io.ORIGINS[KEY]=np.array(row['pivotCm'])
    spec=prior.io.register(KEY,surf,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts={KEY:spec}),indent=2))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'construction.json').write_text(json.dumps(dict(source=BASE,sourceSha=row['sha256'],stationsCm=stations,
        retainedOtherTriangles=int(keep.sum()),railChanges=[len(removed),len(new_faces)],originalRailFromCm=145),indent=2))
if __name__=='__main__':main()
