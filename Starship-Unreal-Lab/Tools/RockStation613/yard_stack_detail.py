"""Project the existing Meadow cargo hardware into the MAIN701 ordinary cockpit frames."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np
from PIL import Image

from left_face699 import first_hits, unpack, xyz, ue_basis

lab = Path(__file__).resolve().parents[2]
evidence = lab/'Automation/Evidence'
current = evidence/'YardBoom701'
out = evidence/'YardStacks702'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_hardware():
    scope = read(current/'scope.json')
    record = scope['lods']['0']
    path = Path(record['file'])
    obj = path.parent.parent/'obj'/path.with_suffix('.obj').name
    assert digest(path)==record['sha256'] and digest(obj)==record['objSHA']
    mesh = unpack(path)
    labels = []
    for line in obj.read_text().splitlines():
        if line.startswith('g '):
            name = line.split()[1]
        if line.startswith('f '):
            labels.append(name)
    assert len(labels)==len(mesh['tris'])
    offset = np.array(scope['row']['locationUeCm'])/100
    all_faces = mesh['tris'][:,:,[1,0,2]]*.01+offset
    dark = mesh['names'].index('MI_AGP006_StructureDark')
    hardware = {'posts': [], 'bars': []}
    for i in range(5):
        for j in range(2):
            ids = np.flatnonzero((np.array(labels)==f'stack_{i}_{j}')&(mesh['slots']==dark))
            assert len(ids)==216
            for block in ids.reshape(-1,12):
                faces = all_faces[block]
                height = np.ptp(faces[:,:,2])
                assert np.isclose(height,7.2) or np.isclose(height,6.4)
                hardware['posts' if height>7 else 'bars'].extend(faces)
    admission = read(current/'admission.json')
    live_fbx = Path(admission['fbx'])
    assert digest(live_fbx)==admission['fbxSHA']
    return {'installed': unpack(live_fbx)['tris'][:,:,[1,0,2]]*.01+offset,
            **{name: np.array(tris) for name,tris in hardware.items()}}


def main():
    out.mkdir(exist_ok=True)
    geometry = load_hardware()
    report = {'method':'CPU pixel-centre projection with self-occlusion in a clear part of the right window. '
                       'Overlays identify geometry; they do not simulate new lighting or temporal AA.',
              'sourceTriangles':{k:len(v) for k,v in geometry.items()},'views':{}}
    for height in (720,1080):
        folder=current/'normal-r2/shipping'/str(height)
        receipt=read(folder/'captures.json')
        path=folder/'mouth.png'
        assert digest(path)==receipt['images'][path.name]
        camera=receipt['samples'][0]
        assert camera['file']==path.name
        eye=xyz(camera['siteCameraCm'])/100
        axes=ue_basis(xyz(camera['rotation'])) @ ue_basis(xyz(camera['siteRoot'].split('|')[1])).T
        focal=height*8/9/np.tan(np.deg2rad(camera['fov']/2))
        # Window above the instrument hood, left of the silo and below the boom.
        x0,y0,x1,y1=np.array([878,282,1127,354])*height//720
        xs,ys=np.arange(x0,x1)+.5,np.arange(y0,y1)+.5
        _,owner,face=first_hits(geometry,eye,axes,focal,xs,ys,height)
        pixels=np.array(Image.open(path).convert('RGB'))
        crop=pixels[y0:y1,x0:x1]
        marked=crop.copy()
        counts={}
        for n,name,color in ((1,'posts',(38,217,199)),(2,'bars',(251,174,53))):
            mask=owner==n
            ids,areas=np.unique(face[mask]//12,return_counts=True)
            runs=[]
            for row in mask:
                edges=np.diff(np.r_[False,row,False].astype(int))
                runs.extend(np.flatnonzero(edges==-1)-np.flatnonzero(edges==1))
            counts[name]=dict(pixels=int(mask.sum()),nonzeroSolids=len(ids),
                maxPixelsOnOneSolid=int(areas.max(initial=0)),medianHorizontalRun=float(np.median(runs)) if runs else 0)
            marked[mask]=color
        comparison=Image.new('RGB',(int(x1-x0),int((y1-y0)*2+4)),(70,70,70))
        comparison.paste(Image.fromarray(crop),(0,0))
        comparison.paste(Image.fromarray(marked),(0,int(y1-y0+4)))
        comparison.save(out/f'hardware-{height}.png')
        report['views'][str(height)]=dict(photo=str(path),sha256=digest(path),roi=[int(v) for v in (x0,y0,x1,y1)],**counts)
    (out/'visibility.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report['views'],ensure_ascii=True))


def compare_trial(height):
    trial=out/'shipping'/str(height)
    stock=current/'normal-r2/shipping'/str(height)
    a,b=(read(d/'captures.json') for d in (stock,trial))
    for before,after in zip(a['samples'],b['samples'],strict=True):
        for key in ('siteCameraCm','siteRoot','rotation','fov','exposure','body','seated','external','file'):
            assert before[key]==after[key],key
    assert a['clientSha256']==b['clientSha256']
    frames=[]
    for folder,data in ((stock,a),(trial,b)):
        pair=[]
        for name in ('mouth.png','mouth-stock.png'):
            assert digest(folder/name)==data['images'][name]
            pair.append(np.array(Image.open(folder/name).convert('RGB')).astype(np.int16))
        frames.append(pair)
    before,after=frames[0][0],frames[1][0]
    control=np.abs(frames[1][1]-frames[0][1]).max(axis=2)
    geometry=load_hardware()['installed']
    cam=b['samples'][0]
    axes=ue_basis(xyz(cam['rotation'])) @ ue_basis(xyz(cam['siteRoot'].split('|')[1])).T
    x0,y0,x1,y1=read(out/'visibility.json')['views'][str(height)]['roi']
    region=np.s_[y0:y1,x0:x1]
    _,_,faces=first_hits({'yard':geometry},xyz(cam['siteCameraCm'])/100,axes,
        height*8/9/np.tan(np.deg2rad(cam['fov']/2)),np.arange(x0,x1)+.5,np.arange(y0,y1)+.5,height)
    mask=np.isin(faces,read(out/'panel-study.json')['removedFaces'])
    delta=np.abs(after-before).max(axis=2)[region]
    assert mask.any()
    report=dict(ordinaryExe=a['clientSha256'],before=str(stock/'mouth.png'),after=str(trial/'mouth.png'),
        beforeSHA=a['images']['mouth.png'],afterSHA=b['images']['mouth.png'],roi=[x0,y0,x1,y1],facePixels=int(mask.sum()),
        nativeDeltaAbove6=int((delta[mask]>6).sum()),nativeDeltaP95=float(np.percentile(delta[mask],95)),
        controlDeltaP95=float(np.percentile(control[region][mask],95)),comparison='same camera, exposure and executable; isolated content mounted')
    board=Image.new('RGB',(x1-x0,(y1-y0)*2+4),(72,72,72))
    for im,dy in ((before,0),(after,y1-y0+4)):
        board.paste(Image.fromarray(im[region].astype('uint8')),(0,dy))
    board.save(out/f'panel-pair-{height}.png')
    (out/f'comparison-{height}.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(report)


if __name__=='__main__':
    if len(sys.argv)>1:
        compare_trial(int(sys.argv[1]))
    else:
        main()
