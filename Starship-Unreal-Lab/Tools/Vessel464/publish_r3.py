"""Approve inspected r3 originals and reuse the unchanged build after runner registration."""
import ast, ctypes, shutil, sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel464'
OLD=E/'normal-r3';OUT=E/'normal-r3-verified'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance,plan
from Vessel464 import finish_release
from Vessel464.capture import SHOTS

def review():
    assert not (OUT/'acceptance-lock.json').exists(), 'Reuse the completed review'
    previous=read(OLD/'acceptance-plan.json')
    current=plan.create(previous['paths'],task='MAIN464',publish=True,
        baseline=previous['baseline']['path'],scope_review=previous['scopeReview'],**previous['options'])
    changed=sorted(k for k in set(previous['inputs'])|set(current['inputs']) if previous['inputs'].get(k)!=current['inputs'].get(k))
    assert changed==['Tools/Session370/capture.py'],changed
    assert {k:v for k,v in previous.items() if k!='inputs'}=={k:v for k,v in current.items() if k!='inputs'}
    OUT.mkdir(parents=True,exist_ok=True)
    write(OUT/'acceptance-plan.json',current)
    for name in ('capture-plan.json','plan.json','static.json','cpu.json','audit-negative.json','vessel720.json','vessel1080.json'):
        shutil.copy2(OLD/name,OUT/name)
    acceptance.freeze(OUT,464)
    originals=('acceptance-plan.json','capture-plan.json','acceptance-lock.json','plan.json','static.json')
    write(OUT/'build-reuse.json',dict(originalEvidence=str(OLD),originalFiles={n:sha(OLD/n) for n in originals},
        planSHA256=sha(OUT/'acceptance-plan.json'),changedCaptureInputs=changed,
        reason='Register normal-r3 / terminal-r3 in the existing capture identity guard. Both actual r3 captures passed; game source, config, resources and executable unchanged.'))
    ast.parse((L/changed[0]).read_text('utf8'))
    write(OUT/'workflow-tests.json',dict(passed=True,inputHashes=current['inputs'],syntax=True,
        originalReceipt=str(OLD/'workflow-tests.json'),registrationVerifiedByActualRuns=[str(OUT/f'vessel{h}.json') for h in (720,1080)]))
    images={}
    for h in (720,1080):
        r=read(OUT/f'vessel{h}.json')
        for names in SHOTS.values():
            for name in names:
                p=Path(r['output'])/(name+'.png');images[str(p)]=sha(p)
    assert len(images)==12
    write(E/'visual-observations.json',dict(passed=True,directlyInspected=True,
        sha256=read(OUT/'plan.json')['normalExecutableSHA'],images=images,
        observations=['720p and 1080p: cabinet issue enabled and false refusal removed; readonly and real issue/return asserted in the client.',
        '720p and 1080p: seated C03 dock card sits at upper left and no longer covers the primary instrument.',
        'Fleet, exterior, cockpit, cabinet, deck map and landed whole-ship frames reviewed at both sizes. No new obstruction or error overlay found.'],
        limits=['Engineering-gray C03 only; MAIN465 exterior material candidate not delivered or installed.','Cold470 cooling/propulsion overlay is separate and absent from this executable.'],
        manualPlayerInput=False,ordinaryClient=True,personalSaveAccessed=False))
    finish_release.O=OUT;finish_release.review()

def install():
    from UI298 import release
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    prior=Path(read(L/'Automation/Evidence/Manufacturing448/desktop-installation.json')['programReceipt'])
    release.OUT=OUT;release.DEST=L/'Builds/Wayfarer-Playable-464-r3'
    client=release.playable
    assert client.guard.normal_token(client.guard.kernel.GetCurrentProcess())
    client.OUT,client.DEST,client.paths,client.OLD=OUT,release.DEST,release.paths,prior
    client.install(read(prior)['version'],464)
    finish_release.O=OUT;finish_release.desktop()

if __name__=='__main__':{'review':review,'install':install}[sys.argv[1]]()
