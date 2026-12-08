"""Qualify the robot's measured service pose in the ordinary Shipping client."""
import argparse
from pathlib import Path

from robot324 import review, MODES
from return309 import release, stability

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('build',*MODES,'stability','review','install'))
    parser.add_argument('--version',type=int,choices=(327,328,329),default=327)
    args=parser.parse_args()
    mode,version=args.mode,args.version
    release.OUT = release.E / f'RobotStation{version}/normal'
    release.DEST = release.LAB / f'Builds/Wayfarer-Playable-{version}'
    if mode == 'build':
        release.build(version)
    elif mode in MODES:
        release.smoke(mode)
    elif mode == 'stability':
        stability()
    elif mode in ('review', 'install'):
        program = review()
        for height in (720,1080):
            receipt = release.read(release.OUT / f'patch{height}.json')
            metrics = release.read(Path(receipt['output']) / 'phase-80.json')['presentationMetrics']
            for sample in metrics['samples'][:2]:
                assert abs(sample['workerX']+813.482)<.05 and abs(sample['workerY']-141.669)<.05
                assert abs(sample['workerYaw']-95.625)<.05 and abs(sample['workerZ']-1.73)<.2
            if version>=329:
                from PIL import Image
                poses=metrics['benchMotion']
                assert [s['frame'] for s in poses]==['contact','release','midreach','stowed']
                assert poses[0]['tipErrorFromContactCm']<=.08 and poses[0]['work']==1
                assert 0<poses[1]['work']<.61 and .48<=poses[2]['work']<.52
                assert poses[3]['work']==poses[3]['observe']==0
                for row in poses:
                    with Image.open(Path(receipt['output'])/f"patch-{row['frame']}.png") as im:
                        assert list(im.size)==receipt['resolution']
        if mode == 'install':
            assert release.read(release.OUT.parent/'visual-acceptance.json') == dict(program=program,passed=True)
            if version >= 328:
                screen=release.read(release.OUT.parent/'screen-visibility.json')
                assert screen['passed'] and screen['current']['program']==program
            assert release.read(release.OUT.parent/'stability/verified.json')['candidateAccepted']
            static = release.read(release.OUT/'static.json')
            assert static['sourceHashes'] == release.playable.candidate.hashes(release.LAB) and not static['testOnly']
            release.write(release.OUT/'visual-review.json',dict(passed=True,normalExecutableSHA=program))
            prev=release.playable
            prev.OUT,prev.DEST,prev.paths=release.OUT,release.DEST,release.paths
            previous='RepairPanel326-r3' if version==327 else f'RobotStation{version-1}'
            prev.OLD=release.E/previous/'normal/installed.json'
            prev.install(version-1,version)
    else:
        raise SystemExit('unknown mode')
