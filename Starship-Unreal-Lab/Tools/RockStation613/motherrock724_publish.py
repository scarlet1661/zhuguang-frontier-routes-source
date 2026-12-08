"""Review the final client frames and install its verified package with a rollback."""
import sys
from pathlib import Path
from PIL import Image
from motherrock724_release import (
    acceptance, base, digest, game, lab, normal, observe_stop_request, out, program,
    read, release, rock, same_view, states, write,
)


def review():
    pairs=read(rock/'review/pairs.json')['pairs']
    images=[]
    comparisons={}
    for h in (720,1080):
        record=normal/f'client{h}.json'
        verified=read(record)
        assert verified['passed'] and verified['sha256']==digest(program/game.exe)
        folder=Path(verified['output'])
        cap=read(folder/'captures.json')
        assert not cap['testOnly']
        samples={s['file']:s for s in cap['samples']}
        for state in states:
            name=state+'.png'
            img=folder/name
            sha=digest(img)
            assert sha==cap['images'][name]
            images.append(dict(height=h,state=state,path=str(img),sha256=sha,sourceReceipt=str(record)))
            if state=='approach-far': continue
            entry=pairs[f'{state}-{h}']
            before=Path(entry['stock'])
            assert digest(before)==entry['stockSHA']
            with Image.open(before) as a, Image.open(img) as b:
                assert a.size==b.size==(h*16//9,h)
                board=Image.new('RGB',(a.width,a.height*2))
                board.paste(a,(0,0)); board.paste(b,(0,a.height))
                board.save(out/f'{state}-{h}-before-after.png')
            comparisons[f'{state}-{h}']=dict(before=str(before),beforeSHA=entry['stockSHA'],after=str(img),afterSHA=sha)
        # Reject a believable-looking wrong capture using real samples from this run.
        # Give the berth frame the correct rear filename so the camera identity itself is exercised.
        wrong=dict(samples['berth-wide.png'],file='rear-underside.png')
        try:
            same_view(samples['rear-underside.png'],wrong)
        except ValueError as exc:
            assert 'siteCameraCm' in str(exc) or 'rotation' in str(exc),str(exc)
        else:
            raise AssertionError('Berth camera passed as rear inspection view')
    write(out/'comparisons.json',comparisons)
    p=read(normal/'acceptance-plan.json')
    write(normal/'observer.json',dict(passed=True,sourceHashes=p['sourceHashes'],wrongCameraRejected=True))
    write(normal/'review-images.json',images)


def install():
    images=read(normal/'review-images.json')
    inspection=read(normal/'image-inspection.json')
    assert inspection['passed'] and inspection['images']=={i['path']:i['sha256'] for i in images}
    p=read(normal/'acceptance-plan.json')
    receipts={'workflow-tests':'workflow','focused-native':'native','audit-negative':'observer',
              'affected-client-720':'client720','affected-client-1080':'client1080',
              'normal-entry':'client720','flight-handoff':'client1080'}
    checks={}
    for key in p['requiredChecks']:
        file=normal/(receipts[key]+'.json')
        prop={'audit-negative':'wrongCameraRejected','flight-handoff':'flightHandoff','normal-entry':'normalEntry'}.get(key,'passed')
        checks[key]=dict(receipt=str(file),sha256=digest(file),assertions=['/'+prop])
    write(normal/'visual-review.json',dict(passed=True,images=images,sha256=digest(program/game.exe),judgement=inspection['judgement']))
    write(normal/'acceptance.json',dict(checks=checks,planSHA256=digest(normal/'acceptance-plan.json'),visualReview=str(normal/'visual-review.json')))
    acceptance.verify(normal,724)
    previous=read(base.parent/'desktop-installation.json')
    assert all(digest(Path(i['path']))==i['sha256'] for i in previous['links'])
    if not (normal/'installed.json').exists():
        assert digest(Path(previous['executable']))==previous['executableSha256']
        release.OUT,release.DEST=normal,program.parent
        client=release.playable
        client.OUT,client.DEST,client.paths,client.OLD=normal,program.parent,release.paths,base/'installed.json'
        client.install(723,724)
    receipt=read(normal/'installed.json')
    assert receipt['installed'] and receipt['version']==724 and not receipt['personalSaveAccessed']
    target=Path(receipt['target'])
    assert all(digest(target/k)==v for k,v in read(normal/'static.json')['hashes'].items())
    assert all(digest(Path(receipt['rollback'])/k)==v for k,v in read(base/'static.json')['hashes'].items())
    assert all(digest(Path(i['path']))==i['sha256'] for i in previous['links'])
    write(out/'desktop-installation.json',dict(previous,task='MAIN724',version=724,executableSha256=digest(target/game.exe),rollback=receipt['rollback']))


if __name__=='__main__':
    observe_stop_request()
    {'review':review,'install':install}[sys.argv[1]]()
