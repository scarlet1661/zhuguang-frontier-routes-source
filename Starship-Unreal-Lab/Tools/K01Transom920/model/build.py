"""Loft the selected return between the actual upper jambs and hatch lip."""
from collections import defaultdict
import json
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from K01Transom920.model.inspect import BODY,base,islands,prior
from K01Transom920.model.sections import sections,inner_rim
from K01EngineShell872.model.build import divide

def unit(p):
    return p/np.maximum(np.linalg.norm(p,axis=-1,keepdims=True),1e-12)

def build():
    mesh,row,uv=base();f=np.asarray(mesh.faces);slots=np.asarray(mesh.slots);p=f[:,:,:3]
    assert len(f)==95137 and row['sha256'].startswith('4c228e9f')
    ivory=row['slots'].index('K01_Ivory');dark=row['slots'].index('K01_Graphite')
    h=91.35
    frame=(slots==ivory)&(p[:,:,0].max(1)<-1139)&(np.abs(p[:,:,1]).max(1)<264)&(p[:,:,2].min(1)<h)
    drop=frame.copy();removed=0
    for ids in islands(f,slots,dark):
        lo=p[ids].min((0,1));hi=p[ids].max((0,1))
        shoe=lo[2]<-30 and hi[2]<=20.01 and lo[1]<-115 and hi[1]>115
        stud=lo[2]>41 and hi[2]<53 and hi[0]<-1160 and max(abs(lo[1]),abs(hi[1]))<235 and min(abs(lo[1]),abs(hi[1]))>223
        if shoe or stud:drop[ids]=True;removed+=len(ids)
    assert removed==249+609+2*74
    out=prior.io.Surface();out.faces=list(f[~drop]);out.slots=list(slots[~drop])
    for tri in f[frame]:
        kept,_=divide(tri,tri[:,2]-h)
        if kept is not None:out.add(kept,ivory)
    ends=sorted(sections(f[frame],h),key=lambda a:a[0,1])
    rim=inner_rim(f[frame],h)
    assert len(rim)==8 and all(np.linalg.norm(a[0,:3]-b[:3])<.001 for a,b in zip(ends,(rim[0],rim[-1])))
    tangents=unit(np.diff(rim[:,1:3],axis=0))
    normal=np.column_stack((tangents[:,1],-tangents[:,0]))
    side_step=np.array([0,1.5,4.6,7.2,9.1,28.,34.,36.5,46.,49.,51.7,53.])
    floor_step=np.array([0,1.,3.1,5.1,7.1,32.5,34.,36.5,66.,70.,72.,73.])
    side_x=np.array([0,-3.,-7.2,-9.4,-10.1,-10.5,-10.3,-10.,-6.,-4.,.2,6.7])
    bottom_x=np.array([0,-2.5,-6.9,-9.5,-10.1,-10.7,-10.45,-8.9,21.,25.8,29.5,32.])
    profiles=[ends[0][:,:3]]
    for i,q in enumerate(rim[1:-1],1):
        n0,n1=normal[i-1],normal[i]
        m=(n0+n1)/(1+n0@n1)
        w=abs(unit(m)[1])
        profiles.append(np.column_stack((q[0]+(1-w)*side_x+w*bottom_x,
                        q[1]+m[0]*side_step,q[2]+m[1]*floor_step)))
    profiles.append(ends[1][:,:3])
    generated=[]
    def strip(a,b,sa,sb,material):
        # The zipper gives each old cut edge exactly one new neighbour even
        # when the two jamb cuts have different vertex counts.
        i=j=0
        while i+1<len(a) or j+1<len(b):
            if j+1==len(b) or (i+1<len(a) and sa[i+1]<=sb[j+1]+1e-7):
                tri=[a[i],a[i+1],b[j]];i+=1
            else:
                tri=[a[i],b[j+1],b[j]];j+=1
            tri=np.array(tri)[[0,2,1]]
            if np.linalg.norm(np.cross(tri[1]-tri[0],tri[2]-tri[0]))>.0001:generated.append((tri,material))
    def fraction(a):
        d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
        return d/d[-1]
    params=fraction(np.column_stack((side_x,side_step)))
    for i,(a,b) in enumerate(zip(profiles,profiles[1:])):
        strip(a,b,fraction(a) if i==0 else params,
              fraction(b) if i+2==len(profiles) else params,ivory)
    body=prior.tree(f[~drop]);returns=[]
    for i,prof in enumerate(profiles):
        q=prof[-1]
        if i in (0,len(profiles)-1):returns.append(q.copy());continue
        z=q[2]-6.5
        hit=body.ray_cast((-1350,q[1],z),(1,0,0),500)[0]
        assert hit is not None
        returns.append(np.array([max(q[0]+3,hit.x+2),q[1],z]))
    for i in range(len(profiles)-1):
        a,b=profiles[i][-1],profiles[i+1][-1]
        strip(np.array([a,returns[i]]),np.array([b,returns[i+1]]),[0,1],[0,1],dark)
    fs=np.array([tri for tri,material in generated]);ns=unit(np.cross(fs[:,1]-fs[:,0],fs[:,2]-fs[:,0]))
    central=np.ptp(fs[:,:,1],axis=1)>300
    assert np.median(ns[central,0])<0 and np.min(ns[central,2])<-.5
    buckets=defaultdict(list)
    for j,(tri,material) in enumerate(generated):
        for v in tri:buckets[(material,*v.round(4))].append(j)
    for j,(tri,material) in enumerate(generated):
        norms=[]
        for v in tri:
            group=ns[buckets[(material,*v.round(4))]];near=group[(group@ns[j])>.963]
            n=unit(near.sum(axis=0))
            if abs(v[2]-h)<.001:
                s=ends[int(v[1]>0)];n=unit(s[np.argmin(np.linalg.norm(s[:,:3]-v,axis=1)),3:6])
            norms.append(n)
        tex=tri[:,[1,2]]/70
        out.add(np.column_stack((tri,norms,tex,tex)),material)
    io=prior.io;io.HERE=HERE;io.ASSET=row['asset'].split('/Meshes/')[0]
    io.ORIGINS[BODY]=np.asarray(row['pivotCm'])
    result=io.register(BODY,out,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps({'parts':{BODY:result}},indent=2))
    print('Transom B:',result['triangles'],'triangles. Jamb sections:',[len(s) for s in ends])

if __name__=='__main__':build()
