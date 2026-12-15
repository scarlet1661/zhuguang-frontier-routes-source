"""Report crossing edges in the work surface and adjacent original meshes.
Excludes intended tangent contact and co-planarity. A separate check is needed
for fully buried geometry or movement outside the nominal parked position."""
from bench_press import parts,BASE,OUT
import numpy as np
import json

def hits(a,b):
    # A finite triangle edge must pass through the interior of the other
    # triangle. Accidental epsilon crossings at shared rings do not count.
    r=b[:,1]-b[:,0];s=b[:,2]-b[:,0]
    edge=lambda x,y:np.einsum("ij,ij->i",x,y)
    normal=np.cross(r,s);nn=np.linalg.norm(normal,axis=1)
    near=1.e-3
    for i in range(3):
        p=a[:,i]-b[:,0];d=a[:,i-1]-a[:,i]
        t0=edge(normal,p);t1=edge(normal,p+d)
        through=(t0*t1<0)&(np.minimum(abs(t0),abs(t1))>near*nn)
        if not through.any():continue
        k=np.flatnonzero(through)
        point=p[k]+d[k]*(t0[k]/(t0[k]-t1[k]))[:,None]
        u=edge(np.cross(point,s[k]),normal[k])
        v=edge(np.cross(r[k],point),normal[k])
        den=nn[k]*nn[k]
        mind=np.minimum(np.minimum(u/np.linalg.norm(s[k],axis=1),v/np.linalg.norm(r[k],axis=1)),(den-u-v)/np.linalg.norm(r[k]-s[k],axis=1))
        cost=np.flatnonzero(mind>near*nn[k])
        if len(cost):return point[cost[0]]+b[k[cost[0]],0]
def check():
    groups,retire,thin=parts()
    from bench_mill import machine
    from bench_gear import service
    groups=service(machine(groups))
    original=np.load(BASE/'bay.npz',allow_pickle=False)
    pos=original['tris'];o=original['owner']
    new=[(k,t)for k,_,t in groups['tool board starboard']]
    kept=[]
    for i,v in enumerate(json.loads(str(original['names']))):
        key=v['object']
        if key.split(' | ')[0] in retire or key in thin:continue
        t=pos[o==i]
        if len(t) and np.min(t[:,:,0])<-930:kept.append((key,t.astype(float)))
    data=new+kept
    lo=np.array([t.min((0,1))for _,t in data]);hi=np.array([t.max((0,1))for _,t in data])
    flags=[];tested=0
    for i,(k,t)in enumerate(new):
        near=np.minimum(hi[i],hi)-np.maximum(lo[i],lo)
        js=np.flatnonzero((near.min(1)>.001)&(np.arange(len(data))>i))
        for j in js:
            l,s=data[j]
            tested+=1
            a=t[(np.min(t,axis=1)<=hi[j]).all(1)&(np.max(t,axis=1)>=lo[j]).all(1)]
            b=s[(np.min(s,axis=1)<=hi[i]).all(1)&(np.max(s,axis=1)>=lo[i]).all(1)]
            if not len(a) or not len(b):continue
            aa,bb=np.nonzero((a.min(1)[:,None]<=b.max(1)).all(2)&(a.max(1)[:,None]>=b.min(1)).all(2))
            if not len(aa):continue
            w=hits(a[aa],b[bb])
            if w is None:w=hits(b[bb],a[aa])
            if w is not None:flags.append([k,l,np.round(w,4).tolist(),round(float(near[j].min()),4)])
    report=dict(authored=len(new),kept=len(kept),aabb=tested,intersections=flags)
    (OUT/'bench-service-trace.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    print(len(new),len(kept),tested,len(flags))
    for x,y,_,z in flags[:50]:print(x.split(' | ')[-1],'/',y.split(' | ')[-1],z)
    if flags:raise ValueError('edge crossing')
if __name__=='__main__':check()
