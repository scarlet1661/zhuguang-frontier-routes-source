"""MAIN362 ordinary client: BR-004 delivery, completed contracts and receipts."""
import ctypes,sys
import release
release.OUT=release.E/'Delivery362/normal-r3'
release.DEST=release.LAB/'Builds/Wayfarer-Playable-362-r3'

def delivery(height):
    sys.path.insert(0,str(release.LAB/'Tools'))
    from Delivery362 import accept
    accept.run(height)
    output=release.E/f'Delivery362/shipping/{height}'
    result=release.read(output/'status.json')
    plan=release.read(release.OUT/'plan.json')
    assert result['passed'] and result['sha256']==plan['normalExecutableSHA'] and result['pid'] is None
    assert result['phases']==[102,100,101]
    result['output']=str(output)
    release.write(release.OUT/f'delivery{height}.json',result)
def install():
    out=release.OUT;plan=release.read(out/'plan.json');review=release.read(out/'visual-review.json')
    assert plan['version']==362 and plan['hostRestored'] and not plan['testOnly']
    assert review['passed'] and review['normalExecutableSHA']==plan['normalExecutableSHA']
    for mode in ('flow','flight720','flight1080'):
        r=release.read(out/(mode+'.json'))
        assert r['passed'] and r['sha256']==plan['normalExecutableSHA'] and r['pid'] is None
        assert not any(r[k] for k in ('nativeWindows','personalSaveAccessed','osInput'))
    for height in (720,1080):
        r=release.read(release.E/f'Delivery362/shipping/{height}/status.json')
        assert r['passed'] and r['sha256']==plan['normalExecutableSHA'] and r['pid'] is None and r['phases']==[102,100,101]
    for p,h in review['images'].items():assert release.sha(release.LAB/p)==h
    assert release.read(out/'static.json')['sourceHashes']==release.playable.candidate.hashes(release.LAB)
    client=release.playable;client.OUT,client.DEST,client.paths=out,release.DEST,release.paths
    client.OLD=release.E/'Orders359/normal-r2/installed.json'
    client.install(359,362)
if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode,=sys.argv[1:]
    if mode=='build':release.build(362)
    elif mode=='install':install()
    elif mode in ('delivery720','delivery1080'):delivery(int(mode[8:]))
    elif mode in ('flow','720','1080'):release.smoke(mode)
    else:raise ValueError(mode)
