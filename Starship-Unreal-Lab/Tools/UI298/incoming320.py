"""Exercise GP007's first shot through the normal Shipping UI, then update the existing desktop entry."""
from pathlib import Path
import sys
from PIL import Image
import defense319
from return309 import release, stability

release.OUT = release.E/'Incoming320-r2/normal'
release.DEST = release.LAB/'Builds/Wayfarer-Playable-320-r2'

def review():
    program=defense319.review()
    frames={}
    for size in (720,1080):
        result=release.read(release.OUT/f'incoming{size}.json')
        assert result['passed'] and result['phases']==[77] and result['sha256']==program and result['pid'] is None
        assert not any(result[k] for k in ('nativeWindows','osInput','personalSaveAccessed'))
        root=Path(result['output'])
        samples=release.read(root/'phase-77.json')['presentationMetrics']['samples']
        assert [s['frame'] for s in samples]==['aim','launch','hit','pass']
        assert not samples[0]['fired'] and all(s['fired'] for s in samples[1:])
        assert samples[2]['impactX']<-9 and samples[3]['shipY']>6.4 and samples[3]['impactX']==0
        for sample in samples:
            path=root/('incoming-'+sample['frame']+'.png')
            with Image.open(path) as image:assert list(image.size)==result['resolution']
            sample.update(file=str(path),sha256=release.sha(path))
        frames[str(size)]=samples
    assert all(a['seconds']==b['seconds'] and a['shipY']==b['shipY'] for a,b in zip(frames['720'],frames['1080']))
    release.write(release.OUT.parent/'incoming-review.json',dict(program=program,frames=frames,passed=True))
    return program

if __name__=='__main__':
    mode,=sys.argv[1:]
    if mode=='build':release.build(320)
    elif mode=='stability':stability()
    elif mode in ('incoming720','incoming1080','defense720','defense1080','pursuit720','encounter720','flow','1080','title720'):release.smoke(mode)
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
        prev.OLD=release.E/'Defense319/normal/installed.json'
        prev.install(319,320)
    else:raise SystemExit('unknown operation')
