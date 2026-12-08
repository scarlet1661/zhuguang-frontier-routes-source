"""Compare the ordinary 624 build with the installed build on the actual voyage."""
import os
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from mouth624 import out,rim,normal,previous,table,live,game,lab
from mouth_review import board
from north_drift import xyz
from Workflow import acceptance, plan
from unittest.mock import patch


def same_view(old,new):
    for key in ('file','siteRoot','fov','phase','exposure'):
        if old[key]!=new[key]:
            raise ValueError('Different view: '+key)
    for key,tolerance in [('siteCameraCm',.02),('rotation',.001)]:
        if not np.allclose(xyz(old[key]),xyz(new[key]),atol=tolerance,rtol=0):
            raise ValueError('Different view: '+key)


def measure(height):
    old=previous/f'terminal/shipping/{height}'
    client=normal/f'client{height}.json'
    new=Path(game.read(client)['output'])
    staged=game.read(normal/'plan.json')
    assert game.read(client)['sha256']==staged['normalExecutableSHA']
    published,actual=[game.read(p/'phase-108.json')['presentationMetrics'] for p in (old,new)]
    assert actual['rimAtBerth'] and actual['wallAtBerth'] and actual['manualAndResume']
    photos=[]
    boxes={'approach-far':(510,108,891,230),'approach-near':(328,0,560,196),'berth-wide':(370,82,942,248)}
    titles={'approach-far':'2.04 公里　｜　洞口形状','approach-near':'734 米　｜　北壁与输送桁架','berth-wide':'泊位回望　｜　采切面与装载设备'}
    for a,b in zip(published['samples'],actual['samples'],strict=True):
        same_view(a,b)
        file=a['file']; state=Path(file).stem
        imgs=[]
        for parent in (old,new):
            assert game.digest(parent/file)==game.read(parent/'originals.json')[file]
            imgs.append(Image.open(parent/file).convert('RGB'))
        assert all(im.size==(height*16//9,height) for im in imgs)
        box=tuple(round(x*height/720) for x in boxes[state])
        board(*imgs,box,titles[state],f'普通客户端同机位实拍　·　{height}p　·　下排为相同区域的局部',
              out/f'{state}-{height}.jpg',labels=('桌面 MAIN619','母岩与北壁合拍 MAIN624'))
        photos.append(dict(height=height,state=state,path=str(new/file),sha256=game.digest(new/file),
                           previousSHA=game.digest(old/file),sourceReceipt=str(client)))
    game.write(out/f'comparison-{height}.json',photos)


def approve():
    p=game.read(normal/'acceptance-plan.json')
    images=[r for h in (720,1080) for r in game.read(out/f'comparison-{h}.json')]
    judgement=game.read(out/'visual-decision.json')
    assert judgement['accepted'] and judgement['reviewedImages']=={r['path']:r['sha256'] for r in images}
    packed=game.read(normal/'packaged-world/review.json')
    assert packed['passed'] and packed['actual']['sha256']==game.digest(table)
    assert p['sourceHashes']==plan.source_hashes()
    baseline=game.read(previous/'review/assembly-candidate.json')
    current=game.read(table)
    wall=current['pieces'].pop()
    current['instances']-=1
    rock,=[r for r in current['pieces'] if r['id']=='belt_mine/foundation574/rock00']
    assert rock.pop('visualAsset')==game.read(rim/'asset.json')['asset'] and current==baseline
    assert wall['asset']==game.read(out/'asset.json')['asset'] and wall['id']=='belt_mine/north-wall624'
    for k in ('locationUeCm','xAxisUe','yAxisUe','zAxisUe','scale','site','forcedLod'):
        assert rock[k]==wall[k]
    assert game.read(out/'asset.json')['collisionSectionsEnabled'] is False
    swept=game.read(rim/'changed-clearance.json')
    assert swept['hullIntersections']==swept['cameraIntersections']==0
    assert game.read(out.parent/'Transfer622/clear/gallery-clearance.json')['intersectionAfterM3']==0
    game.write(normal/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],geometryAndOriginalQuery=True,
              wall=game.read(out/'asset.json'),rim=game.read(rim/'asset.json'),sweep=swept))
    sample=game.read(previous/'terminal/shipping/720/phase-108.json')['presentationMetrics']['samples'][0]
    for key in ('siteCameraCm','exposure'):
        wrong=dict(sample)
        wrong[key]='X=0 Y=0 Z=0' if key=='siteCameraCm' else dict(sample['exposure'],bias=9)
        try:same_view(sample,wrong)
        except ValueError:pass
        else:raise AssertionError('Mismatch accepted: '+key)
    from Session370 import capture as runner
    runner.SHOTS={108:['approach-far','approach-near','berth-wide']}
    original_read=runner.read
    folder=out/'terminal/shipping/720'
    exe_hash=game.read(normal/'plan.json')['normalExecutableSHA']
    assert runner.accepted(folder,exe_hash,720)
    for key in ('rimAtBerth','wallAtBerth'):
        def missing_piece(path):
            data=original_read(path)
            if path==folder/'phase-108.json':data['presentationMetrics'][key]=False
            return data
        with patch.object(runner,'read',missing_piece):
            try:runner.accepted(folder,exe_hash,720)
            except AssertionError:pass
            else:raise AssertionError('Missing visual accepted: '+key)
    game.write(normal/'audit-negative.json',dict(passed=True,sourceHashes=p['sourceHashes'],missingRimOrWallRejected=True,
              wrongCameraAndExposureRejected=True))
    game.write(normal/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],tableAndTwoPrivateMeshesVerified=True))
    game.write(normal/'visual-review.json',dict(passed=True,sha256=game.read(normal/'plan.json')['normalExecutableSHA'],
        images=images,judgement=judgement['judgement']))
    rows=[('workflow-tests','workflow-tests','tableAndTwoPrivateMeshesVerified'),('audit-negative','audit-negative','missingRimOrWallRejected'),
          ('focused-native','cpu','geometryAndOriginalQuery'),('affected-client-720','client720','passed'),
          ('affected-client-1080','client1080','passed'),('normal-entry','client720','normalEntry')]
    refs={}
    for name,file,flag in rows:
        path=normal/(file+'.json')
        refs[name]=dict(receipt=str(path),sha256=game.digest(path),assertions=['/'+flag])
    game.write(normal/'acceptance.json',dict(planSHA256=game.digest(normal/'acceptance-plan.json'),checks=refs,visualReview=str(normal/'visual-review.json')))
    game.write(normal/'acceptance-verified.json',acceptance.verify(normal,624))


