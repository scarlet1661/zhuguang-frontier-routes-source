"""Release the twin-drive escape after three same-shot branches and previous game regressions."""
from pathlib import Path
import sys
from PIL import Image
import shield321
from return309 import release, stability

release.OUT = release.E/'Drive322/normal'
release.DEST = release.LAB/'Builds/Wayfarer-Playable-322'
MODES = ('drive720','drive1080',*shield321.MODES)

def review():
    program = shield321.review()
    views = {}
    for height in (720,1080):
        receipt = release.read(release.OUT/f'drive{height}.json')
        assert receipt['passed'] and receipt['sha256']==program and receipt['phases']==[79]
        assert receipt['pid'] is None and not any(receipt[k] for k in ('personalSaveAccessed','nativeWindows','osInput'))
        folder = Path(receipt['output'])
        rows = release.read(folder/'phase-79.json')['presentationMetrics']['samples']
        assert [r['frame'] for r in rows]==['contact','drift','trim','guarded']
        hit,drift,trim,intact = rows
        assert 0<hit['port']<1 and hit['through']>0 and drift['port']==trim['port']==hit['port']
        assert all(r['starboard']==1 for r in rows)
        assert drift['offsetM'] < -38 and abs(trim['offsetM']) < 38 and trim['balanced']
        assert intact['port']==1 and intact['shield']==1 and intact['seconds']<trim['seconds']
        views[str(height)] = []
        for row in rows:
            file = folder/f"drive-{row['frame']}.png"
            with Image.open(file) as image:
                assert list(image.size)==receipt['resolution']
            views[str(height)].append(dict(**row,file=str(file),sha256=release.sha(file)))
    for a,b in zip(views['720'],views['1080']):
        assert all(a[key]==b[key] for key in ('seconds','yaw','port','starboard','offsetM','speed'))
    release.write(release.OUT.parent/'drive-review.json',dict(program=program,passed=True,views=views))
    return program

if __name__=='__main__':
    mode,=sys.argv[1:]
    if mode=='build':release.build(322)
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
        prev.OLD=release.E/'Shield321/normal/installed.json'
        prev.install(321,322)
    else:raise SystemExit('unknown operation')
