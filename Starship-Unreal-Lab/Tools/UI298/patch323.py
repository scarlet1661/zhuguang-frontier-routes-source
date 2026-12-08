"""Release verified emergency drive repair through the existing desktop entry."""
from pathlib import Path
import sys
from PIL import Image
import drive322
from return309 import release, stability

release.OUT = release.E/'Patch323/normal'
release.DEST = release.LAB/'Builds/Wayfarer-Playable-323'
MODES = ('patch720','patch1080',*drive322.MODES)

def review():
    program = drive322.review()
    views = {}
    for height in (720,1080):
        receipt = release.read(release.OUT/f'patch{height}.json')
        assert receipt['passed'] and receipt['sha256']==program and receipt['phases']==[80]
        assert receipt['pid'] is None and not any(receipt[k] for k in ('personalSaveAccessed','nativeWindows','osInput'))
        folder = Path(receipt['output'])
        rows = release.read(folder/'phase-80.json')['presentationMetrics']['samples']
        assert [r['frame'] for r in rows]==['station','bypass','limited','arrival']
        wounded,isolated,ready,arrival=rows
        assert 0<wounded['port']<1 and isolated['port']==0 and ready['port']==arrival['port']==(1+wounded['port'])/2
        assert all(r['starboard']==1 and r['plate']<1.e-7 and r['crewPathCm']>850 for r in rows)
        views[str(height)] = []
        for row in rows:
            file = folder/f"patch-{row['frame']}.png"
            with Image.open(file) as image:
                assert list(image.size)==receipt['resolution']
            views[str(height)].append(dict(**row,file=str(file),sha256=release.sha(file)))
    for a,b in zip(views['720'],views['1080']):
        assert all(a[key]==b[key] for key in ('seconds','port','starboard','speed','crewPathCm'))
    release.write(release.OUT.parent/'patch-review.json',dict(program=program,passed=True,views=views))
    return program

if __name__=='__main__':
    mode,=sys.argv[1:]
    if mode=='build':release.build(323)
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
        prev.OLD=release.E/'Drive322/normal/installed.json'
        prev.install(322,323)
    else:raise SystemExit('unknown operation')
