"""Normal client release for quantum views, cruise pacing and the post-delivery workbench."""
import ctypes
import sys
from pathlib import Path

import business313
from business313 import release, stability

OUT = release.E / 'Flight314'
business313.OUT = OUT
release.OUT = OUT / 'normal'
release.DEST = release.LAB / 'Builds/Wayfarer-Playable-314'


def verify_runs():
    static = release.read(release.OUT/'static.json')
    program = release.sha(Path(static['exe']))
    assert static['version'] == 314 and not static['testOnly'] and static['desktopAfterAcceptance']
    assert static['sourceHashes'] == release.playable.candidate.hashes(release.LAB)
    for name, phases in (('business720',[64,65]),('business1080',[64,65]),('flight720',[28,29]),('flight1080',[28,29]),('flow',[0,1,2,3])):
        run = release.read(release.OUT/(name+'.json'))
        assert run['passed'] and run['phases']==phases and run['sha256']==program and run['pid'] is None
        assert not any(run[k] for k in ('osInput','personalSaveAccessed','nativeWindows'))
    business313.review()
    visual = release.read(OUT/'quantum-review.json')
    assert visual['passed'] and visual['program']==program and visual['views'].keys()=={'720','1080'}
    for images in visual['views'].values():
        for file, digest in images['originals'].items():
            assert release.sha(Path(file))==digest
    release.write(release.OUT/'visual-review.json',dict(passed=True,normalExecutableSHA=program,crossProcessFreightAccepted=True))


if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode,=sys.argv[1:]
    if mode=='build':
        release.build(314)
    elif mode in ('flight720','flight1080','business720','business1080','flow'):
        release.smoke(mode.removeprefix('flight'))
    elif mode=='stability':
        stability()
    elif mode=='install':
        verify_runs()
        prev=release.playable
        prev.OUT,prev.DEST,prev.paths=release.OUT,release.DEST,release.paths
        prev.OLD=release.E/'Workbench300-release-r2/normal/installed.json'
        prev.install(300,314)
    else:
        raise SystemExit('build | flight720 | flight1080 | business720 | business1080 | flow | stability | install')
