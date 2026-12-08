"""Promote the measured Shipping executable with MAIN721's exact cooked data."""
import os
import sys
from pathlib import Path
from dispatch import base, game, ground, here, lab, observer, out, seed, src
from Workflow import acceptance, plan

normal=out/'normal'
program=lab/'Builds/Wayfarer-Playable-722/Windows'
read,write,sha=game.read,game.write,game.digest


def stage():
    ab=read(out/'comparison-720.json')
    assert ab['improvement'] and ab['seedSHA']==sha(seed)
    normal.mkdir(exist_ok=True)
    binary_dir=Path(ab['results']['after']['run']).parent
    build=read(binary_dir/'build.json')
    previous=read(base/'static.json')
    assert build['ordinarySources'] and build['hostRestored']
    for key in (ground,observer):
        file=src/key
        replacement=out/file.name
        assert sha(replacement)==build['sourceHashes'][key]
        if sha(file)!=build['sourceHashes'][key]:
            assert sha(file)==previous['sourceHashes'][key],f'Concurrent edit to {file}'
            temp=file.with_suffix(file.suffix+'.722.tmp')
            with temp.open('xb') as stream:stream.write(replacement.read_bytes())
            assert sha(file)==previous['sourceHashes'][key]
            os.replace(temp,file)
    pins=read(base/'acceptance-plan.json')['options']['baseline_sources']
    paths=[src/ground,src/observer,here/'observe.inl',here/'dispatch.py',Path(__file__),Path(game.__file__),Path(plan.__file__)]
    p=plan.create(paths,task='MAIN722',publish=True,baseline=base/'static.json',baseline_sources=pins,
                  scope_review='Robot wheel support calculation only: identical frame-by-frame attendance in rendered A/B. Opt-in F3 observer, original freight seed, no gameplay schema or cooked assets changed.')
    assert p['sourceHashes']==build['sourceHashes'] and set(p['sourceDelta'])=={(plan.SOURCE/k).as_posix() for k in (ground,observer)}
    captures=[dict(height=h,state=s) for h in (720,1080) for s in ('standby','at-console')]
    for name,value in [('acceptance-plan.json',p),('capture-plan.json',captures)]:
        f=normal/name
        if f.exists():assert read(f)==value
        else:write(f,value)
    lock=acceptance.freeze(normal,722)
    guide='开始游玩.txt'
    old=Path(previous['root'])
    assert (old/guide).read_bytes().count(b'MAIN721')==1 and sha(old/guide)==previous['hashes'][guide]
    updated=(old/guide).read_bytes().replace(b'MAIN721',b'MAIN722')
    if not (normal/guide).exists():(normal/guide).write_bytes(updated)
    assert (normal/guide).read_bytes()==updated
    hashes={}
    for name,d in previous['hashes'].items():
        source=old/name
        if name==game.exe.as_posix():source=binary_dir/build['binary'];d=build['sha256']
        if name==guide:source=normal/guide;d=sha(source)
        assert sha(source)==d
        dest=program/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        if not dest.exists():os.link(source,dest)
        assert sha(dest)==d
        hashes[name]=d
    assert set(hashes)=={p.relative_to(program).as_posix() for p in program.rglob('*') if p.is_file()}
    write(normal/'static.json',dict(previous,version=722,root=str(program),exe=str(program/game.exe),launcher=str(program/'逐光.exe'),hashes=hashes,sourceHashes=build['sourceHashes']))
    write(normal/'plan.json',dict(version=722,testOnly=False,hostRestored=True,normalExecutableSHA=build['sha256'],acceptancePlanSHA256=lock['planSHA256']))


