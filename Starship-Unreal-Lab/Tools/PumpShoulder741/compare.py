"""Compare the two player cameras at original scale with the accepted pump station stills."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from review import BASE, CHECKED, E, OUT, PARENT, POSES, read, sha, write
from PumpMount739.compare import pair


def seam(image, x0,x1,y0,y1):
    luma=np.asarray(image,dtype=float)@np.array([.2126,.7152,.0722])
    # The same front span, clear of both mouth flanges, the clamp and the seat.
    rows=luma[y0:y1,x0:x1]
    drops=np.maximum(0.,-np.diff(rows,axis=0))
    return {'medianStrongestDownstep':round(float(np.median(drops.max(axis=0))),2),
            'medianStrongestDownstepToTotal':round(float(np.median(drops.max(axis=0)/np.maximum(1,drops.sum(axis=0)))),3)}


def flat_paint(image,rect):
    patch=np.asarray(image.crop(rect),dtype='int16')
    r,g,b=patch.transpose(2,0,1)
    return dict(medianRGB=np.median(patch.reshape(-1,3),axis=0).tolist(),
                greenCoverage=float(((g>r+3)&(g>b+4)).mean()),
                adjacentVariation95=float(np.percentile(np.abs(np.diff(patch,axis=0)),95)))


def main():
    build=read(OUT/'build-shipping/build.json')
    source=read(CHECKED/'geometry.json')
    artwork=CHECKED/'comparison'
    artwork.mkdir(exist_ok=True)
    mi=read(CHECKED/'reopen.json')
    assert mi['parent']==PARENT+'.M_K01_Surface'
    checks={}
    for h in (720,1080):
        base=BASE/'shipping'/str(h)
        current=CHECKED/'candidate'/str(h)
        stock=read(base/'captures.json')
        verified=read(current/'captures.json')
        report=read(current/'phase-110.json')
        safety=read(current/'client-safety.json')
        assert verified['clientSha256']==build['sha256'] and verified['testOnly']
        assert report['actualPackagedClient'] and report['passed'] and report['presentationMetrics']['normalEntry']
        assert all(not report[k] for k in ('osInput','personalSaveAccessed','nativeWindow'))
        assert safety['exitCode']==safety['windows']==safety['endpoints']==0
        assert sha(current/'crew-seed.json')==sha(base/'crew-seed.json')
        names={r['name'] for r in report['checks'] if r['pass']}
        assert {'C02 production wheel and pipe gland are installed','C02 wheel turns 45 degrees and gland stays on the pipe',
                'retest restores circulation and repeated input cannot bill twice'}<=names
        results={}
        for filename in POSES:
            assert verified['images'][filename]==sha(current/filename) and stock['images'][filename]==sha(base/filename)
            old=next(s for s in stock['samples'] if s['file']==filename)
            new=next(s for s in verified['samples'] if s['file']==filename)
            assert new==old
            before,after=(Image.open(d/filename).convert('RGB') for d in (base,current))
            assert before.size==after.size==(h*16//9,h)
            near=filename=='pump-withdraw.png'
            # This is the original green wall below the bevel, clear of the lips.
            # The center of the cast wall must still have the stock paint in Shipping.
            flat=(623,474,731,493) if near else (615,348,681,370)
            flat=tuple(round(v*h/720) for v in flat)
            paint=[flat_paint(im,flat) for im in (before,after)]
            assert min(s['greenCoverage'] for s in paint)>.98, (h,filename,paint)
            assert max(abs(a-b) for a,b in zip(paint[0]['medianRGB'],paint[1]['medianRGB']))<=4, paint
            assert paint[1]['adjacentVariation95']<=paint[0]['adjacentVariation95']+2, paint
            box=(796,508,1550,885) if near else (552,291,822,417)
            scale=h/(1080 if near else 720)
            rect=tuple(round(i*scale) for i in box)
            delta=np.abs(np.asarray(after,dtype='int16')-np.asarray(before,dtype='int16')).max(axis=2)
            x,y,X,Y=rect
            inside=int(np.sum(delta[y:Y,x:X]>8))
            outside=int(np.sum(delta>8))-inside
            results[filename]=dict(stock=str((base/filename).relative_to(E)),stockSHA=stock['images'][filename],
                                   candidate=str((current/filename).relative_to(E)),candidateSHA=verified['images'][filename],
                                   roi=rect,insideDeltaOver8=inside,outsideDeltaOver8=outside,
                                   eye=new['cameraLocal'],target=new['targetLocal'],untouchedPaint=paint,paintRectangle=flat)
            assert inside>0,(h,filename)
            labels=['现装 · 维修区','B · 壳肩圆角']
            if h==720 and not near:
                crops=[im.crop((493,222,971,578)) for im in (before,after)]
                pair(crops,labels,artwork/'service-720.png')
            if h==1080 and near:
                pair([im.crop((801,518,1555,884)) for im in (before,after)],labels,artwork/'withdraw-1080.png')
                pair([im.crop((898,598,1370,755)) for im in (before,after)],labels,artwork/'shoulder-detail-1080.png')
                results[filename]['shoulderGradient']=[seam(im,1010,1208,644,700) for im in (before,after)]
        fixed=read(current/'repaired.json')
        initial=read(current/'stocked.json')
        installs=lambda s:sum(r.get('kind')=='pump_install' for r in s['economy']['ledger'])
        assert fixed['voyage']['resolved'] and installs(fixed)-installs(initial)==1
        checks[str(h)]=dict(sameSeedSHA=sha(current/'crew-seed.json'),shots=results,
                            restoredCirculation=True,addedInstallEntries=1,safety=safety)
    write(artwork/'review.json',dict(source=source['source'],testOnly=True,desktopInstalled=False,
            triangles=[r['triangles'] for r in source['lods']],meshes=mi,privateFinish=read(OUT/'finish.json'),
            candidateExecutable=build['sha256'],resolutions=checks))
    print('Compared both ordinary-client camera pairs at 720 and 1080; inspection boards in',artwork)

if __name__=='__main__':
    main()

