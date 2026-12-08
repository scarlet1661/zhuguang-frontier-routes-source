"""Compare P0 photographs to the ordinary P1 build at the same camera, then bind the release evidence."""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from publish import BASE, E, LAB, NORMAL, OUT, P0, POSES, SEED, acceptance, native, read, sha, write
from PumpMount739.compare import pair


def comparison():
    boards=OUT/'comparison'
    boards.mkdir(exist_ok=True)
    baseline=read(P0/'review.json')
    results={}
    for h in (720,1080):
        after=NORMAL/'shipping'/str(h)
        old=P0/str(h)
        cap=read(after/'captures.json')
        history=read(old/'captures.json')
        assert cap['samples']==[s for s in history['samples'] if Path(s['file']).stem in POSES]
        assert cap['clientSha256']==read(NORMAL/'plan.json')['normalExecutableSHA']
        assert sha(after/'crew-seed.json')==sha(old/'crew-seed.json')==sha(SEED)
        results[str(h)]={}
        for pose in POSES:
            filename=pose+'.png'
            view=pose.rsplit('-',1)[1]
            a=old/filename
            b=after/filename
            original=baseline['runs'][str(h)]['views'][view]
            assert sha(a)==original['afterSHA']==history['images'][filename] and sha(b)==cap['images'][filename]
            with Image.open(a) as before,Image.open(b) as current:
                assert before.size==current.size==(h*16//9,h)
                frames=[before.convert('RGB'),current.convert('RGB')]
            labels=['改前 P0　普通客户端实拍','改后 P1　普通客户端实拍']
            pair(frames,labels,boards/f'{view}-{h}.png')
            # Same crop in each real frame; keep light and tone untouched.
            detail=(778,382,930,447) if view=='entry' else (474,90,805,208)
            box=tuple(round(v*h/720) for v in detail)
            pair([im.crop(box) for im in frames],['P0 · 改前','P1 · 改后'],boards/f'{view}-detail-{h}.png')
            area=(876,394,898,425) if view=='entry' else (712,98,754,165)
            roi=tuple(round(v*h/720) for v in area)
            delta=np.abs(np.asarray(frames[0],dtype=np.int16)-np.asarray(frames[1],dtype=np.int16)).max(axis=2)
            x,y,r,t=roi
            control=(505,333,779,408) if view=='counter' else (700,325,750,390)
            x1,y1,r1,t1=(round(v*h/720) for v in control)
            result=dict(before=str(a),after=str(b),beforeSHA=sha(a),afterSHA=sha(b),camera=original['camera'],
                        focalFov=76,rect=roi,changedOver16=int((delta[y:t,x:r]>16).sum()),
                        control='existing yellow tray' if view=='counter' else 'hall background',
                        controlMedianAbsMaxRGB=float(np.median(delta[y1:t1,x1:r1])))
            results[str(h)][view]=result
    write(boards/'photos.json',results)


def accept():
    scope=read(NORMAL/'acceptance-plan.json')
    expected=read(NORMAL/'plan.json')['normalExecutableSHA']
    photos=read(OUT/'comparison/photos.json')
    observed=read(OUT/'comparison/visual-decision.json')
    assert observed['accept'] is True and observed['reviewedPhotosSHA']==sha(OUT/'comparison/photos.json')
    images=[]
    for h in (720,1080):
        folder=NORMAL/'shipping'/str(h)
        phase=read(folder/'phase-126.json')
        cap=read(folder/'captures.json')
        safety=read(folder/'client-safety.json')
        assert safety['windows']==safety['endpoints']==safety['exitCode']==0
        assert phase['passed'] and phase['actualPackagedClient'] and not any(phase[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
        assert cap['clientSha256']==expected and not cap['testOnly']
        m=phase['presentationMetrics']
        assert m['normalEntry'] and m['passed'] and m['noTransactions'] and m['fixedObservers']
        checks={c['name'] for c in phase['checks'] if c['pass']}
        assert {'P1 rack at the right counter uses the two station materials and has no collision','counter E opens station trade',
                'counter market provides a food sell quote','quoted sale is confirmable with positive proceeds',
                'cancel returns to goods and E leaves the counter without changing money or cargo'}<=checks
        quote=m['counterQuote']
        assert quote['ok'] and quote['total']>0
        report=NORMAL/f'client{h}.json'
        for state in POSES:
            path=folder/(state+'.png')
            ref=photos[str(h)][state.rsplit('-',1)[1]]
            assert ref['afterSHA']==sha(path)==cap['images'][path.name] and sha(Path(ref['before']))==ref['beforeSHA']
            images.append(dict(height=h,state=state,path=str(path),sha256=ref['afterSHA'],sourceReceipt=str(report)))
        write(report,dict(passed=True,sha256=expected,normalEntry=True,pid=None,output=str(folder),
            testOnly=False,osInput=False,personalSaveAccessed=False,nativeWindows=0,resolution=[h*16//9,h],
            saleQuote=quote,credits=phase['credits'],cargo=phase['cargoUnits'],cancelledWithoutTransaction=True,phaseSHA=sha(folder/'phase-126.json')))
    tests=['test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work',
           'test_acceptance.ReleaseGate.test_old_client','test_acceptance.ReleaseGate.test_failed_assertion']
    result=subprocess.run([sys.executable,'-B','-m','unittest','-v',*tests],cwd=LAB/'Tools/Workflow',check=True,
                          capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    (NORMAL/'workflow-tests.log').write_bytes(result.stdout+result.stderr)
    write(NORMAL/'workflow.json',dict(passed=True,inputHashes=scope['inputs'],logSHA=sha(NORMAL/'workflow-tests.log')))
    write(NORMAL/'audit.json',dict(passed=True,sourceHashes=scope['sourceHashes'],tests=tests[1:]))
    write(NORMAL/'native.json',dict(passed=True,sourceHashes=scope['sourceHashes'],reopened=read(OUT/'native/reopen.json'),
          cooked=native(),buildSHA=sha(OUT/'shipping-build/build.json')))
    write(NORMAL/'visual-review.json',dict(passed=True,sha256=expected,images=images,decision=observed,
          comparison=str(OUT/'comparison/photos.json'),originals=str(P0/'review.json')))
    names={'workflow-tests':'workflow','audit-negative':'audit','focused-native':'native','normal-entry':'client720',
           'affected-client-720':'client720','affected-client-1080':'client1080'}
    checks={}
    for name in scope['requiredChecks']:
        path=NORMAL/(names[name]+'.json')
        checks[name]=dict(receipt=str(path),sha256=sha(path),assertions=['/normalEntry' if name=='normal-entry' else '/passed'])
    write(NORMAL/'acceptance.json',dict(planSHA256=sha(NORMAL/'acceptance-plan.json'),visualReview=str(NORMAL/'visual-review.json'),checks=checks))
    write(NORMAL/'acceptance-verified.json',acceptance.verify(NORMAL,740))


if __name__=='__main__':
    for action in sys.argv[1:]:
        {'compare':comparison,'accept':accept}[action]()
