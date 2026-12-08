"""Compare the actual on/off images to the environment read back from the GPU."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from canopy_probe656 import read_panes, view_rays, read, ref, write
from compare636 import front_mask
from canopy_local657 import out


def main(height, folder=None):
    folder=folder or out/str(height)
    rows=read(folder/'phase-108.json')['presentationMetrics']['samples']
    cube=folder/'probe-neg-y.png'
    face=np.asarray(Image.open(cube).convert('RGB')).mean(2)
    assert face.shape==(512,512)
    tri=next(p[1] for p in read_panes() if p[0]=='part_01822')
    a,b,c,d=[[x,-2380,z] for x,z in [(-1e6,-1e6),(1e6,-1e6),(1e6,1e6),(-1e6,1e6)]]
    signplane=[('wall',np.array([[a,b,c],[a,c,d]]))]
    origin=np.array(read(out.parent/'Canopy656/probe.json')['locationCm'])
    results=[]
    for before,after in zip(rows[::2],rows[1::2]):
        paths=[folder/r['file'] for r in (before,after)]
        im=[np.asarray(Image.open(p).convert('RGB'),float) for p in paths]
        h,w,_=im[0].shape
        change=(im[1]-im[0]).mean(2)
        pane=front_mask((w,h),before,tri)
        inside=np.asarray(pane,bool)
        margin=np.asarray(pane.convert('L').filter(ImageFilter.MaxFilter(9)))>0
        def stats(mask):
            v=change[mask]
            return dict(samples=len(v),median=float(np.median(v)),p95Abs=float(np.percentile(abs(v),95))) if len(v) else dict(samples=0)
        record=dict(before=ref(paths[0]),after=ref(paths[1]),pane=stats(inside),surround=stats(margin&~inside))
        if before['external']:
            x,y,ends,_,_,_=view_rays(paths[0],before,tri,signplane)
            rel=ends-origin
            cx=np.clip((256*(1+rel[:,0]/-rel[:,1])).astype(int),0,511)
            cy=np.clip((256*(1-rel[:,2]/-rel[:,1])).astype(int),0,511)
            in_sign=(abs(ends[:,0]-900)<310)&(abs(ends[:,2]-700)<62)
            sampled=face[cy,cx]
            for name,select in [('whiteOnSign',in_sign&(sampled>160)),('darkOnSign',in_sign&(sampled<90))]:
                mask=np.zeros((h,w),bool);mask[y[select],x[select]]=True
                record[name]=stats(mask)
            if before['file']=='sign-before.png':
                reference=Image.open(out.parent/'Canopy656/sign-rays.png').resize((w,h),Image.Resampling.NEAREST)
                record['predictedLetters']=stats(np.asarray(reference)>0)
        results.append(record)
    write(folder/'comparison.json',dict(cubeFace=ref(cube),captures=1,results=results,
        scope='Signed mean RGB difference at original scale. Cube mask uses the captured -Y face and geometric plane; may include intervening pieces.'))
    for row in results:print({k:v for k,v in row.items() if k not in ('before','after')})


if __name__=='__main__':
    main(int(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None)
