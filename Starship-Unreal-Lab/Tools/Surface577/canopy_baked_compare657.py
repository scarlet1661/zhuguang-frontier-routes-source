"""Measure the baked glass against the renderer's live capture at the same view."""
import sys
import numpy as np
from PIL import Image
from canopy_probe656 import read_panes, read, ref, write
from compare636 import front_mask
from canopy_local657 import out

def compare(height):
    baked=out/'static-client'/str(height)
    live=(out/'station' if height==1080 else out)/str(height)
    geometry=next(p[1] for p in read_panes() if p[0]=='part_01822')
    samples=read(baked/'phase-108.json')['presentationMetrics']['samples']
    reference=read(live/'phase-108.json')['presentationMetrics']['samples']
    metrics=[]
    for index in range(0,len(samples),2):
        a,b=samples[index:index+2]
        assert all(r[k]==s[k] for r,s in zip((a,b),reference[index:index+2])
                   for k in ('eye','rotation','fov','exposure','external'))
        def rgb(folder, row):
            return np.asarray(Image.open(folder/row['file']).convert('RGB'),dtype=np.float32)
        baseline=rgb(baked,a)
        result=rgb(baked,b)
        h,w=baseline.shape[:2]
        mask=np.asarray(front_mask((w,h),a,geometry),bool)
        signal=(result-baseline).mean(2)[mask]
        expected=(rgb(live,b)-rgb(live,a)).mean(2)[mask]
        item=dict(before=ref(baked/a['file']),after=ref(baked/b['file']),
                  reference=ref(live/b['file']),signalMedian=float(np.median(signal)),
                  signalAbsP95=float(np.percentile(np.abs(signal),95)),
                  liveDifferenceAbsP95=float(np.percentile(np.abs(expected-signal),95)))
        if index==0:
            letters=np.asarray(Image.open(out.parent/'Canopy656/sign-rays.png').resize((w,h),Image.Resampling.NEAREST))>0
            item['lettersMedian']=float(np.median((result-baseline).mean(2)[letters]))
            item['signCorrelation']=float(np.corrcoef(expected,signal)[0,1])
        metrics.append(item)
    write(baked/'static-comparison.json',metrics)
    print([[round(v,2) for v in m.values() if isinstance(v,float)] for m in metrics])

if __name__=='__main__':
    compare(int(sys.argv[1]))
