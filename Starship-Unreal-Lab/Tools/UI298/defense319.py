"""Ship the isolated counterfire drill through the ordinary desktop channel."""
import sys
from pathlib import Path
from return309 import release, stability

release.OUT = release.E / 'Defense319/normal'
release.DEST = release.LAB / 'Builds/Wayfarer-Playable-319'

def review():
    from PIL import Image
    out = release.OUT
    version = release.read(out/'plan.json')['normalExecutableSHA']
    images = {}
    for mode, phases in [('defense720',[76]),('defense1080',[76]),('pursuit720',[75]),
                         ('encounter720',[73,74]),('flow',[0,1,2,3]),('flight1080',[28,29]),('title720',[68,69,70,71,72])]:
        check = release.read(out/(mode+'.json'))
        assert check['phases']==phases and check['passed'] and check['sha256']==version and check['pid'] is None
        assert not any(check[k] for k in ('nativeWindows','personalSaveAccessed','osInput'))
        if not mode.startswith('defense'):continue
        folder=Path(check['output'])
        samples=release.read(folder/'phase-76.json')['presentationMetrics']['samples']
        assert [row['frame'] for row in samples]==['straight','fire','break']
        assert samples[0]['shots']==0 and samples[1]['shots']==1 and samples[2]['breaks']>0
        for row in samples:
            path=folder/('defense-'+row['frame']+'.png')
            with Image.open(path) as image:assert list(image.size)==check['resolution']
            row.update(path=str(path),sha256=release.sha(path))
        images[mode]=samples
    release.write(out.parent/'defense-review.json',dict(program=version,images=images,passed=True))
    return version

if __name__=='__main__':
    mode,=sys.argv[1:]
    if mode=='build':release.build(319)
    elif mode=='stability':stability()
    elif mode in ('defense720','defense1080','pursuit720','encounter720','flow','1080','title720'):release.smoke(mode)
    elif mode=='review':review()
    elif mode=='install':
        version=review()
        assert release.read(release.OUT.parent/'visual-acceptance.json')==dict(program=version,passed=True)
        static=release.read(release.OUT/'static.json')
        assert static['sourceHashes']==release.playable.candidate.hashes(release.LAB) and not static['testOnly']
        release.write(release.OUT/'visual-review.json',dict(passed=True,normalExecutableSHA=version))
        prev=release.playable
        prev.OUT,prev.DEST,prev.paths=release.OUT,release.DEST,release.paths
        prev.OLD=release.E/'Pursuit318-r4/normal/installed.json'
        prev.install(318,319)
    else:raise SystemExit('unknown operation')
