"""Review the recorded camera and rendered light. Phase 108 does not record light rotations."""
import os
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from gantry619 import (acceptance, asset, desktop_capture, digest, lab, live_table,
                       load, mesh, normal, ordinary, out, plan, previous, prove_change,
                       review, runner, table, write, xyz)


def measure():
    photos=[]
    checks=[]
    # Existing illuminated surfaces away from both columns, at 1280 x 720.
    controls={'approach-far':(590,108,756,146),'approach-near':(460,37,613,82),'berth-wide':(685,275,858,339)}
    for h in (720,1080):
        receipt=normal/f'client{h}.json'
        client=load(receipt)
        assert client['passed'] and client['baseVersion']==619 and client['height']==h
        after=Path(client['output'])
        before=previous/f'terminal/shipping/{h}'
        routes=[runner.read(p/'phase-108.json')['presentationMetrics'] for p in (before,after)]
        for r in routes:desktop_capture.metrics(r)
        for a,b in zip(*(r['samples'] for r in routes),strict=True):
            for key in ('file','fov','siteRoot','exposure','phase'):assert a[key]==b[key],key
            for key,tolerance in [('rotation',.001),('siteCameraCm',.02)]:
                assert np.allclose(xyz(a[key]),xyz(b[key]),atol=tolerance,rtol=0),key
            name=a['file']
            image=after/name
            hashes=[digest(p/name) for p in (before,after)]
            for p,sha in zip((before,after),hashes):assert sha==load(p/'originals.json')[name]
            box=tuple(round(v*h/720) for v in controls[image.stem])
            areas=[np.asarray(Image.open(p/name).convert('RGB').crop(box),dtype=np.int16) for p in (before,after)]
            delta=np.abs(areas[0]-areas[1]).max(2)
            assert np.median(areas[0].max(2))>8 and np.percentile(delta,95)<=4,(h,name)
            checks.append(dict(height=h,frame=name,control=box,p95=float(np.percentile(delta,95)),before=hashes[0],after=hashes[1]))
            photos.append(dict(height=h,state=image.stem,path=str(image),sha256=hashes[1],sourceReceipt=str(receipt)))
    write(out/'ordinary-comparison.json',dict(images=photos,renderedLightControls=checks))
    return photos


def approve():
    photos=measure()
    prove_change()
    p=load(normal/'acceptance-plan.json')
    assert p['sourceHashes']==plan.source_hashes()
    packed=load(normal/'packaged-world/review.json')
    assert packed['passed'] and packed['actual']['sha256']==digest(table)
    assert runner.campaign_flags(619)==['-WayfarerCavern615']
    write(normal/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],originalQueryAndBounds=True,
                               privateAssetSHA=digest(asset),native=load(review/'reopen.json')))
    write(normal/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],ordinaryDispatch=True,packagedWorldMatches=True))
    decision=load(out/'visual-decision.json')
    assert decision['accepted'] and decision['reviewedImages']=={r['path']:r['sha256'] for r in photos}
    write(normal/'visual-review.json',dict(passed=True,sha256=load(normal/'plan.json')['normalExecutableSHA'],images=photos,judgement=decision['judgement']))
    entries=[('workflow-tests','workflow-tests','ordinaryDispatch'),('focused-native','cpu','originalQueryAndBounds'),
             ('affected-client-720','client720','passed'),('affected-client-1080','client1080','passed'),('normal-entry','client720','normalEntry')]
    refs={}
    for name,file,flag in entries:
        path=normal/(file+'.json')
        refs[name]=dict(receipt=str(path),sha256=digest(path),assertions=['/'+flag])
    write(normal/'acceptance.json',dict(planSHA256=digest(normal/'acceptance-plan.json'),checks=refs,visualReview=str(normal/'visual-review.json')))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,619))


def install():
    approve()
    r=ordinary()
    prev=load(previous/'desktop-installation.json')
    assert digest(live_table) in (prev['installedAssemblySHA'],digest(table))
    assert not (lab/mesh).exists() or digest(lab/mesh)==digest(asset)
    if not (normal/'installed.json').exists():
        r.playable.OUT,r.playable.DEST,r.playable.paths,r.playable.OLD=normal,r.DEST,r.paths,previous/'normal/installed.json'
        r.playable.install(618,619)
    receipt=load(normal/'installed.json')
    exe=Path(prev['executable'])
    assert receipt['installed'] and receipt['version']==619 and digest(exe)==load(normal/'plan.json')['normalExecutableSHA']
    for src,dst in [(asset,lab/mesh),(table,live_table)]:
        if dst.is_file() and digest(dst)==digest(src):continue
        dst.parent.mkdir(parents=True,exist_ok=True)
        tmp=dst.with_name(dst.name+'.MAIN619.tmp')
        assert not tmp.exists()
        shutil.copy2(src,tmp)
        assert digest(tmp)==digest(src)
        os.replace(tmp,dst)
    for item in prev['links']:
        assert digest(Path(item['path']))==item['sha256'] and Path(item['target'])==exe
        assert '-WayfarerDesktopProfile' in item['arguments'] and '-UserDir=' in item['arguments']
    prev.update(version=619,executableSha256=digest(exe),programReceipt=str(normal/'installed.json'),
                priorReceipt=str(previous/'desktop-installation.json'),installedAssemblySHA=digest(live_table))
    write(out/'desktop-installation.json',prev)

if __name__=='__main__':
    {'measure':measure,'install':install}[sys.argv[1]]()
