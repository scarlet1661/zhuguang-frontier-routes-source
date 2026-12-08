"""Compare the visible nose seam with the two closest exterior triangles on its rays."""
import numpy as np
from PIL import Image,ImageDraw

from berth_gear_sight import depths
from berth_panels653 import L,read,ref,surfaces,ue_basis,write,xyz


def run():
    base=L/'Automation/Evidence/Notch713'
    out=base/'hood-seam'
    out.mkdir(exist_ok=True)
    tris,labels,slots,sources=surfaces()
    results={}
    for h in (720,1080):
        folder=base/'normal/shipping'/str(h)
        name='approach-near.png'
        img=Image.open(folder/name).convert('RGB')
        rec=read(folder/'captures.json')
        assert ref(folder/name)['sha256']==rec['images'][name]
        shot=next(s for s in rec['samples'] if s['file']==name)
        c=(tris-xyz(shot['camera']))@ue_basis(xyz(shot['rotation'])).T
        assert c[:,:,0].min()>0
        inv=1/c[:,:,0]
        w=img.width
        f=w*.5/np.tan(np.radians(shot['fov']*.5))
        uv=np.array([w/2,h/2])+c[:,:,1:]*inv[:,:,None]*[f,-f]
        # Straight middle section only. Avoid lamps, corner intersections and the windshield below it.
        scale=h/720
        x,y,r,b=[round(v*scale) for v in (530,324,694,343)]
        lo,hi=uv.min(1),uv.max(1)
        keep=np.where((lo[:,0]<r)&(hi[:,0]>x)&(lo[:,1]<b)&(hi[:,1]>y))[0]
        part=np.full((b-y,r-x),-1)
        runner=part.copy()
        gap=np.full(part.shape,np.nan)
        for iy,ix in np.ndindex(part.shape):
            d=depths(uv[keep],inv[keep],np.array([ix+x+.5,iy+y+.5]))
            hits=np.flatnonzero(d>0)
            if len(hits)<2:continue
            j,k=hits[np.argsort(d[hits])[-2:][::-1]]
            part[iy,ix],runner[iy,ix]=keep[j],keep[k]
            gap[iy,ix]=1/d[k]-1/d[j]
        crop=img.crop((x,y,r,b))
        gray=np.array(crop.convert('L'),dtype=float)
        # Strongest local dark trough along each column, relative to its two flanks.
        rad=max(2,round(3*scale))
        contrast=(gray[:-2*rad]+gray[2*rad:])/2-gray[rad:-rad]
        rows=contrast.argmax(0)+rad
        cols=np.arange(r-x)
        amplitude=contrast.max(0)
        def describe(take):
            rr,cc=rows[take],cols[take]
            valid=(part[rr,cc]>=0)
            rr,cc=rr[valid],cc[valid]
            first=part[rr,cc];second=runner[rr,cc]
            pairs=[f'{labels[i]}/{slots[i]} -> {labels[j]}/{slots[j]}' for i,j in zip(first,second)]
            from collections import Counter
            return dict(columns=int(take.sum()),rays=len(pairs),pairs=dict(Counter(pairs).most_common()),
                        nearCoplanarUnder0p01cm=int(np.sum(gap[rr,cc]<.01)),
                        gapCmPercentiles=np.percentile(gap[rr,cc],[0,10,50,90,100]).tolist() if len(rr) else [])
        board=img.copy()
        g=ImageDraw.Draw(board)
        g.rectangle((x-2,y-2,r+1,b+1),outline='#ffbc57')
        board.save(out/f'location-{h}.png')
        results[h]=dict(frame=ref(folder/name),roi=[x,y,r,b],allColumns=describe(cols>=0),
                        darkColumns=describe(amplitude>=6),medianTroughContrast=float(np.median(amplitude)),
                        observedTroughRangeY=[int(y+rows.min()),int(y+rows.max())])
    write(out/'readback.json',dict(camera='MAIN713 approach-near, world eye to exterior source coordinates.',
          limitations='Two closest two-sided source triangles at pixel centres. Runtime LOD, material opacity, temporal shading and GPU depth precision are not measured.',
          views=results,sources=sources))
    for h,row in results.items():print(h,row['darkColumns'])


if __name__=='__main__':run()
