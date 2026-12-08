"""Compare projected windshield pixels with adjacent controls and a restored-wall noise floor."""
import sys

import numpy as np
from PIL import Image, ImageFilter

from compare636 import front_mask, read_panes
from diagnose import L, read, ref, write


def differences(a,b,region):
    delta=np.abs(a[region]-b[region]).mean(axis=1)
    return dict(samples=len(delta),mean=round(float(delta.mean()),3),p95=round(float(np.percentile(delta,95)),3),
                above12=int((delta>12).sum()))


def main(height):
    root=L/'Automation/Evidence/Canopy644'
    folder=root/str(height)
    receipt=read(folder/'phase-108.json')
    assert read(folder/'status.json')['passed'] and receipt['presentationMetrics']['restored']
    samples=receipt['presentationMetrics']['samples']
    inputs=[folder/s['file'] for s in samples]
    frames=[np.asarray(Image.open(path).convert('RGB'),dtype=np.int16) for path in inputs]
    size=(height*16//9,height)
    triangle=next(p[1] for p in read_panes() if p[0]=='part_01822')
    masks={}
    for view,index in [('exterior',0),('seat',4)]:
        pane=front_mask(size,samples[index],triangle).convert('L')
        mask=np.asarray(pane)>0
        adjacent=(np.asarray(pane.filter(ImageFilter.MaxFilter(17)))>0)&~mask
        masks[view]=dict(pane=mask,adjacent=adjacent)
    def compare(first,second,regions):
        return {name:differences(frames[first],frames[second],region) for name,region in regions.items()}
    exterior=masks['exterior']
    wall_masks=Image.open(root.parent/'Canopy642/wall-regions.png')
    mapped=np.asarray(wall_masks.resize(size,Image.Resampling.NEAREST))
    wall=dict(expectedWall=mapped==1,neighborWall=mapped==2)
    result=dict(inputs=[ref(p) for p in inputs],exteriorMaterial=compare(0,1,exterior),
                seatedMaterial=compare(4,5,masks['seat']),wallRemoval=compare(1,2,wall),
                wallRecovery=compare(2,3,wall),sameWallRepeat=compare(1,3,wall),
                limitation='Projected areas include foreground occlusion. Absolute RGB means are in 8-bit steps. 1080p wall subregions use the normalized 720p masks.')
    write(folder/'comparison.json',result)
    for k in ('exteriorMaterial','seatedMaterial','wallRemoval','sameWallRepeat'):
        print(k,result[k])


if __name__=='__main__':
    main(int(sys.argv[1]))
