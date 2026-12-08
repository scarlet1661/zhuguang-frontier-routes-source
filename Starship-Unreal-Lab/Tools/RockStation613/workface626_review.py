"""Read the changed surface against the haul gallery and compare the two berth photographs."""
import sys
import os
import shutil
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
from workface626 import baseline, normal, out, game, inputs, unpack
from workface_delta import face_key
from mouth624_review import same_view
from mouth_review import board
from Workflow import acceptance, plan

def clearance():
    base, selected=inputs()
    model=unpack(Path(game.read(out/'admission.json')['fbx']))
    fixed={face_key(base,i) for i in range(len(base['tris'])) if i not in selected}
    changed=[i for i in range(len(model['tris'])) if face_key(model,i) not in fixed]
    patch=model['tris'][changed][:,:,[1,0,2]]/100
    assert len(patch)==208
    source=baseline.parent/'RockStation613/author-p0/drift-source.json'
    gallery=game.read(source)[0]
    verts=np.asarray(gallery['cutterVertices'])/100
    faces=verts[np.asarray(gallery['cutterTriangles'])]
    edges=np.roll(faces,-1,axis=1)-faces
    normals=np.cross(edges[:,0],edges[:,1])
    gaps=[]
    for triangle in patch:
        e=np.roll(triangle,-1,axis=0)-triangle
        axes=np.vstack((np.eye(3),np.cross(e[0],e[1]),normals,
            np.cross(e[:,None,:],edges.reshape(-1,3)[None,:,:]).reshape(-1,3)))
        axes=axes[np.linalg.norm(axes,axis=1)>1e-9]
        axes/=np.linalg.norm(axes,axis=1)[:,None]
        a=triangle@axes.T
        b=verts@axes.T
        gap=max((a.min(0)-b.max(0)).max(),(b.min(0)-a.max(0)).max())
        assert gap>0, 'A changed triangle needs an exact intersection check'
        gaps.append(float(gap))
    game.write(out/'clearance.json',dict(checkedFaces=len(changed),separationLowerBoundM=min(gaps),
        cutterSourceSHA=game.digest(source),inheritedOutsideDomain=1018))

def compare(h):
    old,new=[p/f'terminal/shipping/{h}' for p in (baseline,out)]
    prior,current=[game.read(f/'phase-108.json')['presentationMetrics'] for f in (old,new)]
    assert current['rimAtBerth'] and current['wallAtBerth'] and current['manualAndResume']
    photos=[]
    for a,b in zip(prior['samples'],current['samples'],strict=True):
        same_view(a,b)
        name=b['file']
        paths=[f/name for f in (old,new)]
        digests=[game.digest(p) for p in paths]
        assert digests==[game.read(p.parent/'originals.json')[name] for p in paths]
        photo=dict(height=h,state=Path(name).stem,path=str(paths[1]),sha256=digests[1],
            previousSHA=digests[0],sourceReceipt=str(normal/f'client{h}.json'))
        photos.append(photo)
        if name=='berth-wide.png':
            imgs=[Image.open(p).convert('RGB') for p in paths]
            box=tuple(round(x*h/720) for x in (640,65,915,230))
            board(*imgs,box,'泊位回望　｜　储罐后方的开采面',
                f'{h}p　·　同机位、同曝光　·　下方为局部',
                out/f'泊位对照-{h}.jpg',labels=('MAIN624','MAIN626 采台缺口'))
            delta=np.abs(np.asarray(imgs[1],dtype=np.int16)-np.asarray(imgs[0],dtype=np.int16)).max(axis=-1)
            x,y,r,bottom=box
            photo['cropPixelsChangedAbove6']=int((delta[y:bottom,x:r]>6).sum())
    game.write(out/f'comparison-{h}.json',photos)