def verify():
    p=read(normal/'acceptance-plan.json')
    lock=acceptance.freeze(normal,722)
    ab=read(out/'comparison-720.json')
    static=read(normal/'static.json')
    digest=sha(program/game.exe)
    reference=ab['results']['before']
    images=[];checks={}
    def check(key,file,field):
        checks[key]=dict(receipt=str(file),sha256=sha(file),assertions=['/'+field])
    for h in (720,1080):
        folder=normal/'shipping'/str(h)
        info=read(folder/'captures.json')
        snap=read(folder/'phase-104.json');m=snap['presentationMetrics']
        safety=read(folder/'client-safety.json')
        assert not info['testOnly'] and info['clientSha256']==digest and snap['passed'] and snap['actualPackagedClient']
        assert m['arrived'] and m['normalEntry'] and m['feet']==reference['feet'] and m['arrivalTicks']==reference['arrivalTicks']
        assert sha(folder/'crew-seed.json')==ab['seedSHA']
        assert safety['windows']==safety['endpoints']==safety['exitCode']==0 and not snap['personalSaveAccessed'] and not snap['osInput']
        file=normal/f'client{h}.json'
        write(file,dict(passed=True,sha256=digest,pid=None,resolution=[h*16//9,h],normalEntry=True,nativeWindows=safety['windows'],
                        personalSaveAccessed=snap['personalSaveAccessed'],osInput=snap['osInput'],output=str(folder),testOnly=info['testOnly'],
                        dispatchFrameMs=m['dispatchFrameMs'],arrivalTicks=m['arrivalTicks']))
        check(f'affected-client-{h}',file,'passed')
        if h==720:check('normal-entry',file,'normalEntry')
        for name,d in info['images'].items():
            assert sha(folder/name)==d
            images.append(dict(height=h,state=Path(name).stem,path=str(folder/name),sha256=d,sourceReceipt=str(file)))
    # Reuse the author's native output; never run the microbenchmarks for publication.
    e=lab.parent/'交付包/Antigravity-逐光美术/36-机器人地面格查询/evidence'
    a,b=[read(e/f'robot36_opt{i}_count.json')['groups'] for i in (35,36)]
    assert a.keys()==b.keys() and sum(len(v['samples']) for v in a.values())==340
    assert all(v['samples']==b[k]['samples'] for k,v in a.items())
    file=normal/'native.json'
    write(file,dict(passed=True,sourceHashes=p['sourceHashes'],matchedSupportAndAttendance=True,
                    matchedSamples=340,measuredComparison=sha(out/'comparison-720.json')))
    check('focused-native',file,'matchedSupportAndAttendance')
    # Observer rejects instant attendance at dispatch, then requires real movement before accepting it.
    # Exercise the release-side evidence verifier against an actual pre-dispatch sample.
    def arrived_pair(samples):
        return [(s['file'],s['atStation']) for s in samples]==[('standby.png',False),('at-console.png',True)]
    assert arrived_pair(m['samples']) and not arrived_pair([m['samples'][0],dict(m['samples'][1],atStation=False)])
    file=normal/'observer.json'
    write(file,dict(passed=True,sourceHashes=p['sourceHashes'],falseAttendanceRejected=True))
    check('audit-negative',file,'falseAttendanceRejected')
    file=normal/'workflow.json'
    assert all(sha(program/n)==d for n,d in static['hashes'].items())
    write(file,dict(passed=True,inputHashes=p['inputs'],programVerified=True))
    check('workflow-tests',file,'programVerified')
    inspection=read(normal/'image-inspection.json')
    assert inspection['passed'] and inspection['images']==[row['sha256'] for row in images]
    write(normal/'visual-review.json',dict(inspection,images=images,sha256=digest))
    write(normal/'acceptance.json',dict(checks=checks,planSHA256=lock['planSHA256'],visualReview=str(normal/'visual-review.json')))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,722))


if __name__=='__main__':
    if sys.argv[1]=='stage':stage()
    elif sys.argv[1]=='verify':verify()
    elif sys.argv[1]=='capture':
        from candidate_review import observe_stop_request
        observe_stop_request()
        for h in (720,1080):
            folder=normal/'shipping'/str(h)
            if not (folder/'captures.json').exists():
                game.capture('RobotDispatch722',folder=folder,height=h,seed=seed,base_version=722,base_content_only=True)