def finish_install():
    receipt=game.read(normal/'installed.json')
    assert receipt['installed'] and receipt['version']==624
    prior=game.read(previous/'desktop-installation.json')
    exe=Path(prior['executable'])
    assert game.digest(exe)==game.read(normal/'plan.json')['normalExecutableSHA']
    for link in prior['links']:
        assert game.digest(Path(link['path']))==link['sha256'] and Path(link['target'])==exe
        assert '-WayfarerDesktopProfile' in link['arguments'] and '-UserDir=' in link['arguments']
    assert game.digest(live) in (prior['installedAssemblySHA'],game.digest(table))
    pairs=[]
    for folder in (rim,out):
        rel=Path('Content')/(game.read(folder/'asset.json')['asset'][6:]+'.uasset')
        src=game.host/rel
        assert game.digest(src)==game.read(folder/'import-asset.json')['sha256']
        assert not (lab/rel).exists() or game.digest(lab/rel)==game.digest(src)
        pairs.append((src,lab/rel))
    for src,dst in [*pairs,(table,live)]:
        if dst.exists() and game.digest(dst)==game.digest(src):continue
        dst.parent.mkdir(exist_ok=True,parents=True)
        tmp=dst.with_suffix(dst.suffix+'.MAIN624.tmp')
        assert not tmp.exists()
        shutil.copy2(src,tmp)
        assert game.digest(tmp)==game.digest(src)
        os.replace(tmp,dst)
    prior.update(version=624,executableSha256=game.digest(exe),programReceipt=str(normal/'installed.json'),
                 priorReceipt=str(previous/'desktop-installation.json'),installedAssemblySHA=game.digest(live))
    game.write(out/'desktop-installation.json',prior)


if __name__=='__main__':
    action=sys.argv[1]
    if action in ('720','1080'):measure(int(action))
    else:{'approve':approve,'finish-install':finish_install}[action]()
