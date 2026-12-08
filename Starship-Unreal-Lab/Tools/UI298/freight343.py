"""Accept the signed-risk contract in the same Shipping executable used on the desktop."""
import ctypes
import sys
from pathlib import Path
from return309 import release, stability

release.OUT = release.E / 'Freight343/normal'
release.DEST = release.LAB / 'Builds/Wayfarer-Playable-343'

def checked_frames():
    identity = release.read(release.OUT/'plan.json')['normalExecutableSHA']
    images = {}
    for mode, phases in (('risk720', [73,74]), ('risk1080', [73,74]),
                         ('flow', [0,1,2,3]), ('flight1080', [28,29])):
        run = release.read(release.OUT/(mode+'.json'))
        assert run['passed'] and run['sha256']==identity and run['phases']==phases and run['pid'] is None
        assert not any(run[k] for k in ('nativeWindows','personalSaveAccessed','osInput'))
        if not mode.startswith('risk'):
            continue
        folder = Path(run['output'])
        rows = [row for phase in phases for row in release.read(folder/f'phase-{phase}.json')['presentationMetrics']['frames']]
        assert [r['event'] for r in rows]==['offer','contact','escaping','reopened','clear','delivered']
        assert rows[1]['epoch'] and all(r['epoch']==rows[1]['epoch'] for r in rows[2:])
        assert rows[4]['round']==rows[5]['round']==('hit' if mode=='risk1080' else 'miss')
        assert rows[4]['portCapacity']==rows[5]['portCapacity']==1.
        right = rows[4]['starboardCapacity']
        assert right==rows[5]['starboardCapacity'] and (0<right<1 if mode=='risk1080' else right==1)
        if mode=='risk1080':
            assert rows[2]['starboardCapacity']==rows[3]['starboardCapacity']==right
        assert rows[-1]['bill']['net']==2090 and rows[-1]['balance']==8150
        images[mode] = {name:release.sha(folder/name) for name in ['intercept-'+r['event']+'.png' for r in rows]}
    return dict(normalExecutableSHA=identity,frames=images)

def install():
    review = release.read(release.OUT/'visual-review.json')
    assert review==dict(passed=True,**checked_frames())
    assert release.read(release.OUT.parent/'stability/verified.json')['candidateAccepted']
    assert release.read(release.OUT/'static.json')['sourceHashes']==release.playable.candidate.hashes(release.LAB)
    client=release.playable
    client.OUT,client.DEST,client.paths=release.OUT,release.DEST,release.paths
    client.OLD=release.E/'DriveWork342/normal/installed.json'
    client.install(342,343)

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode,=sys.argv[1:]
    if mode=='build':release.build(343)
    elif mode in ('risk720','risk1080','flow','1080'):release.smoke(mode)
    elif mode=='stability':stability()
    elif mode=='check':print(checked_frames())
    elif mode=='install':install()
    else:raise SystemExit('unexpected operation')
