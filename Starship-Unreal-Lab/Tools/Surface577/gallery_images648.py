"""Tie the gallery originals to the accepted P0 cameras and quantify the roof-frame landmarks."""
import numpy as np
from PIL import Image

from gallery648 import out,pkg,p0,read,write,ref

def main():
    captures=[]
    landmarks=read(pkg/'data/gallery.json')['berthAfterView']['frames']
    for h in (720,1080):
        old=p0.out/str(h);now=out/str(h)
        assert read(now/'status.json')['passed']
        photos=read(now/'phase-108.json')['presentationMetrics']['samples']
        previous=read(old/'phase-108.json')['presentationMetrics']['samples']
        for i,shot in enumerate(photos):
            actual=ref(now/shot['file'])
            assert actual['sha256']==read(now/'originals.json')[shot['file']]
            assert all(shot[k]==previous[i][k] for k in ('eye','rot','fov','exposure','port'))
            captures.append(dict(resolution=h,**shot,original=actual))
        before,after=(np.asarray(Image.open(now/('berth-'+state+'.png')).convert('RGB'),dtype=int) for state in ('before','after'))
        delta=np.max(np.abs(after-before),axis=-1)
        values=[]
        for frame in landmarks:
            x,y=np.rint(np.array(frame['screenTop720'])*h/720).astype(int)
            radius=round(5*h/720)
            roi=delta[y-radius:y+radius+1,x-radius:x+radius+1]
            values.append(dict(sourceX=frame['frameX'],predictedPixel=[int(x),int(y)],pixelsChangedOver8=int(np.sum(roi>8))))
        write(now/'roof-samples.json',dict(radiusPx=radius,threshold=8,points=values,scope='Changed pixels near projected roof tops, not proof of visibility or interior depth.'))
    ops=read(p0.out/'operations.json')
    errata=read(pkg/'data/ship-fit-r1.json')
    assert all(errata[s]['verdict']['door'] and errata[s]['verdict']['park'] and not errata[s]['fullLoading']['released'] for s in ('C03 雪鸮','K01 红隼'))
    assert round(ops['largeDock']['planarTubeLengthM'],2)==errata['offStationDock']['airlockTubePlanarLengthM']
    assert ops['largeDock']['finalHeadingForPortSideWest']==errata['offStationDock']['finalHeadingForPortSideToStation']
    write(out/'originals-for-claude.json',dict(package=ref(pkg/'SHA256SUMS.txt'),installed=False,privateNative=ref(out/'asset.json'),
        opsReference=ref(p0.out/'operations.json'),photos=captures))

if __name__=='__main__':
    main()
