"""Cook and inspect the playable two-slot spare cabinet, then install the reviewed executable."""
import sys
from pathlib import Path
from PIL import Image
from return309 import release, stability

release.OUT=release.E/'Locker331/normal'
release.DEST=release.LAB/'Builds/Wayfarer-Playable-331'
modes=('locker720','locker1080','flow','1080')

def review():
    root=release.OUT
    program=release.read(root/'plan.json')['normalExecutableSHA']
    views={}
    for mode in modes:
        receipt=release.read(root/('flight1080.json' if mode=='1080' else mode+'.json'))
        assert receipt['passed'] and receipt['pid'] is None and receipt['sha256']==program
        assert not any(receipt.get(k) for k in ('personalSaveAccessed','nativeWindows','osInput'))
        if not mode.startswith('locker'):continue
        evidence=Path(receipt['output'])
        report=release.read(evidence/'phase-83.json')['presentationMetrics']
        assert report['passed'] and 0<report['robotClearanceCm']<500
        samples=report['samples']
        assert [(r['frame'],r['kits']) for r in samples]==[('full',2),('pull',1),('one',1),('empty',0)]
        for row in samples:
            img=evidence/f"locker-{row['frame']}.png"
            with Image.open(img) as im:
                assert list(im.size)==receipt['resolution']
            row.update(path=str(img),sha256=release.sha(img))
        views[mode]=samples
    release.write(root.parent/'review.json',dict(executable=program,views=views))
    return program

if __name__=='__main__':
    mode,=sys.argv[1:]
    if mode=='build':release.build(331)
    elif mode in modes:release.smoke(mode)
    elif mode=='stability':stability()
    elif mode in ('review','install'):
        program=review()
        if mode=='install':
            visual=release.read(release.OUT.parent/'visual-acceptance.json')
            assert visual['passed'] and visual['program']==program
            assert release.read(release.OUT.parent/'stability/verified.json')['candidateAccepted']
            data=release.read(release.OUT/'static.json')
            assert data['sourceHashes']==release.playable.candidate.hashes(release.LAB) and not data['testOnly']
            release.write(release.OUT/'visual-review.json',dict(passed=True,normalExecutableSHA=program))
            client=release.playable
            client.OUT,client.DEST,client.paths=release.OUT,release.DEST,release.paths
            client.OLD=release.E/'DrivePlume330-r2/normal/installed.json'
            client.install(330,331)
    else:raise SystemExit('unknown mode')
