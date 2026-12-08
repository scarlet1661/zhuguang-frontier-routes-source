"""Publish the real title screen only after a fresh profile, recovery and normal gameplay all work."""
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
from return309 import release, stability

OUT = release.E/'Title316'
release.OUT = release.E/'Title316-release-r2/normal'
release.DEST = release.LAB/'Builds/Wayfarer-Playable-316-r2'

def review():
    identity = release.read(release.OUT/'plan.json')['normalExecutableSHA']
    shots = []
    for mode, phases in [('title720',[68,69,70,71,72]),('title1080',[69]),('flow',[0,1,2,3]),('flight1080',[28,29])]:
        run = release.read(release.OUT/(mode+'.json'))
        assert run['passed'] and run['sha256']==identity and run['phases']==phases
        assert run['pid'] is None and not any(run[k] for k in ('nativeWindows','osInput','personalSaveAccessed'))
        if not mode.startswith('title'):continue
        folder=Path(run['output'])
        for phase in phases:
            frame=folder/f'title-{phase}.png'
            data=release.read(folder/f'phase-{phase}.json')
            assert data['passed'] and frame.is_file()
            # Inspect the area containing the cockpit, hull and ramp, free of title controls.
            reference=release.LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-08-title-v1/staging-p0/keyframes'/str(run['resolution'][1])/'s01-new.png'
            with Image.open(frame) as snap, Image.open(reference) as source:
                width,height=run['resolution']
                assert snap.size==source.size==(width,height)
                roi=(int(.42*width),int(.30*height),int(.89*width),int(.77*height))
                ship=snap.convert('RGB').crop(roi);expected=source.convert('RGB').crop(roi)
                error=max(ImageStat.Stat(ImageChops.difference(ship,expected)).mean)
                contrast=ImageStat.Stat(ship.convert('L')).stddev[0]
                assert error<12 and contrast>14,('Ship art missing or mismatched',phase,error,contrast)
            shots.append(dict(file=str(frame),sha256=release.sha(frame),shipMeanDeviation=round(error,3),shipContrast=round(contrast,3),**data['presentationMetrics']))
    release.write(OUT/'title-frames.json',dict(program=identity,frames=shots))
    return identity

if __name__=='__main__':
    mode,=sys.argv[1:]
    if mode=='build':release.build(316)
    elif mode in ('title720','title1080','flow','flight1080'):release.smoke(mode.removeprefix('flight'))
    elif mode=='stability':stability()
    elif mode=='review':review()
    elif mode=='install':
        exe=review()
        assert release.read(OUT/'visual-acceptance.json')==dict(program=exe,passed=True)
        static=release.read(release.OUT/'static.json')
        assert static['version']==316 and not static['testOnly'] and static['sourceHashes']==release.playable.candidate.hashes(release.LAB)
        release.write(release.OUT/'visual-review.json',dict(passed=True,normalExecutableSHA=exe))
        prev=release.playable;prev.OUT,prev.DEST,prev.paths=release.OUT,release.DEST,release.paths
        prev.OLD=release.E/'Medical315-release-r2/normal/installed.json';prev.install(315,316)
    else:raise SystemExit('Unknown title release operation')
