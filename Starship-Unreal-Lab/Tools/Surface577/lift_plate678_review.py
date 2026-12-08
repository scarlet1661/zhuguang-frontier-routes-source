"""Photometric comparison at the original orbit; exclude the two existing guide strips."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from berth_panels653 import family,ref,read,ue_basis,xyz,write
from diagnose import module
from lift_plate678 import L,out,mesh


def geometry():
    spec=read(mesh)
    p=spec['source']; path=L/'SourceData/FBX'/p['fbx']
    reader=module('source678',family/'candidate-port-section-p0/source/k1_fbx.py')
    original=reader.batch_models(path,wanted={p['id']})[p['id']]
    points=original['V']*[100,-100,100]
    faces=points[original['corners'].reshape(-1,3)]
    lo=points.min(0);hi=points.max(0)
    assert len(faces)==12 and np.allclose(np.unique(np.round(points,2),axis=0).shape,(8,3))
    # Confirm each original box side is present, including the top on which the carrier rolls.
    counts=[np.sum(np.all(abs(faces[:,:,axis]-bound)<.002,axis=1)) for axis in range(3) for bound in (lo[axis],hi[axis])]
    assert counts==[2]*6
    new=np.array([f['points'] for f in spec['faces']])
    assert np.all(new>=lo-.002) and np.all(new<=hi+.002)
    assert np.allclose(new.min((0,1)),lo,atol=.002) and np.allclose(new.max((0,1)),hi,atol=.002)
    write(out/'geometry.json',dict(stock=ref(path),candidate=ref(mesh),stockFaces=len(faces),newFaces=len(new),
        stockBoundsCm=[lo.tolist(),hi.tolist()],recessCm=.55,scope='Inside stock box at all common rigid poses; existing contact unchanged.'))


def review(h):
    folder=out/str(h)
    receipts=read(folder/'originals.json')
    m=read(folder/'phase-108.json')['presentationMetrics']
    shots=m['samples']
    paths=[folder/s['file'] for s in shots];data=[ref(p) for p in paths]
    assert all(d['sha256']==receipts[p.name] for p,d in zip(paths,data))
    images=[Image.open(p).convert('RGB') for p in paths]
    a,hidden,new=[np.asarray(im,dtype=np.int16) for im in images]
    w,h=images[0].size
    s=shots[0];centre=xyz(s['deckLocation']);eye=xyz(s['eye'])
    basis=ue_basis(xyz(s['rot']));focal=w/2/np.tan(np.deg2rad(s['fov']/2))
    corners=np.array([[x,y,1] for x in (-95,95) for y in (-82,82)])+centre
    view=(corners-eye)@basis.T
    screen=[w/2,h/2]+view[:,1:]*[focal,-focal]/view[:,:1]
    xmin,ymin=np.floor(screen.min(0)).astype(int); xmax,ymax=np.ceil(screen.max(0)).astype(int)
    yy,xx=np.mgrid[ymin:ymax+1,xmin:xmax+1]
    rays=basis[0]+(xx[...,None]+.5-w/2)*basis[1]/focal-(yy[...,None]+.5-h/2)*basis[2]/focal
    local=eye+rays*((s['liftTop']-eye[2])/rays[...,2:3])-centre
    x,y=local[...,0],local[...,1]
    on=(abs(x)<94)&(abs(y)<81)
    centres=(abs(x)<76)&(np.minimum.reduce([abs(y-b) for b in (-82,-28,28,82)])>9)
    delta=lambda u,v:np.max(abs(u[yy,xx]-v[yy,xx]),axis=2)
    # Hidden frame is a direct mask of pixels whose appearance depends on the stock plate.
    detects=delta(a,hidden)>8
    changes=delta(a,new)>8
    luma=[im[yy,xx]@[.2126,.7152,.0722] for im in (a,hidden,new)]
    stats={}
    stripe=next(p for p in read(L/'SourceData/RuntimeWorld/import-manifest.json')['parts'] if p['id']=='wpart_00478')
    stripeTop=stripe['boundsMax'][2]
    stripeWidth=stripe['boundsMax'][0]-stripe['boundsMin'][0]
    stripeX=(eye+rays*((stripeTop-eye[2])/rays[...,2:3]))[...,0]
    for name,area in [('deck',on),('insetCentres',centres&on),
                      ('paintCentre',centres&on&(abs(stripeX)<stripeWidth*.3)),
                      ('bothSidesOfPaint',centres&on&(abs(stripeX)>7)&(abs(stripeX)<15))]:
        stats[name]=dict(projectedPx=int(area.sum()),stockVsHiddenOver8=int((area&detects).sum()),
            stockVsCandidateOver8=int((area&changes).sum()),displayLumaMedian=[round(float(np.median(z[area])),2) for z in luma])
    crop=tuple(map(int,(xmin-22*h/720,ymin-59*h/720,xmax+23*h/720,ymax+13*h/720)))
    tiles=[im.crop(crop) for im in images]
    width,height=tiles[0].size
    board=Image.new('RGB',(width*3+10,height+26),'#192128');draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14)
    for i,txt in enumerate(('现装载板','只隐藏载板','三块内嵌面')):
        x0=i*(width+5);board.paste(tiles[i],(x0,26));draw.text((x0+3,3),txt,font=font,fill='white')
    board.save(folder/'plate-comparison.png')
    write(folder/'measurements.json',dict(originals=data,platformCentreCm=centre.tolist(),heightAboveHangarFloorCm=s['liftTop']-s['floorTop'],
        screenBounds=list(map(int,(xmin,ymin,xmax,ymax))),stripe=dict(id=stripe['id'],widthCm=stripeWidth,topCm=stripeTop,
        aboveOriginalCm=stripeTop-s['liftTop'],aboveRecessCm=stripeTop-s['liftTop']+.55),stats=stats))
    print(stats,s['liftTop']-s['floorTop'])


if __name__=='__main__':
    if sys.argv[1]=='geometry':geometry()
    else:review(int(sys.argv[1]))