def approve():
    decision=game.read(out/'visual-decision.json')
    assert decision['accepted']
    images=[r for h in (720,1080) for r in game.read(out/f'comparison-{h}.json')]
    assert decision['reviewedImages']=={r['path']:r['sha256'] for r in images}
    p=game.read(normal/'acceptance-plan.json')
    table=out/'assembly-candidate.json'
    old=game.read(baseline/'assembly-candidate.json')
    new=game.read(table)
    wall,=[r for r in new['pieces'] if r['id']=='belt_mine/north-wall624']
    assert wall['asset']==game.read(out/'reopen.json')['asset']
    wall['asset']=game.read(baseline/'asset.json')['asset']
    assert new==old and game.read(normal/'packaged-world/review.json')['actual']['sha256']==game.digest(table)
    native=game.read(out/'reopen.json')
    assert native==game.read(out/'import.json') and not native['collisionSectionsEnabled'] and native['counts']==[906,320]
    clearance=game.read(out/'clearance.json')
    assert clearance['separationLowerBoundM']>0 and clearance['checkedFaces']==208
    assert plan.source_hashes()==p['sourceHashes']
    game.write(normal/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],deltaVerified=True,
        asset=native,delta=game.read(out/'admission.json')['delta'],clearance=clearance))
    from Session370 import capture as runner
    runner.SHOTS={108:['approach-far','approach-near','berth-wide']}
    source=out/'terminal/shipping/720'
    sha=game.read(normal/'plan.json')['normalExecutableSHA']
    assert runner.accepted(source,sha,720)
    original_read=runner.read
    def missing(path):
        data=original_read(path)
        if path==source/'phase-108.json':data['presentationMetrics']['wallAtBerth']=False
        return data
    with patch.object(runner,'read',missing):
        try:runner.accepted(source,sha,720)
        except AssertionError:pass
        else:raise AssertionError('Accepted missing candidate')
    game.write(normal/'negative.json',dict(passed=True,sourceHashes=p['sourceHashes'],missingWallRejected=True))
    game.write(normal/'workflow.json',dict(passed=True,inputHashes=p['inputs'],onlyWallReplaced=True))
    game.write(normal/'visual-review.json',dict(passed=True,sha256=sha,images=images,judgement=decision['judgement']))
    checks={}
    for name,file,flag in [('focused-native','cpu','deltaVerified'),('workflow-tests','workflow','onlyWallReplaced'),
        ('audit-negative','negative','missingWallRejected'),('normal-entry','client720','normalEntry'),
        ('affected-client-720','client720','passed'),('affected-client-1080','client1080','passed')]:
        path=normal/(file+'.json')
        checks[name]=dict(receipt=str(path),sha256=game.digest(path),assertions=['/'+flag])
    game.write(normal/'acceptance.json',dict(planSHA256=game.digest(normal/'acceptance-plan.json'),checks=checks,visualReview=str(normal/'visual-review.json')))
    game.write(normal/'acceptance-verified.json',acceptance.verify(normal,626))

def installed():
    receipt=game.read(normal/'installed.json')
    prior=game.read(baseline/'desktop-installation.json')
    exe=Path(prior['executable'])
    assert receipt['installed'] and receipt['version']==626 and game.digest(exe)==game.read(normal/'plan.json')['normalExecutableSHA']
    assert all(game.digest(Path(link['path']))==link['sha256'] and Path(link['target'])==exe for link in prior['links'])
    table=out/'assembly-candidate.json'
    live=game.lab/'Content/World428/Data/assembly.json'
    assert game.digest(live) in (prior['installedAssemblySHA'],game.digest(table))
    rel=Path('Content')/(game.read(out/'reopen.json')['asset'][6:]+'.uasset')
    src,dest=game.host/rel,game.lab/rel
    assert game.digest(src)==game.read(out/'import-asset.json')['sha256'] and (not dest.exists() or game.digest(dest)==game.digest(src))
    for f,target in ((src,dest),(table,live)):
        if target.exists() and game.digest(f)==game.digest(target):continue
        target.parent.mkdir(parents=True,exist_ok=True)
        tmp=target.with_suffix(target.suffix+'.MAIN626.tmp')
        assert not tmp.exists()
        shutil.copy2(f,tmp)
        assert game.digest(f)==game.digest(tmp)
        os.replace(tmp,target)
    prior.update(version=626,priorReceipt=str(baseline/'desktop-installation.json'),programReceipt=str(normal/'installed.json'),
        executableSha256=game.digest(exe),installedAssemblySHA=game.digest(live))
    game.write(out/'desktop-installation.json',prior)

if __name__=='__main__':
    if sys.argv[1] in ('clearance','approve','installed'):
        {'clearance':clearance,'approve':approve,'installed':installed}[sys.argv[1]]()
    else:compare(int(sys.argv[1]))
