"""Run the risk-rated freight contract in two ordinary Shipping processes."""
import sys
from return309 import release, stability

OUT=release.E/'Interception317'
release.OUT=release.E/'Interception317-r5/normal'
release.DEST=release.LAB/'Builds/Wayfarer-Playable-317-r5'

def review():
    identity=release.read(release.OUT/'plan.json')['normalExecutableSHA']
    evidence={}
    for mode,expected in [('encounter720',[73,74]),('encounter1080',[73,74]),('flow',[0,1,2,3]),('flight1080',[28,29])]:
        run=release.read(release.OUT/(mode+'.json'))
        assert run['passed'] and run['phases']==expected and run['sha256']==identity and run['pid'] is None
        assert not any(run[k] for k in ('nativeWindows','personalSaveAccessed','osInput'))
        if mode.startswith('encounter'):
            from pathlib import Path
            folder=Path(run['output'])
            rows=[row for phase in expected for row in release.read(folder/f'phase-{phase}.json')['presentationMetrics']['frames']]
            assert [r['event'] for r in rows]==['offer','contact','escaping','reopened','clear','delivered']
            assert len(set(r['epoch'] for r in rows[1:]))==1 and rows[-1]['bill']['net']==2090
            for row in rows:
                path=folder/('intercept-'+row['event']+'.png');row.update(file=str(path),sha256=release.sha(path))
                if row['event']=='contact':
                    from PIL import Image
                    with Image.open(path) as im:
                        x,y=round(row['targetX']),round(row['targetY'])
                        assert 0<x<im.width and 0<y<im.height
                        marker=im.convert('RGB').crop((x-48,y-48,x+48,y+48))
                        pixels=sum(1 for red,green,blue in marker.getdata() if red>110 and red>1.8*green and red>1.8*blue)
                        assert pixels>=30,('target marker missing at projected ship',mode,pixels)
                        row['redPixelsAtContact']=pixels
            evidence[mode]=rows
    release.write(OUT/'freight-review.json',dict(program=identity,passed=True,cases=evidence))
    return identity

if __name__=='__main__':
    mode,=sys.argv[1:]
    if mode=='build':release.build(317)
    elif mode in ('encounter720','encounter1080','flow','flight1080'):release.smoke(mode.removeprefix('flight'))
    elif mode=='stability':stability()
    elif mode=='review':review()
    elif mode=='install':
        h=review()
        assert release.read(OUT/'visual-acceptance.json')==dict(program=h,passed=True)
        s=release.read(release.OUT/'static.json');assert not s['testOnly']
        assert s['sourceHashes']==release.playable.candidate.hashes(release.LAB)
        release.write(release.OUT/'visual-review.json',dict(passed=True,normalExecutableSHA=h))
        prev=release.playable;prev.OUT,prev.DEST,prev.paths=release.OUT,release.DEST,release.paths
        prev.OLD=release.E/'Title316-release-r2/normal/installed.json';prev.install(316,317)
    else:raise SystemExit('Unknown operation')
