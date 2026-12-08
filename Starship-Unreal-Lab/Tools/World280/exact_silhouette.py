"""Independent triangle-edge skyline check, no rasterized height field or GPU."""
import sys,json,math
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
from trial import ART,OUT,R,W
SRC=ART/'trial-p1-terrain/run-15'

def load(n,lod):
    z=np.load(SRC/f'lod{lod}/mesh/{n}.npz')
    v=z['V'];f=z['F'];e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    return v,e

def skyline(v,e,C,forward,focal,width):
    right=np.array([forward[1],-forward[0],0.]);up=np.cross(right,forward)
    d=v-C;depth=d@forward
    assert depth.min()>0
    xx=focal*(d@right)/depth;yy=focal*(d@up)/depth
    samples=np.arange(-width/2+.125,width/2,.25)
    y=np.full(samples.shape,-np.inf)
    for i,j in e:
        x0,x1=xx[i],xx[j];y0,y1=yy[i],yy[j]
        if x0>x1:x0,x1,y0,y1=x1,x0,y1,y0
        a=np.searchsorted(samples,x0);b=np.searchsorted(samples,x1,side='right')
        if b>a and x1-x0>1e-10:
            y[a:b]=np.maximum(y[a:b],y0+(y1-y0)*(samples[a:b]-x0)/(x1-x0))
    return y

def main():
    author=R(SRC/'reports/switch-check.json');cache={};rows=[]
    for n in ('SM_W03_Far_S','SM_W03_Far_E','SM_W03_Far_N','SM_W03_Far_W'):
        cache[n]={i:load(n,i) for i in range(3)}
    # Every supplied worst skyline camera, at the actual raster width with 1/4 pixel sampling.
    for cfg in author['configs']:
        n=cfg['skyline']['chunk'];C=np.array(cfg['skyline']['cameraB'],float)
        v=np.vstack([cache[n][i][0] for i in range(3)]);lo=v.min(0);hi=v.max(0)
        ctr=(lo+hi)/2;fwd=ctr-C;fwd[2]=0;fwd/=np.linalg.norm(fwd)
        f=cfg['widthPx']/(2*math.tan(math.radians(cfg['hfovDeg']/2)))
        a=skyline(*cache[n][0],C,fwd,f,cfg['widthPx']);b=skyline(*cache[n][cfg['lod']],C,fwd,f,cfg['widthPx'])
        mask=np.isfinite(a)&np.isfinite(b);err=float(np.max(abs(a[mask]-b[mask]))) if mask.any() else None
        rows.append(dict(hfovDeg=cfg['hfovDeg'],widthPx=cfg['widthPx'],lod=cfg['lod'],evaluatedAt=cfg['evaluatedAt'],chunk=n,cameraB=C.tolist(),authorRasterPx=cfg['skyline']['px'],triangleEdgesMaxPx=err,sampledColumns=int(mask.sum()),passed=err is not None and err<=1))
        print(rows[-1],flush=True)
    result=dict(task='MAIN280',method='actual triangle edges projected, upper envelope at 0.25 pixel spacing; rounded author worst cameras; no height raster',checks=rows,passed=all(x['passed'] for x in rows),gpuVerified=False)
    W(OUT/'independent-silhouette.json',result)
    assert result['passed']
if __name__=='__main__':main()
