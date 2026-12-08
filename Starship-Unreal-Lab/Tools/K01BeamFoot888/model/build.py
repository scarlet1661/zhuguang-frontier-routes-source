"""Loft only the boarding-side end of the rubbing strake into the fixed jamb."""
import sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from foot import HERE,KEY,OUT,stock,prior

def actual_ring(f,ix,x):
    a=f[ix,:,:3].reshape(-1,3)
    a=a[np.abs(a[:,0]-x)<.004]
    _,ind=np.unique(np.round(a[:,1:],3),axis=0,return_index=True)
    a=a[ind]
    assert len(a)==7,(x,a)
    # Match the original ring: upper inner corner, crown, impact face,
    # two underside folds, and the inboard lower edge.
    order=np.argsort(-np.arctan2(a[:,2]-a[:,2].mean(),a[:,1]-a[:,1].mean()))
    a=a[order]
    return np.roll(a,-np.argmax(a[:,2]),axis=0)

def main():
    mesh,row,uv,f,s,idx=stock()
    end=actual_ring(f,idx,217)
    assert end[2,1]>end[1,1] and end[4,2]<end[3,2],end
    crossing=(f[idx,:,0].min(1)<216.998)&(f[idx,:,0].max(1)>217.002)
    assert not crossing.any()
    remove=idx[f[idx,:,0].max(1)<217.002]
    keep=np.ones(len(f),bool);keep[remove]=False
    substrate=np.ones(len(f),bool);substrate[idx]=False
    seat=prior.tree(f[substrate])
    def support(x,z):
        p=seat.ray_cast((float(x),650,float(z)),(0,-1,0),350)[0]
        return p.y if p else None

    # Section 0 ends inside the installed door post. The two arrises first
    # share a flat bearing, then rise together to the original long section.
    stations=np.array([
        [131,44,6,361,12], [134,44,6,365.7,13], [138,44.3,6,369.1,14],
        [143,44.6,6.1,370.6,15.5], [148,45,6.5,372.7,17],
        [152,45.8,7.6,375.8,18.5], [155,47.6,9.3,377.0,19.5],
        [162,53.0,13.0,379.4,20.5], [181,68.0,24.2,382.2,22.3],
        [193,77.5,29.0,382.7,22.8], [197,80.0,29.2,382.8,22.9],
        [201,81.2,27.4,382.8,22.9], [206,81.7,25.1,382.7,22.9],
        [212,81.9,23.3,382.6,22.9], [217,end[:,2].max(),end[:,2].min(),end[:,1].max(),np.ptp(end[:,1])]
    ])
    # Under the straight wear face, the lower rise turns into a level edge;
    # keep its short forward length tangent to the existing rail.
    stations[8:14,2]=[20.2,22.0,22.6,22.9,23.0,23.0]
    height=(end[:,2]-end[:,2].min())/np.ptp(end[:,2])
    depth=(end[:,1]-end[:,1].max())/np.ptp(end[:,1])
    rings=[]
    for x,top,bottom,front,width in stations:
        z=bottom+height*(top-bottom)
        y=front+depth*width
        if x<=138:
            blend=np.clip((138-x)/7,0,1)
            target=np.array([support(x,h) for h in z],float)
            assert np.isfinite(target).all()
            # Give the hidden start real thickness and keep the entire cap
            # behind the receiving jamb, including both crown corners.
            y=(1-blend)*y+blend*(target-.9+depth*5.2)
        rings.append(np.column_stack((np.full(7,x),y,z)))
    rings[-1]=end
    p=np.array(rings);surf=prior.io.Surface()
    surf.faces=list(f[keep]);surf.slots=list(s[keep])
    def tri(q,ns,mat):
        normal=np.cross(q[1]-q[0],q[2]-q[0])
        if normal@ns.mean(0)<0:q=q[[0,2,1]];ns=ns[[0,2,1]]
        dims=[0,2] if abs(ns[:,1].mean())>.65 else [0,1]
        tex=q[:,dims]/70.
        surf.add(np.column_stack((q,ns,tex,tex)),mat)
    for j,mat in enumerate([0,0,0,0,1,1,0]):
        k=(j+1)%7
        field=p[:,[j,k]]
        tangent=np.gradient(field,stations[:,0],axis=0)
        normals=prior.unit(np.cross(field[:,1:]-field[:,:1],tangent))
        outward=field.mean(1)-p.mean(1)
        sign=np.where((normals[:,0]*outward).sum(1)>=0,1.,-1.)
        normals*=sign[:,None,None]
        # Each section edge remains a real fold; normals vary only down its run.
        for i in range(len(p)-1):
            for a in [[(i,0),(i+1,0),(i+1,1)],[(i,0),(i+1,1),(i,1)]]:
                tri(np.array([field[t] for t in a]),np.array([normals[t] for t in a]),mat)
    mean=p[0].mean(0)
    for j in range(7):
        tri(np.array([mean,p[0,j],p[0,(j+1)%7]]),np.tile([-1.,0.,0.],(3,1)),0)
    prior.io.HERE=HERE;prior.io.ASSET=row['asset'].split('/Meshes/')[0];prior.io.ORIGINS[KEY]=np.array(row['pivotCm'])
    spec=prior.io.register(KEY,surf,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts={KEY:spec}),indent=2))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'construction.json').write_text(json.dumps(dict(source=KEY,oldFoot=len(remove),unchanged=int(keep.sum()),interface=end.tolist(),hiddenCap=p[0].tolist(),rows=stations.tolist()),indent=2))
if __name__=='__main__':main()
