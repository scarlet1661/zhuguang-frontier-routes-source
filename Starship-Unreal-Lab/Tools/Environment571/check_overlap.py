"""Only resolve overlapping candidate AABBs using existing native triangles."""
import itertools,json,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
from check_layout import E,L,read,sha
EPS=.001  # cm; geometric calculation tolerance, not an allowed penetration.

def triangles_touch(a,b):
    ea=np.roll(a,-1,axis=0)-a;eb=np.roll(b,-1,axis=0)-b
    na=np.cross(ea[0],ea[1]);nb=np.cross(eb[0],eb[1])
    axes=np.concatenate(([na,nb],np.cross(ea[:,None,:],eb[None,:,:]).reshape(-1,3),np.cross(na,ea),np.cross(nb,eb)))
    axes=axes[np.linalg.norm(axes,axis=1)>1e-12];axes/=np.linalg.norm(axes,axis=1)[:,None]
    pa=a@axes.T;pb=b@axes.T
    return not np.any((pa.max(0)<pb.min(0)-EPS)|(pb.max(0)<pa.min(0)-EPS))

def inside(point,tris):
    direction=np.array([.812371,.314159,.491823]);direction/=np.linalg.norm(direction)
    a=tris[:,0];e1=tris[:,1]-a;e2=tris[:,2]-a;h=np.cross(direction,e2);det=np.sum(e1*h,axis=1)
    valid=np.abs(det)>1e-9;inv=np.zeros(len(tris));inv[valid]=1/det[valid]
    s=point-a;u=inv*np.sum(s*h,axis=1);q=np.cross(s,e1);v=inv*(q@direction);t=inv*np.sum(e2*q,axis=1)
    hits=np.sort(t[valid&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>EPS)])
    unique=hits[np.r_[True,np.diff(hits)>EPS]] if len(hits) else hits
    return len(unique)%2==1

def main():
    # Two independent geometric controls catch a no-op or coplanar-only test.
    a=np.array([[0.,0,0],[2,0,0],[0,2,0]])
    assert triangles_touch(a,np.array([[.5,.5,-1],[.5,.5,1],[1,.5,0]]))
    assert not triangles_touch(a,a+np.array([0,0,2]))
    layout=E/'layout-normalized-r1.json';data=read(layout)
    native=L/'Automation/Evidence/Rock568/native-main/reload.json';meshes={}
    for part in read(native)['parts']:
        meshes[part['asset']]=np.concatenate([np.asarray(s['vertices'])[np.asarray(s['indices']).reshape(-1,3)] for s in part['sections']])
    transformed={}
    for row in data['instances']:
        p=meshes[row['asset']];p=np.stack((-p[:,:,1],p[:,:,0],p[:,:,2]),axis=2)
        basis=np.array([row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')])
        transformed[row['id']]=p@basis*row['scale']+row['locationUeCm']
    results=[]
    for ra,rb in itertools.combinations(data['instances'],2):
        a0,a1=ra['boundsUeCm'];b0,b1=rb['boundsUeCm']
        if not all(a1[j]>=b0[j] and a0[j]<=b1[j] for j in range(3)):continue
        a,b=transformed[ra['id']],transformed[rb['id']]
        overlap=np.all(a.max(1)[:,None,:]>=b.min(1)[None,:,:]-EPS,axis=2)&np.all(a.min(1)[:,None,:]<=b.max(1)[None,:,:]+EPS,axis=2)
        contacts=[(int(i),int(j)) for i,j in np.argwhere(overlap) if triangles_touch(a[i],b[j])]
        enclosed=inside(a[0,0],b) or inside(b[0,0],a)
        results.append(dict(pair=[ra['id'],rb['id']],candidateTrianglePairs=int(overlap.sum()),triangleContacts=contacts,containment=enclosed))
    result=dict(passed=all(not r['triangleContacts'] and not r['containment'] for r in results),
        scope='Only the six new/new broad-phase overlaps; native triangles, separating axes and closed-rock parity check',
        layoutSHA=sha(layout),nativeSHA=sha(native),epsilonCm=EPS,pairs=results,unrealRun=False,gpuVerified=False)
    out=E/'layout-overlap-exact.json';assert not out.exists();out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(result));assert result['passed']
if __name__=='__main__':main()
