"""Isolated berth service cover against the released MAIN665 scene."""
import sys
from pathlib import Path
if __name__=='__main__' and sys.argv[1:]==['build']:
    from beacon_distance671 import build
    build(Path(__file__).resolve().parents[2]/'Automation/Evidence/Cover674',665)
    raise SystemExit

import numpy as np
from crew_module_review import game, import_and_reopen, observe_stop_request
from launch_channel import unpack

out=game.lab/'Automation/Evidence/Cover674'
base=out.parent/'Foreground665'
family=game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
asset='/Game/World428/Finish670/Meshes/SM_W11_BerthServiceCover'


def admit():
    delivery=game.read(family/'handoff-main670-berth-service-cover.json')['deliver']
    folder=game.lab.parent/delivery['package']
    sums=folder/'SHA256SUMS.txt'
    assert game.digest(sums)==delivery['sha256sums']=='003e682d26aaa25f548247186ff0f0419fdf7a01461889503d2ce1be225b57db'
    files={sums}
    for line in sums.read_text('utf-8-sig').splitlines():
        expected,name=line.split(maxsplit=1)
        p=(folder/name).resolve()
        assert p.is_relative_to(folder) and p not in files and game.digest(p)==expected
        files.add(p)
    assert files=={p for p in folder.rglob('*') if p.is_file()} and len(files)==delivery['files']
    spec=game.read(folder/'data/binding.json')
    src=folder/spec['fbx']['path']
    model=unpack(src)
    assert len(model['tris'])==86 and model['names']==[s['slot'] for s in spec['slots']]
    counts=np.bincount(model['slots']).tolist()
    assert counts==[34,52]
    table_path=game.lab/'Content/World428/Data/assembly.json'
    installed=game.read(base/'desktop-installation.json')
    table=game.read(table_path)
    packed=game.read(base/'normal/packaged-world/review.json')['actual']
    assert game.digest(table_path)==packed['sha256'] and game.digest(Path(installed['executable']))==installed['executableSha256']
    transform=spec['newRow']
    row={key:transform[key] for key in ('id','locationUeCm','xAxisUe','yAxisUe','zAxisUe','scale')}
    assert row['xAxisUe']==[1,0,0] and row['yAxisUe']==[0,1,0] and row['zAxisUe']==[0,0,1] and row['scale']==1
    assert not any(r['id']==row['id'] for r in table['pieces'])
    vertices=model['vertices'][:,[1,0,2]]+row['locationUeCm']
    bounds=np.array([vertices.min(axis=0),vertices.max(axis=0)])
    slab=next(r for r in table['pieces'] if r['id']=='belt_mine/009')
    lo,hi=np.array(slab['boundsUeCm'])
    assert np.all(bounds[0,:2]>lo[:2]) and np.all(bounds[1,:2]<hi[:2])
    assert np.allclose(bounds[:,2]-hi[2],[0,1.2])
    row.update(site='belt_mine',asset=asset,forcedLod=1,boundsUeCm=bounds.tolist())
    table['pieces'].append(row)
    table['instances']+=1
    out.mkdir(exist_ok=True)
    game.write(out/'assembly-candidate.json',table)
    game.write(out/'admission.json',dict(asset=asset,fbx=str(src),fbxSHA=game.digest(src),manifestSHA=game.digest(sums),
        slots=model['names'],counts=counts,materialPaths=[s['material'] for s in spec['slots']],files=len(files),
        extentCm=sorted((bounds[1]-bounds[0]).tolist()),deckTopCm=float(hi[2]),siteBoundsCm=bounds.tolist()))


def capture(height):
    from desktop_capture import metrics
    from mouth624_review import same_view
    rec=game.read(out/'build.json')
    binary=out/rec['binary']
    assert rec['baseContent']==665 and rec['hostRestored'] and game.digest(binary)==rec['sha256']
    folder=out/'shipping'/str(height)
    game.capture('Cavern615',binary=binary,folder=folder,height=height,bundle_dir=out/'bundle',base_version=665)
    route=game.read(folder/'phase-108.json')['presentationMetrics']
    metrics(route)
    ref=base/f'terminal/shipping/{height}'
    a=next(s for s in game.read(ref/'phase-108.json')['presentationMetrics']['samples'] if s['file']=='berth-wide.png')
    b=next(s for s in route['samples'] if s['file']==a['file'])
    same_view(a,b)
    game.write(folder/'berth-comparison.json',dict(sameView=True,baselineSHA=game.digest(ref/a['file']),
        candidateSHA=game.digest(folder/a['file']),exeSHA=rec['sha256'],bundle=game.read(out/'bundle/files.json')))


