"""MAIN359 isolated ordinary client: relay clearance to next order."""
import ctypes,sys
import release
release.OUT=release.E/'Orders359/normal-r2'
release.DEST=release.LAB/'Builds/Wayfarer-Playable-359-r2'
def install():
    out=release.OUT;plan=release.read(out/'plan.json');review=release.read(out/'visual-review.json')
    assert plan['version']==359 and plan['hostRestored'] and not plan['testOnly']
    assert review['passed'] and review['normalExecutableSHA']==plan['normalExecutableSHA']
    for mode in ('flow','flight720','flight1080'):
        r=release.read(out/(mode+'.json'))
        assert r['passed'] and r['sha256']==plan['normalExecutableSHA'] and r['pid'] is None
        assert not any(r[k] for k in ('nativeWindows','personalSaveAccessed','osInput'))
    for height in (720,1080):
        r=release.read(release.E/f'Orders359/shipping-r2/{height}/status.json')
        assert r['passed'] and r['sha256']==plan['normalExecutableSHA'] and r['pid'] is None and r['phases']==[98,99]
    for p,h in review['images'].items():assert release.sha(release.LAB/p)==h
    assert release.read(out/'static.json')['sourceHashes']==release.playable.candidate.hashes(release.LAB)
    client=release.playable;client.OUT,client.DEST,client.paths=out,release.DEST,release.paths
    client.OLD=release.E/'Sale358/normal-r2/installed.json'
    client.install(358,359)
if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode,=sys.argv[1:]
    if mode=='build':release.build(359)
    elif mode=='install':install()
    elif mode in ('flow','720','1080'):release.smoke(mode)
    else:raise ValueError(mode)
