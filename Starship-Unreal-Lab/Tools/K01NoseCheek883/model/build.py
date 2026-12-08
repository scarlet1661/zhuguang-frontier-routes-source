"""Form a nested cheek pressing and tapered graphite bumper in hull coordinates."""
import json, sys
from functools import lru_cache
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from corners import shoe,sill_land
from fairing import X,flank,tiles
from survey_zone import KEY,BASE,prior,scene,site
OUT=ROOT.parents[2]/'Automation/Evidence'/ROOT.parent.name
IVORY,DARK,GRAPHITE,STEEL=0,1,3,4
def profile(points,radius,step):
    poly=np.asarray(points,float)
    result=[]
    for i,b in enumerate(poly):
        a,c=poly[i-1],poly[(i+1)%len(poly)]
        d,e=prior.unit(a-b),prior.unit(c-b)
        k=min(radius,np.linalg.norm(a-b)*.32,np.linalg.norm(c-b)*.32)
        start,end=b+k*d,b+k*e
        for t in np.linspace(0,1,4):
            result.append(start*(1-t)**2+b*2*t*(1-t)+end*t*t)
        g=poly[(i+2)%len(poly)]
        next_start=c-e*min(radius,np.linalg.norm(c-b)*.32,np.linalg.norm(c-g)*.32)
        n=int(np.ceil(np.linalg.norm(end-next_start)/step))
        result.extend(end+(next_start-end)*t/n for t in range(1,n))
    return np.asarray(result)

class Skin:
    def __init__(self,mesh,tree,side):
        self.mesh,self.tree,self.side=mesh,tree,side
        self.mode="skin"
        self.out=np.array([0.,float(side),0.])
    @lru_cache(maxsize=100000)
    def datum(self,u,v):
        def cast(x,z):
            h=self.tree.ray_cast((x,750*self.side,z),(0,-self.side,0))[0]
            return h.y*self.side if h and h.y*self.side>90. else None
        y=cast(u,v)
        if y is None:
            nbr=[a for dx,dz in [(0,.32),(0,-.32),(.4,0),(-.4,0),(0,.85),(0,-.85)] if (a:=cast(u+dx,v+dz)) is not None]
            if not nbr:raise ValueError(('off nose skin',self.side,u,v))
            y=float(np.median(nbr))
        return y
    def point(self,uv,h):
        u,v=uv
        k=h+(flank(u,v) if self.mode=="armor" and h>=0 else self.datum(float(u),float(v)))
        return (u,self.side*k,v)
    def facet(self,points,slot):
        a,b,c=map(np.asarray,points)
        n=np.cross(b-a,c-a)
        if np.linalg.norm(n)<1.e-8:return
        n=prior.unit(n)
        if n@self.out<0:b,c=c,b;n=-n
        xyz=np.array([a,b,c])
        uv=xyz[:,[0,2]]/70.
        self.mesh.add(np.column_stack((xyz,np.tile(n,(3,1)),uv,uv)),slot)
    def band(self,a,b,slot):
        for i in range(len(a)):
            j=(i+1)%len(a)
            self.facet((a[i],a[j],b[j]),slot)
            self.facet((a[i],b[j],b[i]),slot)
    def panel(self,outline,levels,radius=5,step=8):
        ring=profile(outline,radius,step)
        c=np.mean(outline,axis=0); last=None
        for sx,sz,h,slot in levels:
            curr=[self.point(q,h) for q in c+(ring-c)*[sx,sz]]
            if last is not None:self.band(last,curr,slot)
            last=curr
        boundary=c+(ring-c)*[sx,sz]
        sections=tiles(boundary) if np.ptp(boundary,axis=0).max()>25 else [boundary]
        for poly in sections:
            middle=self.point(np.mean(poly,axis=0),h)
            rim=[self.point(q,h) for q in poly]
            for i in range(len(rim)):self.facet((rim[i-1],rim[i],middle),slot)
    def fixing(self,x,z,h,r=1.65):
        shape=[(x+r*np.cos(t),z+r*np.sin(t)) for t in np.arange(8)*np.pi/4.]
        self.panel(shape,[(1,1,h-.12,DARK),(1,1,h+.05,GRAPHITE),(.64,.64,h+.32,STEEL)],0,20)

