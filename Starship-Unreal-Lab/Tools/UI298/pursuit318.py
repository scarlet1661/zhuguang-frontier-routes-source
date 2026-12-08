"""Build and exercise the title-menu drill, preserving the installed freight rules."""
import sys
from return309 import release, stability

release.OUT = release.E/'Pursuit318-r4/normal'
release.DEST = release.LAB/'Builds/Wayfarer-Playable-318-r4'

def review():
    from pathlib import Path
    from PIL import Image
    out=release.OUT
    h=release.read(out/'plan.json')['normalExecutableSHA']
    captures={}
    for mode,phases in [('pursuit720',[75]),('pursuit1080',[75]),('encounter720',[73,74]),('flow',[0,1,2,3]),('flight1080',[28,29])]:
        run=release.read(out/(mode+'.json'))
        assert run['passed'] and run['phases']==phases and run['sha256']==h and run['pid'] is None
        assert not any(run[key] for key in ('nativeWindows','personalSaveAccessed','osInput'))
        if not mode.startswith('pursuit'):continue
        folder=Path(run['output'])
        samples=release.read(folder/'phase-75.json')['presentationMetrics']['samples']
        for sample in samples:
            img=folder/('pursuit-'+sample['profile']+'.png')
            x,y=round(sample['screenX']),round(sample['screenY'])
            with Image.open(img) as im:
                assert list(im.size)==run['resolution'] and 0<x<im.width and 0<y<im.height
                # The rejected r2 showed a gold port/background quad over >10% of the lower viewport.
                sky=im.convert('RGB').crop((0,im.height*5//8,im.width,im.height))
                sky.thumbnail((256,96))
                amber=sum(1 for r,g,b in sky.get_flattened_data() if r>=65 and g>42 and r>1.18*g and g>1.40*b)
                assert amber<sky.width*sky.height*.015,(mode,sample['profile'],'stale background',amber)
                crop=im.convert('RGB').crop((x-48,y-48,x+48,y+48))
                corners=[i for i,(r,g,b) in enumerate(crop.get_flattened_data()) if r>110 and r>1.8*g and r>1.8*b]
                pixels=len(corners)
                assert pixels>=30,(mode,sample['profile'],pixels)
                bottom=max(i//crop.width for i in corners)
                strip=crop.crop((23,bottom+1,74,min(bottom+21,crop.height)))
                glyphs=sum(1 for rgb in strip.get_flattened_data() if min(rgb)>125 and max(rgb)-min(rgb)<45)
                assert glyphs<15,(mode,sample['profile'],'duplicate range readout',glyphs)
            sample.update(file=str(img),sha256=release.sha(img),markerPixels=pixels)
        captures[mode]=samples
    release.write(out.parent/'pursuit-review.json',dict(program=h,captures=captures,passed=True))
    return h

if __name__=='__main__':
    mode, = sys.argv[1:]
    if mode=='build':
        release.build(318)
    elif mode=='stability':
        stability()
    elif mode in ('pursuit720','pursuit1080','encounter720','flow','1080','title720'):
        release.smoke(mode)
    elif mode=='review':
        review()
    elif mode=='install':
        h=review()
        assert release.read(release.OUT.parent/'visual-acceptance.json')==dict(program=h,passed=True)
        title=release.read(release.OUT/'title720.json')
        assert title['passed'] and title['phases']==[68,69,70,71,72] and title['sha256']==h
        static=release.read(release.OUT/'static.json')
        assert not static['testOnly'] and static['sourceHashes']==release.playable.candidate.hashes(release.LAB)
        release.write(release.OUT/'visual-review.json',dict(passed=True,normalExecutableSHA=h))
        prev=release.playable
        prev.OUT,prev.DEST,prev.paths=release.OUT,release.DEST,release.paths
        prev.OLD=release.E/'Interception317-r5/normal/installed.json'
        prev.install(317,318)
    else:
        raise SystemExit('Unknown operation')
