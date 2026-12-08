"""Same-camera lamp-on and lamp-off pairs, with the visible leg and floor measured separately."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from berth_panels653 import ue_basis, xyz, family, module
from gear_light690 import L, out, ref, read, write, validate


def review(height,low=False):
    root=(out/'low' if low else out)/str(height)
    receipt=read(root/'phase-108.json')
    if low:
        from gear_light690_low import validate as check
        check(receipt)
    else:
        validate(receipt)
    samples=receipt['presentationMetrics']['samples']
    cd=[s['cd'] for s in samples]
    files=[root/s['file'] for s in samples]
    hashes=read(root/'originals.json')
    assert all(ref(f)['sha256']==hashes[f.name] for f in files)
    imgs=[Image.open(f).convert('RGB') for f in files]
    w,h=imgs[0].size
    assert (w,h)==(height*16//9,height) and all(pic.size==(w,h) for pic in imgs)
    lum=np.array([np.asarray(pic)@[.2126,.7152,.0722] for pic in imgs])
    parts,labels=projected_parts(samples[0],w,h)
    def region(mask):
        vals=lum[:,mask]
        changes=np.minimum(vals[1:-1]-vals[0],vals[1:-1]-vals[-1])
        return dict(pixels=int(mask.sum()),median=[round(float(x),2) for x in np.median(vals,axis=1)],
                    brighterBy12=(changes>12).sum(1).tolist(),offPairP95=round(float(np.percentile(abs(vals[-1]-vals[0]),95)),2))
    metrics={}
    for name,predicate in [('front',lambda p:p['origin'][0]>0),('rear',lambda p:p['origin'][0]<0)]:
        metrics[name]=region(np.isin(labels,[i for i,p in enumerate(parts) if predicate(p)]))
    def rect(box):
        return tuple(round(x*h/720) for x in box)
    for key,box in [('floorNearFoot',(740,491,860,515)),('hullSide',(670,345,810,394)),('backWall',(1050,230,1150,270))]:
        x,y,X,Y=rect(box)
        mask=np.zeros((h,w),bool)
        mask[y:Y,x:X]=True
        metrics[key]=region(mask)
    crop=rect((686,401,890,519))
    tiles=[pic.crop(crop) for pic in imgs[:-1]]
    width,tall=tiles[0].size
    board=Image.new('RGB',(len(tiles)*(width+6),tall+37),'#182024')
    draw=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
    for i,(tile,intensity) in enumerate(zip(tiles,cd[:-1])):
        label=f'检修灯 {intensity:g} cd' if intensity else '现装'
        x=3+i*(width+6);draw.text((x,5),label,'white',font=font);board.paste(tile,(x,33))
    board.save(root/'native-pair.png')
    write(root/'review.json',dict(images=[ref(f) for f in files],intensityCd=cd,readings=metrics,crop=crop,
            measure='Pixel-centre masks of the eight projected gear parts, depth-tested among themselves; unrelated geometry can obscure the gear. Rectangle controls sample original image regions.'))


def projected_parts(sample,w,h):
    tags={b['mesh'][-10:] for b in sample['bindings']}
    parts=[p for p in read(L/'SourceData/import-manifest.json')['parts'] if p['id'] in tags]
    assert len(parts)==8
    meshreader=module('gear_light_mesh',family/'candidate-port-section-p0/source/k1_fbx.py')
    source=L/'SourceData/FBX'/parts[0]['fbx']
    meshes=meshreader.batch_models(source,wanted=tags)
    eye=xyz(sample['eye'])
    axes=ue_basis(xyz(sample['rot']))
    f=w*.5/np.tan(np.deg2rad(sample['fov']/2))
    labels=np.full((h,w),-1)
    depth=np.full((h,w),np.inf)
    for i,p in enumerate(parts):
        mesh=meshes[p['id']]
        pts=mesh['V']*[100,-100,100]+p['origin']
        cam=(pts-eye)@axes.T
        xy=[w/2,h/2]+cam[:,1:]/cam[:,:1]*[f,-f]
        for idx in mesh['corners'].reshape(-1,3):
            a,b,c=xy[idx]
            x,y=np.maximum(np.floor(xy[idx].min(0)).astype(int),0)
            X,Y=np.minimum(np.ceil(xy[idx].max(0)).astype(int),[w,h])
            if X<=x or Y<=y: continue
            yy,xx=np.mgrid[y:Y,x:X]
            vx,vy=b-a;wx,wy=c-a;den=vx*wy-vy*wx
            if abs(den)<1e-8:continue
            u=((xx+.5-a[0])*wy-(yy+.5-a[1])*wx)/den
            v=(vx*(yy+.5-a[1])-vy*(xx+.5-a[0]))/den
            z=1/((1-u-v)/cam[idx[0],0]+u/cam[idx[1],0]+v/cam[idx[2],0])
            hit=(u>=0)&(v>=0)&(u+v<=1)&(z<depth[y:Y,x:X])
            depth[y:Y,x:X][hit]=z[hit]
            labels[y:Y,x:X][hit]=i
    return parts,labels
    print(metrics)

if __name__=='__main__':review(int(sys.argv[1]),'--low' in sys.argv[2:])