def build():
    mesh,row,uv=prior.load(BASE,KEY);fs=np.array(mesh.faces);sl=np.array(mesh.slots)
    g=prior.islands(fs[:,:,:3]);remove=np.zeros(len(fs),bool);owners=[0,0]
    for idx in np.unique(g):
        mask=g==idx;q=fs[mask,:,:3].reshape(-1,3)
        x0,_,z0=q.min(0);x1,_,z1=q.max(0)
        if (676.5<x0 and x1<890. and z0>=47.9 and z1<=189.1 or
            901.5<x0 and x1<1061.5 and z0>=-33.1 and z1<=43.5) and np.abs(q[:,1]).min()>135.:
            remove|=mask;owners[int(q[0,1]>0)]+=1
    assert owners==[12,12],owners
    out=prior.io.Surface();out.faces=list(fs[~remove]);out.slots=list(sl[~remove])
    parts,piv=scene()
    parts.pop(KEY)
    tree,_=site.make_tree(parts,piv)
    for side in (-1,1):
        s=Skin(out,tree,side)
        # The narrow stock jamb is retained on the left. A single tapered outer
        # sheet now provides a sill and jamb around the smaller service panel.
        s.mode="armor"
        cheek=[(692,61),(859,58.5),(872,62),(874,92),(810,132),(725,164.5),(694,170)]
        s.panel(cheek,[(1,1,2.64,DARK),(.993,.983,3.24,DARK),(.979,.958,4.32,IVORY),(.968,.945,4.43,IVORY)])
        s.panel([(697.8,92),(701.8,92),(701.8,117),(697.8,117)],[(1,1,4.4,DARK),(.71,.94,5.01,GRAPHITE)],1.,5)
        for x,z in [(700,67),(701,159),(862,68),(862,89)]:s.fixing(x,z,4.48,1.33)
        # Narrow return under the hood follows its change in direction at the
        # cheek. The edge inclines down to meet the lighter frontal bumper cap.
        stations=np.array([(676,45.5,183),(681,45,186),(709,45,180),(747,45,164),
                           (796,45,144),(844,45,112),(879,45,85),(888,46,85),
                           (902,61,85),(918,76,89),(927,77,94),(942,72,90),(975,62,81),
                           (1010,52,67),(1040,41,56),(1063,33,48)])
        def section(x):
            z0,z1=[np.interp(x,stations[:,0],stations[:,j]) for j in [1,2]]
            line=[]
            for t,h in [(0,-.35),(.015,1.35),(.07,2.65),(.21,2.68),(.4,2.68),(.60,2.68),(.82,2.68),(.95,2.58),(1.,1.8)]:
                z=z0+(z1-z0)*t
                # Use the undisturbed pressed flank below the window. At the nose
                # the shoulder rolls towards the foredeck; maintain a clear lap.
                y=flank(x,z) if x<=909 else s.datum(x,z)
                line.append((x,side*(y+h),z))
            return line
        last=None
        for x in np.unique(np.r_[stations[:,0],X[(X>676)&(X<1063)],np.arange(676.,1063.,2.5)]):
            line=section(x)
            if last is not None:
                for j in range(len(line)-1):
                    s.facet([last[j],line[j],line[j+1]],IVORY)
                    s.facet([last[j],line[j+1],last[j+1]],IVORY)
            last=line
        s.mode='armor'
        armor=[(842,-42),(853,-45),(993,-23),(1018,-13),(1046,21),(1044,31),
               (925,70),(915,66)]
        s.panel(armor,[(1,1,-.1,DARK),(.971,.954,3.0,DARK),(.951,.909,4.8,GRAPHITE),(.94,.885,5.22,GRAPHITE)],5.,6.)
        for x,z in [(864,-33),(926,58),(1019,28),(991,-12)]:
            socket=[(x+2.45*np.cos(t),z+2.45*np.sin(t)) for t in np.arange(12)*np.pi/6.]
            s.panel(socket,[(1,1,5.14,GRAPHITE),(.94,.94,5.52,GRAPHITE),(.64,.64,5.68,5),(.52,.52,5.36,DARK)],0.,6.)
        # The reference has a short wear shoe wrapping each leading corner.
        sill_land(s,parts,piv,site,side)
        shoe(s)
    prior.io.HERE=ROOT;prior.io.ASSET=row['asset'].split('/Meshes/')[0];prior.io.ORIGINS[KEY]=np.array(row['pivotCm'])
    spec=prior.io.register(KEY,out,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    (ROOT/'manifest.json').write_text(json.dumps({'parts':{KEY:spec}},indent=2))
    OUT.mkdir(parents=True,exist_ok=True)
    audit=dict(source=BASE,baseTriangles=len(fs),removedTriangles=int(remove.sum()),retainedTriangles=int((~remove).sum()),
               targetIslandCounts=owners,afterTriangles=spec['triangles'],otherRowsChanged=0)
    (OUT/'geometry.json').write_text(json.dumps(audit,indent=2));print(audit)
if __name__=='__main__':build()

