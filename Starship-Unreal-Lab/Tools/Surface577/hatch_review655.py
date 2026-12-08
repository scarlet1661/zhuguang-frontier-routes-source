"""Measure the new latches in pixel space on the paired originals, at native resolution."""
import sys
import numpy as np
from PIL import Image
from berth_panels653 import surfaces,xyz,ue_basis
from hatch_view655 import out,read,write,mesh,ref

def project(v,cam,width,height):
    pts=(v-xyz(cam['eye']))@ue_basis(xyz(cam['rot'])).T
    f=width*.5/np.tan(np.deg2rad(cam['fov']*.5))
    return np.stack([width*.5+f*pts[...,1]/pts[...,0],height*.5-f*pts[...,2]/pts[...,0],1/pts[...,0]],axis=-1)

def zbuffer(tris,box):
    x0,y0,x1,y1=box
    depth=np.zeros((y1-y0,x1-x0))
    lo=tris[:,:,:2].min(1);hi=tris[:,:,:2].max(1)
    for t in tris[(lo[:,0]<x1)&(hi[:,0]>x0)&(lo[:,1]<y1)&(hi[:,1]>y0)]:
        xa,ya=np.maximum(np.floor(t[:,:2].min(0)).astype(int),[x0,y0])
        xb,yb=np.minimum(np.ceil(t[:,:2].max(0)).astype(int),[x1,y1])
        if xa>=xb or ya>=yb:continue
        a,b,c=t;det=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(det)<1e-8:continue
        yy,xx=np.mgrid[ya:yb,xa:xb];xx=xx+.5-c[0];yy=yy+.5-c[1]
        u=((b[1]-c[1])*xx+(c[0]-b[0])*yy)/det
        v=((c[1]-a[1])*xx+(a[0]-c[0])*yy)/det
        dst=depth[ya-y0:yb-y0,xa-x0:xb-x0]
        np.maximum(dst,np.where((u>=0)&(v>=0)&(u+v<=1),u*a[2]+v*b[2]+(1-u-v)*c[2],0),out=dst)
    return depth

def main(height):
    folder=out/str(height);records=read(folder/'phase-108.json')['presentationMetrics']['samples']
    base=surfaces()[0]
    spec=read(mesh)
    p=np.array(spec['points'])*100+spec['pivotShipCm'];new=p[np.array(spec['faces'])]
    sides=new.mean(1)[:,0]<-600
    result=[]
    for before,after in zip(records[::2],records[1::2]):
        imgs=[folder/f['file'] for f in (before,after)]
        a,b=[np.asarray(Image.open(f).convert('RGB')).astype(int) for f in imgs];h,w=a.shape[:2]
        delta=np.abs(b-a).max(2)
        projected=project(base,before,w,h);row=[]
        for pick in (sides,~sides):
            tris=project(new[pick],before,w,h)
            lo=np.floor(tris[:,:,:2].min((0,1))).astype(int)-2
            hi=np.ceil(tris[:,:,:2].max((0,1))).astype(int)+2
            box=(*lo,*hi);oldz=zbuffer(projected,box);newz=zbuffer(tris,box)
            mask=(newz>oldz)&(newz>0)
            y,x=np.where(mask)
            raw=delta[lo[1]:hi[1],lo[0]:hi[0]]
            other=(newz==0)
            row.append(dict(bounds=[int(t) for t in box],visiblePixels=len(x),silhouetteGain=int(np.sum(mask&(oldz==0))),
                width=int(np.ptp(x)+1) if len(x) else 0,height=int(np.ptp(y)+1) if len(y) else 0,
                medianRGBChange=float(np.median(raw[mask])) if len(x) else None,changedOver12=int((raw[mask]>12).sum()),
                adjacentMedianRGBChange=float(np.median(raw[other])) if other.any() else None))
        result.append(dict(before=ref(imgs[0]),after=ref(imgs[1]),latches=row))
    write(folder/'latch-pixels.json',result)
    print([(r['after']['path'].split('\\')[-1],r['latches']) for r in result])

if __name__=='__main__':main(int(sys.argv[1]))
