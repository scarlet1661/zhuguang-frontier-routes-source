"""Play the first two medical freight legs on three independent, otherwise identical saves."""
import ctypes
import sys
from pathlib import Path

from PIL import Image
from return309 import release, stability

OUT=release.E/'Medical315'
release.OUT=release.E/'Medical315-release-r2/normal'
release.DEST=release.LAB/'Builds/Wayfarer-Playable-315-r2'
BRANCHES={'keep720':(0,40),'thermal720':(700,40),'reliable1080':(800,25)}


def review():
    program=release.read(release.OUT/'plan.json')['normalExecutableSHA']
    branches={}
    for mode,(cost,count) in BRANCHES.items():
        run=release.read(release.OUT/(mode+'.json'))
        assert run['passed'] and run['sha256']==program and run['phases']==[66,67]
        assert not any(run[k] for k in ('nativeWindows','osInput','personalSaveAccessed'))
        folder=Path(run['output'])
        first,second=[release.read(folder/f'phase-{n}.json')['presentationMetrics'] for n in run['phases']]
        rows={r['event']:r for part in (first,second) for r in part['images']}
        bill=rows['payment']['receipt']
        assert bill['net']==830 and bill['parts']==bill['loss']==0 and bill['quality']==100
        assert rows['cruise']['temperature']==4 and rows['cruise']['lockedChance']==0
        for key in ('payment','reopened'):
            assert rows[key]['cash']==2933-cost-80+bill['net'] and rows[key]['paidCount']==1
        initial='\n'.join(rows['prior-bill']['texts'])
        assert all(t in initial for t in ('BR-003','−120 CR','−85 CR'))
        assert rows['eligible']['lockedChance']==second['faultOutcomes']==count
        pump,limit=rows['pump'],rows['warm-limit']
        assert sum('货物受损' in t for t in limit['texts'])==1 and not any('品质下降中' in t for t in limit['texts'])
        buffer=limit['elapsed']-pump['elapsed']
        rate=.12 if mode=='thermal720' else .18
        assert abs((limit['temperature']-pump['temperature'])/buffer-rate)<.002
        assert abs(buffer-4/rate)<.2
        for r in rows.values():
            p=folder/r['file']
            with Image.open(p) as img:assert img.size==tuple(run['resolution'])
            r['sha256']=release.sha(p)
        branches[mode]=dict(directory=str(folder.relative_to(release.LAB)),secondsTo8C=round(buffer,2),frames=rows)
    release.write(OUT/'medical-review.json',dict(program=program,passed=True,branches=branches))


if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode,=sys.argv[1:]
    if mode=='build':release.build(315)
    elif mode in (*BRANCHES,'flow','flight1080'):release.smoke(mode.removeprefix('flight'))
    elif mode=='stability':stability()
    elif mode=='review':review()
    elif mode=='install':
        review()
        s=release.read(release.OUT/'static.json');h=release.sha(Path(s['exe']))
        assert s['version']==315 and not s['testOnly'] and s['sourceHashes']==release.playable.candidate.hashes(release.LAB)
        for name,phases in (('flow',[0,1,2,3]),('flight1080',[28,29])):
            r=release.read(release.OUT/(name+'.json'))
            assert r['passed'] and r['sha256']==h and r['phases']==phases and r['pid'] is None
        assert release.read(OUT/'medical-review.json')['program']==h and release.read(OUT/'visual-acceptance.json')['program']==h and release.read(OUT/'visual-acceptance.json')['passed']
        release.write(release.OUT/'visual-review.json',dict(passed=True,normalExecutableSHA=h,crossProcessFreightAccepted=True))
        prev=release.playable;prev.OUT,prev.DEST,prev.paths=release.OUT,release.DEST,release.paths
        prev.OLD=release.E/'Flight314/normal/installed.json';prev.install(314,315)
    else:raise SystemExit('build | keep720 | thermal720 | reliable1080 | flow | flight1080 | stability | review | install')