def compare(height):
    from PIL import Image, ImageDraw, ImageFont
    folder=out/'shipping'/str(height)
    frames=[base/f'terminal/shipping/{height}/berth-wide.png',folder/'berth-wide.png']
    record=game.read(folder/'berth-comparison.json')
    assert [game.digest(p) for p in frames]==[record['baselineSHA'],record['candidateSHA']]
    images=[Image.open(p).convert('RGB') for p in frames]
    window=game.read(family/'candidate-berth-service-cover-p0/data/estimate.json')['pixelWindow']
    scale=height/720
    a,b,c,d=[round(i*scale) for i in window]
    delta=np.max(abs(np.asarray(images[0]).astype(int)-np.asarray(images[1]).astype(int)),axis=2)
    area=delta[b:d+1,a:c+1]
    # Same-sized sample just to the right on the same deck for reference.
    ref=delta[b:d+1,c+1:2*c-a+2]
    stats=dict(height=height,expectedWindow=[a,b,c,d],changedOver8=int((area>8).sum()),
               adjacentChangedOver8=int((ref>8).sum()),peak=int(area.max()),baseline=str(frames[0]),candidate=str(frames[1]))
    from beacon664_compare import xyz,ue_basis
    shot=next(s for s in game.read(folder/'phase-108.json')['presentationMetrics']['samples'] if s['file']=='berth-wide.png')
    basis=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    eye=xyz(shot['siteCameraCm'])/100
    w,h=images[0].size
    focal=w/2/np.tan(np.deg2rad(shot['fov']/2))
    yy,xx=np.mgrid[b:d+1,a:c+1]
    ray=basis[0]+(xx[...,None]+.5-w/2)/focal*basis[1]-(yy[...,None]+.5-h/2)/focal*basis[2]
    point=eye+ray*((-2.05+.008-eye[2])/ray[:,:,2:3])
    rx,ry=point[:,:,0]-35.,point[:,:,1]-64.65
    # Sample the interiors of the 40 cm frame strips, excluding the four corners.
    regions={'north':(abs(rx)<2.45)&(ry>1.55)&(ry<1.95),'south':(abs(rx)<2.45)&(ry< -1.55)&(ry> -1.95),
             'east':(abs(ry)<1.45)&(rx>2.55)&(rx<2.95),'west':(abs(ry)<1.45)&(rx< -2.55)&(rx> -2.95)}
    change=(np.asarray(images[0])[b:d+1,a:c+1].astype(float)-np.asarray(images[1])[b:d+1,a:c+1])@[.2126,.7152,.0722]
    stats['frameDarkening']={k:dict(pixelCentres=int(v.sum()),median=round(float(np.median(change[v])),2),
                                     over8=int((change[v]>8).sum())) for k,v in regions.items()}
    game.write(folder/'local-contrast.json',stats)
    box=tuple(round(v*scale) for v in (0,244,390,425))
    w,h=box[2]-box[0],box[3]-box[1]
    board=Image.new('RGB',(2*w+8,h+36),'#192228')
    draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
    for i,(im,caption) in enumerate(zip(images,('现装甲板','检修盖候选'))):
        offset=i*(w+8)
        board.paste(im.crop(box),(offset,36))
        draw.text((offset+8,4),caption,font=font,fill='white')
    board.save(folder/'berth-detail.png')
    print(stats)


if __name__=='__main__':
    observe_stop_request()
    action=sys.argv[1]
    if action=='prepare':
        admit()
        game.guard.idle(game.host)
        import_and_reopen(out)
    elif action=='cook':
        game.bundle(out,Path(asset[6:]),'Cover674Cook',assembly=game.read(out/'assembly-candidate.json'))
    elif action in ('720','1080'):
        capture(int(action))
    elif action=='compare':
        compare(int(sys.argv[2]))
