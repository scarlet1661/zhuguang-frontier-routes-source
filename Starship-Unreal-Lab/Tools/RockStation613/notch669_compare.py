"""Match the real far-approach images to the private FBX faces at native pixel centres."""
import sys
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw
from notch669 import game, out, pack, unpack
from Foundation574.check_views import ue_basis, xyz


def packaged():
    root=Path(game.read(out/'normal/static.json')['root'])
    pak=root/'WayfarerCandidate/Content/Paks/WayfarerCandidate-Windows.pak'
    evidence=out/'packaged-environment'
    evidence.mkdir(exist_ok=True)
    extracted=evidence/'extracted'
    if not extracted.exists():
        args=[str(game.engine/'UnrealPak.exe'),str(pak),'-Extract',str(extracted),
              '-Filter=*Content/World428/Data/environment571.json','-unattended','-NoCrashDialog',
              '-notraceserver','-notracethreading','-traceautostart=0']
        game.run_tool(args,game.lab,'extract',evidence)
    path,=extracted.rglob('environment571.json')
    layout=game.read(path)
    assert layout==game.read(out/'environment-candidate.json')
    row,=[r for r in layout['instances'] if 'visualAsset' in r]
    assert row['id']=='C00' and row.pop('visualAsset')==game.read(out/'admission.json')['asset']
    assert layout==game.read(game.lab/'Content/World428/Data/environment571.json')
    game.write(evidence/'review.json',dict(sha256=game.digest(path),originalAsset=row['asset'],unchangedRows=len(layout['instances'])-1))


