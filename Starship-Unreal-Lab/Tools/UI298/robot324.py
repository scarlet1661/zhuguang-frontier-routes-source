"""Publish the foldable engineer only after normal hire, reload and combat duty pass."""
import sys
from pathlib import Path
from PIL import Image
from return309 import release, stability

release.OUT=release.E/'Robot324-r3/normal'
release.DEST=release.LAB/'Builds/Wayfarer-Playable-324-r3'
MODES=('robot720','patch720','patch1080','flow','1080')

def review():
    root=release.OUT
    program=release.read(root/'plan.json')['normalExecutableSHA']
    views={}
    for mode in MODES:
        receipt=release.read(root/('flight1080.json' if mode=='1080' else mode+'.json'))
        assert receipt['passed'] and receipt['pid'] is None and receipt['sha256']==program
        if mode=='1080':continue
        assert not any(receipt[k] for k in ('personalSaveAccessed','nativeWindows','osInput'))
        output=Path(receipt['output'])
        if mode=='robot720':
            duty=release.read(output/'phase-81.json')['presentationMetrics']
            assert duty['passed'] and duty['travelCm']>1000 and all(c['passed'] for c in duty['checks'])
            assert duty['foldedFrames'] and duty['movingFrames'] and duty['frozenFrames']
        if mode.startswith('patch'):
            rows=release.read(output/'phase-80.json')['presentationMetrics']['samples']
            assert [r['frame'] for r in rows]==['station','bypass','limited','arrival']
            assert all(r['robotVisible'] and r['crewPathCm']>850 for r in rows)
            assert rows[0]['fold']==rows[1]['fold']==0
            views[mode]=[]
            for row in rows:
                file=output/f"patch-{row['frame']}.png"
                with Image.open(file) as im:assert list(im.size)==receipt['resolution']
                views[mode].append(dict(**row,file=str(file),sha256=release.sha(file)))
    release.write(root.parent/'robot-review.json',dict(program=program,views=views,passed=True))
    return program

if __name__=='__main__':
    mode,=sys.argv[1:]
    if mode=='build':release.build(324)
    elif mode=='stability':stability()
    elif mode in MODES:release.smoke(mode)
    elif mode=='review':review()
    elif mode=='install':
        h=review()
        assert release.read(release.OUT.parent/'visual-acceptance.json')==dict(program=h,passed=True)
        static=release.read(release.OUT/'static.json')
        assert static['sourceHashes']==release.playable.candidate.hashes(release.LAB) and not static['testOnly']
        assert release.read(release.OUT.parent/'stability/verified.json')['candidateAccepted']
        release.write(release.OUT/'visual-review.json',dict(passed=True,normalExecutableSHA=h))
        prev=release.playable
        prev.OUT,prev.DEST,prev.paths=release.OUT,release.DEST,release.paths
        prev.OLD=release.E/'Patch323/normal/installed.json'
        prev.install(323,324)
    else:raise SystemExit('unknown operation')
