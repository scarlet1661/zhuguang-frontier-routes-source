"""MAIN357 ordinary desktop candidate, including the MAIN356 production fixes."""
import ctypes
import sys
import release

release.OUT=release.E/'Orders357/normal-r7'
release.DEST=release.LAB/'Builds/Wayfarer-Playable-357-r7'

def install():
    out=release.OUT;plan=release.read(out/'plan.json');review=release.read(out/'visual-review.json')
    assert plan['version']==357 and plan['hostRestored'] and not plan['testOnly']
    assert review['passed'] and review['normalExecutableSHA']==plan['normalExecutableSHA']
    for mode in ('relayledger720','relayledger1080','meadowledger720','meadowledger1080','flow','flight720','flight1080'):
        r=release.read(out/(mode+'.json'))
        assert r['passed'] and r['sha256']==plan['normalExecutableSHA'] and r['pid'] is None
        assert not any(r[k] for k in ('nativeWindows','personalSaveAccessed','osInput'))
    for height in (720,1080):
        for branch in ('meadow_return','relief'):
            r=release.read(release.E/f'Orders357/shipping-r7/{height}/{branch}/status.json')
            assert r['passed'] and r['sha256']==plan['normalExecutableSHA'] and r['pid'] is None
            assert r['phases']==([94,95] if branch=='meadow_return' else [94])
    for path,digest in review['images'].items():assert release.sha(release.LAB/path)==digest
    assert release.read(out/'static.json')['sourceHashes']==release.playable.candidate.hashes(release.LAB)
    client=release.playable;client.OUT,client.DEST,client.paths=out,release.DEST,release.paths
    client.OLD=release.E/'Partial350/normal/installed.json'
    client.install(350,357)

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode,=sys.argv[1:]
    if mode=='build':release.build(357)
    elif mode=='install':install()
    elif mode in ('relayledger720','relayledger1080','meadowledger720','meadowledger1080','flow','720','1080'):release.smoke(mode)
    else:raise ValueError(mode)
