"""Verify the frozen handoff, then mount only the new display mesh in a private MAIN701 run."""
import sys
from pathlib import Path

if __name__=='__main__' and sys.argv[1:]==['build']:
    # The build and capture workflows each have a different legacy shipping module.
    from beacon_distance671 import build, lab
    sys.path.insert(0,str(lab/'Tools'))
    from Build516 import benchmark
    from Workflow.resource_budget import reserve
    dest=lab/'Automation/Evidence/Bench706/candidate'
    archived=dest/'source/WayfarerOuterArt.cpp'
    if archived.exists():
        import hashlib
        import json
        receipt=json.loads((dest/'build.json').read_bytes())
        expected=receipt['sourceHashes']['WayfarerRuntime/Private/WayfarerOuterArt.cpp']
        assert hashlib.sha256(archived.read_bytes()).hexdigest()==expected
        with (dest/receipt['binary']).open('rb') as binary:
            assert hashlib.file_digest(binary,'sha256').hexdigest()==receipt['sha256']
        print('Reusing archived MAIN706 Shipping executable',receipt['sha256'])
        raise SystemExit
    benchmark.g.guard.require_no_authorization(benchmark.g.guard.processes(),dest/'build-authorization.json',0)
    with reserve('build'):build(dest,701)
    raise SystemExit

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from crew_module_review import game, import_and_reopen, observe_stop_request
from launch_channel import unpack
from left_face699 import first_hits, site, ue_basis, xyz

out=game.lab/'Automation/Evidence/Bench706/candidate'
family=game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
asset='/Game/World428/Bench706/SM_W11_BenchChute706'


def admit():
    hand=game.read(family/'handoff-main706-bench-chute.json')['deliver']
    pkg=family/'candidate-bench-chute-p0'
    sums=pkg/'SHA256SUMS.txt'
    assert game.digest(sums)==hand['sha256sums']=='670e5800b7bc495be448f0903f65c8ff2aea8163ddb1b13f68b12321e3e6021e'
    files={sums}
    for line in sums.read_text('utf-8-sig').splitlines():
        sha,name=line.split(maxsplit=1)
        p=(pkg/name).resolve()
        assert p.is_relative_to(pkg) and p not in files and game.digest(p)==sha
        files.add(p)
    assert files=={p for p in pkg.rglob('*') if p.is_file()} and len(files)==17
    b=game.read(pkg/'data/binding.json')
    row=game.read(pkg/'data/build-report.json')['row']
    src=pkg/hand['fbx']['path']
    m=unpack(src)
    assert m['names']==[s['fbxName'] for s in b['slots']]
    counts=np.bincount(m['slots']).tolist()
    assert counts==[64,108,808] and game.digest(src)==hand['fbx']['sha256']
    assert row['id']=='belt_mine/chute706' and row['locationUeCm']==[-4600,12145,-205] and row['scale']==1
    axes=[a+'AxisUe' for a in 'xyz']
    np.testing.assert_array_equal([row[k] for k in axes],np.eye(3))
    vertices=m['vertices'][:,[1,0,2]]+row['locationUeCm']
    bounds=np.array([vertices.min(0),vertices.max(0)])
    tris=m['tris'][...,[1,0,2]]*.01+np.array(row['locationUeCm'])*.01
    trial=np.load(pkg/'data/mesh-site.npz')
    # FBX reverses winding; match triangle corners and keep the author's part IDs.
    distances=np.linalg.norm(tris[:,:,None]-trial['NEW'][:,None,:],axis=3)
    assert np.max(distances.min(axis=1))<1.e-5 and np.max(distances.min(axis=2))<1.e-5
    scene=site()[0]
    # 004 consists of three solid rectangular steps; 009 is the deck slab.
    from greybox import overlaps
    contacts={}
    for key,boxes in [('004',scene['004'].reshape(3,12,3,3)),('009',[scene['009']])]:
        contacts[key]=sorted(str(g) for g in np.unique(trial['GRP']) if any(
            overlaps(tris[trial['GRP']==g],[t.min((0,1)),t.max((0,1))]) for t in boxes))
    assert set(contacts['004'])=={'oreBench','lipPlate'} and set(contacts['009'])=={'legs','skids'},contacts
    ref=game.read(game.lab/'Automation/Evidence/YardBoom701/normal-r2/packaged-world/review.json')['actual']
    assert game.digest(Path(ref['path']))==ref['sha256']==game.digest(game.lab/'Content/World428/Data/assembly.json')
    assembly=game.read(Path(ref['path']))
    assert not any(r['id']==row['id'] for r in assembly['pieces'])
    assembly['pieces'].append(dict({k:row[k] for k in ['id','locationUeCm','scale',*axes]},site='belt_mine',asset=asset,forcedLod=1,boundsUeCm=bounds.tolist()))
    assembly['instances']+=1
    out.mkdir(parents=True,exist_ok=True)
    game.write(out/'assembly-candidate.json',assembly)
    game.write(out/'admission.json',dict(files=len(files),asset=asset,fbx=str(src),fbxSHA=game.digest(src),manifestSHA=game.digest(sums),
        slots=m['names'],counts=counts,materialPaths=[s['bind'] for s in b['slots']],locationUeCm=row['locationUeCm'],
        extentCm=sorted((bounds[1]-bounds[0]).tolist()),siteBoundsCm=bounds.tolist(),contactParts=contacts))