def mask(mesh,row,shot,h,box):
    axes=np.array([row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')])
    triangles=mesh['tris'][...,[1,0,2]]@axes*row['scale']+row['locationUeCm']
    groups=[tuple(v) for v in np.round(mesh['normals'][:,0],4)]
    counts=Counter(groups)
    basis=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    view=(triangles-xyz(shot['siteCameraCm']))@basis.T
    w=h*16//9
    focal=w/2/np.tan(np.deg2rad(shot['fov']/2))
    x=w/2+focal*view[:,:,1]/view[:,:,0]
    y=h/2-focal*view[:,:,2]/view[:,:,0]
    left,top,right,bottom=box
    yy,xx=np.mgrid[top:bottom,left:right]+.5
    depth=np.zeros(xx.shape)
    owner=np.full(xx.shape,-1)
    for i in np.where((x.max(1)>=left)&(x.min(1)<=right)&(y.max(1)>=top)&(y.min(1)<=bottom))[0]:
        a,b,c=x[i];d,e,f=y[i]
        det=(e-f)*(a-c)+(c-b)*(d-f)
        if abs(det)<1e-10: continue
        u=((e-f)*(xx-c)+(c-b)*(yy-f))/det
        v=((f-d)*(xx-c)+(a-c)*(yy-f))/det
        t=1-u-v
        inv=u/view[i,0,0]+v/view[i,1,0]+t/view[i,2,0]
        hits=(np.minimum(np.minimum(u,v),t)>=0)&(inv>depth)
        depth[hits]=inv[hits]
        owner[hits]=i
    faces=np.array([counts[g] for g in groups])
    return owner>=0,(owner>=0)&(faces[owner]==18)


def compare():
    spec=game.read(out/'admission.json')
    row=next(r for r in game.read(out/'environment-candidate.json')['instances'] if r['id']=='C00')
    report=game.read(pack/'data/build-report.json')
    old=unpack(game.lab.parent/report['source']['path'])
    new=unpack(Path(spec['fbx']))
    result={}
    for h in (720,1080):
        base=out.parent/'Foreground665/terminal/shipping'/str(h)
        current=out/'terminal/shipping'/str(h)
        trips=[game.read(p/'phase-108.json')['presentationMetrics'] for p in (base,current)]
        shots=[next(s for s in trip['samples'] if s['file']=='approach-far.png') for trip in trips]
        assert all(shots[0][k]==shots[1][k] for k in ('siteCameraCm','siteRoot','rotation','exposure','fov'))
        images=[p/'approach-far.png' for p in (base,current)]
        for path in images:
            assert game.digest(path)==game.read(path.parent/'originals.json')[path.name]
        box=[round(v*h/720) for v in (399,33,442,67)]
        pixels=[np.asarray(Image.open(p).convert('L').crop(box)).astype(float) for p in images]
        before,_=mask(old,row,shots[0],h,box)
        after,rear=mask(new,row,shots[1],h,box)
        opened=before&~after
        # A one-pixel margin removes antialiasing from the luminance comparison.
        def interior(m):
            return m & np.roll(m,1,0)&np.roll(m,-1,0)&np.roll(m,1,1)&np.roll(m,-1,1)
        sky=interior(opened)
        face=interior(rear)
        assert sky.any() and face.any(),(opened.sum(),rear.sum())
        front=after&~rear
        borders=[(rear & np.roll(front,d,ax),d,ax) for ax in (0,1) for d in (-1,1)]
        contrast=[np.concatenate([(np.roll(p,d,ax)-p)[m] for m,d,ax in borders]) for p in pixels]
        route=np.array([xyz(t['body'])/100 for t in trips[1]['track']])
        point=np.array(report['cut']['deepestPointSiteM'])
        # Bound the entire notch by the sphere around the sampled deepest point
        # containing all planar cut vertices. Subtract the ship's bounding radius.
        groups=[tuple(v) for v in np.round(new['normals'][:,0],4)]
        counts=Counter(groups)
        cut=new['tris'][[counts[g] in (13,18) for g in groups]]
        assert len(cut)==31
        axes=np.array([row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')])
        corners=(cut.reshape(-1,3)[:,[1,0,2]]@axes*row['scale']+row['locationUeCm'])/100
        notchRadius=np.linalg.norm(corners-point,axis=1).max()
        hullRadius=np.linalg.norm(np.maximum(abs(xyz(trips[1]['hullMin'])),abs(xyz(trips[1]['hullMax']))))/100
        segments=route[1:]-route[:-1]
        dist2=(segments**2).sum(axis=1)
        t=np.clip(((point-route[:-1])*segments).sum(1)/np.maximum(dist2,1e-20),0,1)
        nearest=np.linalg.norm(route[:-1]+t[:,None]*segments-point,axis=1).min()
        result[h]=dict(images=[dict(path=str(p),sha256=game.digest(p)) for p in images],
            clientSHA=game.read(current/'status.json')['sha256'],
            sameCameraAndExposure=True,skyGeometryPx=int(opened.sum()),rearGeometryPx=int(rear.sum()),
            newDarkSkyPx=int(((pixels[0]>50)&(pixels[1]<20)&opened).sum()),
            skyMedian=[float(np.median(p[sky])) for p in pixels],
            rearMedian=[float(np.median(p[face])) for p in pixels],
            medianAdjacentRockMinusRearAtEdge=[float(np.median(v)) for v in contrast],
            approachTrackHullToNotchLowerBoundM=float(nearest-notchRadius-hullRadius),
            closestSampledShipOriginToDeepestPointM=float(np.linalg.norm(route-point,axis=1).min()))
        region=tuple(round(x*h/720) for x in (286,2,470,180))
        crops=[Image.open(p).convert('RGB').crop(region) for p in images]
        w,ht=crops[0].size
        board=Image.new('RGB',(2*w+6,ht+25),'#181b1f')
        draw=ImageDraw.Draw(board)
        for i,(c,label) in enumerate(zip(crops,('MAIN665','MAIN669'))):
            x=i*(w+6)
            draw.text((x+4,5),f'{label} | {h}p 1:1',fill='white')
            board.paste(c,(x,25))
        board.save(out/f'comparison-{h}.png')
    game.write(out/'comparison.json',result)
    print(result)


if __name__=='__main__':
    if sys.argv[1:] == ['package']: packaged()
    else: compare()
