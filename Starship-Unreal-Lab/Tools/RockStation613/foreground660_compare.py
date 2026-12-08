"""Measure the specified face boundaries on same-camera native captures."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from foreground660_sample import out, edges, read, write, sha


def compare(height):
    real = out.parent/f'BerthContact641/terminal/shipping/{height}'
    trial = out/'shipping'/str(height)
    def shot(folder):
        shots=read(folder/'phase-108.json')['presentationMetrics']['samples']
        return next(s for s in shots if s['file']=='approach-near.png')
    a,b=shot(real),shot(trial)
    for key in ('siteCameraCm','rotation','siteRoot','fov','exposure'):
        assert a[key]==b[key],(key,a[key],b[key])
    paths=[folder/'approach-near.png' for folder in (real,trial)]
    assert sha(paths[0])==read(real/'originals.json')[paths[0].name]
    images=[np.array(Image.open(p).convert('RGB')) for p in paths]
    assert all(im.shape[:2]==(height,height*16//9) for im in images)
    scale=height/720
    ids=np.load(out/'near-faces.npz')
    faces=ids['faces']-ids['starts'][list(ids['keys']).index('foundation574/rock00')]
    x0,_,y0,_=ids['roi']
    reports=[]
    for pair in edges:
        # Locate actual transitions; sample 3 source pixels into each adjoining face.
        left,right=faces[:,:-1],faces[:,1:]
        yy,xx=np.where(((left==pair[0])&(right==pair[1]))|((right==pair[0])&(left==pair[1])))
        ok=(xx>=3)&(xx+4<faces.shape[1])
        yy,xx=yy[ok],xx[ok]
        ok=(left[yy,xx]==faces[yy,xx-3]) & (right[yy,xx]==faces[yy,xx+4])
        yy,xx=yy[ok],xx[ok]
        assert len(xx)>12
        y=np.floor((y0+yy+.5)*scale).astype(int)
        x=np.floor((x0+xx+1)*scale).astype(int)
        contrast=[]
        for im in images:
            diff=(im[y,x+round(3*scale)].mean(1)-im[y,x-round(3*scale)].mean(1))
            contrast.append(round(float(np.median(diff)),2))
        reports.append(dict(faces=pair,rows=len(xx),medianSignedContrast=contrast))
    write(trial/'comparison.json',dict(files=[str(p) for p in paths],sha=[sha(p) for p in paths],
         matchedPoseAndExposure=True,edges=reports))
    print(reports)

if __name__=='__main__':
    compare(int(sys.argv[1]))