def capture(h):
    folder=out/'shipping'/str(h)
    build=game.read(out/'build.json')
    binary=out/build['binary']
    assert build['hostRestored'] and build['ordinarySources'] and build['baseContent']==701 and game.digest(binary)==build['sha256']
    if not (folder/'captures.json').exists():
        game.capture('Cavern615',binary=binary,folder=folder,height=h,bundle_dir=out/'bundle',base_version=701)
    reference=out.parent/'baseline'/str(h)
    images=[]
    shots=[]
    for d in (reference,folder):
        report=game.read(d/'captures.json')
        assert report['images']['berth-wide.png']==game.digest(d/'berth-wide.png')
        shots.append(next(s for s in report['samples'] if s['file']=='berth-wide.png'))
        with Image.open(d/'berth-wide.png') as im:images.append(im.convert('RGB'))
    assert report['clientSha256']==build['sha256']
    assert all(shots[0][k]==shots[1][k] for k in ('camera','siteCameraCm','siteRoot','rotation','fov','exposure','phase','external'))
    box=tuple(round(v*h/720) for v in (334,166,434,264))
    crops=[im.crop(box) for im in images]
    delta=np.abs(np.asarray(crops[1],dtype='int16')-np.asarray(crops[0],dtype='int16')).max(2)
    trial=np.load(family/'candidate-bench-chute-p0/data/mesh-site.npz')
    eye=xyz(shots[1]['siteCameraCm'])/100
    axes=ue_basis(xyz(shots[1]['rotation']))@ue_basis(xyz(shots[1]['siteRoot'].split('|')[1])).T
    f=h*8/9/np.tan(np.deg2rad(shots[1]['fov']/2))
    _,owner,idx=first_hits({'chute':trial['NEW']},eye,axes,f,np.arange(box[0],box[2])+.5,np.arange(box[1],box[3])+.5,h)
    projection={}
    for group in ('chuteWall','chuteFloor','oreChute','oreStream','heap','binWall'):
        mask=(owner==0)&(trial['GRP'][idx]==group)
        projection[group]=dict(projected=int(mask.sum()),deltaAbove8=int((delta[mask]>8).sum()))
    w,hh=crops[0].size
    sheet=Image.new('RGB',(2*w+8,hh+24),'#18212b')
    pen=ImageDraw.Draw(sheet)
    ft=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14)
    for i,im in enumerate(crops):
        sheet.paste(im,(i*(w+8),24))
        pen.text((i*(w+8)+3,2),('现装','短槽和料箱')[i],font=ft,fill='white')
    sheet.save(folder/'berth-detail.png')
    game.write(folder/'comparison.json',dict(sameViewAndExposure=True,stock=game.digest(reference/'berth-wide.png'),
        candidate=game.digest(folder/'berth-wide.png'),maxDelta=int(delta.max()),pixelsOver8=int((delta>8).sum()),roi=box,
        projectedParts=projection))


if __name__=='__main__':
    action=sys.argv[1]
    observe_stop_request()
    if action=='admit':admit()
    elif action=='import':
        game.guard.idle(game.host)
        import_and_reopen(out)
    elif action=='cook':game.bundle(out,Path(asset[6:]),'Bench706Cook',assembly=game.read(out/'assembly-candidate.json'))
    elif action in ('720','1080'):capture(int(action))
    else:raise SystemExit('admit | import | cook | build | 720 | 1080')
