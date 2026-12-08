"""Ship the stern-shield comparison only after same-program freight, flight and shield review."""
from pathlib import Path
import sys
from PIL import Image
import incoming320
from return309 import release, stability

release.OUT = release.E/'Shield321/normal'
release.DEST = release.LAB/'Builds/Wayfarer-Playable-321'
MODES = ('shield720','shield1080','incoming720','incoming1080','defense720','defense1080',
         'pursuit720','encounter720','flow','1080','title720')

def review():
    program = incoming320.review()
    views = {}
    for height in (720,1080):
        receipt = release.read(release.OUT/f'shield{height}.json')
        assert receipt['passed'] and receipt['sha256']==program and receipt['phases']==[78]
        assert receipt['pid'] is None and not any(receipt[k] for k in ('personalSaveAccessed','nativeWindows','osInput'))
        folder = Path(receipt['output'])
        rows = release.read(folder/'phase-78.json')['presentationMetrics']['samples']
        assert [row['frame'] for row in rows]==['aft','flank','reserve']
        assert rows[0]['shieldAbsorbed']==1 and rows[0]['hullX']==0
        assert rows[1]['charge']==1 and rows[1]['hullY']<0 and 0<rows[1]['plateIntegrity']<1
        assert rows[2]['shieldX']<rows[2]['hullX']<0 and rows[2]['charge']==0 and rows[2]['shieldAbsorbed']==.45
        views[str(height)] = []
        for row in rows:
            file = folder/f"shield-{row['frame']}.png"
            with Image.open(file) as image:
                assert list(image.size)==receipt['resolution']
            views[str(height)].append(dict(**row,file=str(file),sha256=release.sha(file)))
    for a,b in zip(views['720'],views['1080']):
        assert all(a[key]==b[key] for key in ('seconds','yaw','shieldAbsorbed','plateIntegrity','hullX','hullY'))
    release.write(release.OUT.parent/'shield-review.json',dict(program=program,passed=True,views=views))
    return program

if __name__=='__main__':
    mode,=sys.argv[1:]
    if mode=='build':release.build(321)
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
        prev.OLD=release.E/'Incoming320-r2/normal/installed.json'
        prev.install(320,321)
    else:raise SystemExit('unknown operation')
