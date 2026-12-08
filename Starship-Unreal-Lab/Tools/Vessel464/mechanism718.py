"""Release the audited C03-only mechanism program with all MAIN717 content intact."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import uuid

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/RockStation613'))
from candidate_review import game, observe_stop_request
from Workflow import acceptance, plan

base = LAB/'Automation/Evidence/DoorFrame717r1/normal'
out = LAB/'Automation/Evidence/Mechanisms718/normal-r1'
package = LAB.parent/'交付包/Antigravity-逐光美术/25-雪鸮机构原生接入'
dest = LAB/'Builds/Wayfarer-Playable-718'
root = dest/'Windows'
shots = {125:['c03-fleet','c03-exterior','c03-cockpit','c03-cabinet','c03-deck'],
         126:['c03-surface-arrival'],127:[]}
read,write,sha = game.read,game.write,game.digest


def stage():
    old=read(base/'static.json')
    audit=read(LAB/'Automation/Evidence/Mechanisms717/source-and-package-audit.json')
    keys=audit['sourceDelta']
    pinned=read(base/'acceptance-plan.json')['options']['baseline_sources']
    paths=[plan.SOURCE/k for k in keys]+[Path(__file__),LAB/'Tools/Workflow/plan.py']
    p=plan.create(paths,task='MAIN718',publish=True,surfaces=2,impacts=['transaction'],
                  baseline=base/'static.json',baseline_sources={k:v for k,v in pinned.items() if k not in keys},
                  scope_review='Four C03 pose-cache files. Reuse the audited shipping program; retain all MAIN717 content. Exercise landing, boarding, freight and failure recovery.')
    assert p['sourceHashes']==dict(old['sourceHashes'],**keys)
    out.mkdir(parents=True,exist_ok=True)
    write(out/'acceptance-plan.json',p)
    write(out/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for group in shots.values() for s in group])
    lock=acceptance.freeze(out,718)
    binary=Path(audit['candidate'])/game.exe
    assert sha(binary)==audit['packageDelta'][game.exe.as_posix()]==read(package/'main716-candidate/summary.json')['candidateExeSha256'].lower()
    guide='开始游玩.txt'
    oldroot=Path(old['root'])
    guidebytes=(oldroot/guide).read_bytes()
    assert guidebytes.count(b'MAIN717')==1
    (out/guide).write_bytes(guidebytes.replace(b'MAIN717',b'MAIN718'))
    hashes={}
    for rel,expected in old['hashes'].items():
        src=oldroot/rel
        assert sha(src)==expected
        if rel==game.exe.as_posix():src=binary
        if rel==guide:src=out/guide
        dst=root/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():
            if src==binary:shutil.copyfile(src,dst)
            else:os.link(src,dst)
        hashes[rel]=sha(src)
        assert sha(dst)==hashes[rel]
    assert set(hashes)=={f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file()}
    assert {n for n,v in hashes.items() if old['hashes'][n]!=v}=={guide,game.exe.as_posix()}
    write(out/'static.json',dict(old,version=718,root=str(root),exe=str(root/game.exe),launcher=str(root/'逐光.exe'),hashes=hashes,sourceHashes=p['sourceHashes']))
    write(out/'plan.json',dict(version=718,hostRestored=True,testOnly=False,normalExecutableSHA=sha(binary),acceptancePlanSHA256=lock['planSHA256'],sourceAudit=audit))
    previous,current=[read(package/'raw-evidence'/f'{n}.json') for n in ('baseline','merged')]
    assert previous['passed'] and current['passed']
    before,after=previous['metrics'],current['metrics']
    idle='phase1_docked_idle_60f'
    assert before[idle]['counters']['xfmTotal']==1920 and after[idle]['counters']['xfmTotal']==0
    for k in after:
        for name,value in after[k].items():
            if isinstance(value,dict) and ('Poses' in name or 'AfterRecovery' in name and 'Counters' not in name):
                assert before[k][name]==value,(k,name)
    assert after['phase5_gear_final_step_failure_recovery']['doorBRecovered']
    assert all(after['phase6_cargo_partial_failure_recovery'][n] for n in ('step1Ok','step2FailOk','step3RecoverOk','step4SteadyOk'))
    write(out/'native.json',dict(passed=True,poseRecovery=True,sourceHashes=p['sourceHashes'],evidence={n:sha(package/'raw-evidence'/f'{n}.json') for n in ('baseline','merged')}))
    write(out/'workflow.json',dict(passed=True,manifestCompared=True,inputHashes=p['inputs']))


def capture(h):
    static=read(out/'static.json')
    output=out/'shipping'/str(h)
    output.mkdir(parents=True,exist_ok=True)
    assert not (output/'phase-125.json').exists()
    seed=LAB/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    assert sha(seed)==read(package/'main716-candidate/summary.json')['seedSha256'].lower()
    with tempfile.TemporaryDirectory(dir=LAB/'Builds',prefix='Mechanism718-audit-') as temp:
        clone=Path(temp)
        for name,expected in static['hashes'].items():
            src=root/name
            assert sha(src)==expected and not {'saved','playerdata'}&{part.lower() for part in Path(name).parts}
            dst=clone/name
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dst)
        key=uuid.uuid4().hex
        fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+key)
        user=fixture/'UserData'
        cfg=user/'Saved/Config/Windows'
        cfg.mkdir(parents=True)
        (cfg/'Engine.ini').write_bytes(b'[SystemSettings]\nt.MaxFPS=30\n')
        shutil.copyfile(seed,fixture/'crew-seed.json')
        metrics=[]
        for phase,states in shots.items():
            args=[str(clone/game.exe),'-WayfarerPackageAudit','-WayfarerAuditId='+key,f'-WayfarerAuditPhase={phase}','-WayfarerVessel464',
                  '-UserDir='+str(user),'-RenderOffScreen','-windowed','-ForceRes',f'-ResX={h*16//9}',f'-ResY={h}',
                  '-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver']
            game.run_tool(args,clone,str(phase),output)
            report=f'phase-{phase}.json'
            shutil.copyfile(fixture/report,output/report)
            d=read(output/report)
            assert d['actualPackagedClient'] and d['passed'] and not any(d[k] for k in ('osInput','nativeWindow','personalSaveAccessed'))
            m=d['presentationMetrics']
            assert all(m[k] for k in ('passed','normalEntry','transactionRecovery','flightHandoff'))
            metrics.append(m)
            safe=read(output/f'{phase}-safety.json')
            assert safe['samples']>0 and safe['windows']==safe['endpoints']==safe['exitCode']==0
        assert set(p.stem for p in fixture.glob('*.png'))=={s for v in shots.values() for s in v}
        for f in fixture.glob('*.png'):shutil.copyfile(f,output/f.name)
        assert all(a['finalState']==b['loadedState'] and b['crossProcessFreight'] for a,b in zip(metrics,metrics[1:]))
        state=metrics[-1]['finalState']
        assert state['flight']['dock']=='agri_surface' and state['credits']==851 and state['economy']['hold']['water']['units']==1
    write(out/f'client{h}.json',dict(passed=True,normalEntry=True,flightHandoff=True,transactionRecovery=True,crossProcessFreight=True,
          output=str(output),sha256=sha(root/game.exe),pid=None,personalSaveAccessed=False,osInput=False,nativeWindows=0,resolution=[h*16//9,h]))


def install():
    from UI298 import release
    checks={}
    for key,(name,field) in {'workflow-tests':('workflow','manifestCompared'),'focused-native':('native','poseRecovery'),
            'affected-client-720':('client720','passed'),'affected-client-1080':('client1080','passed'),'normal-entry':('client720','normalEntry'),
            'flight-handoff':('client720','flightHandoff'),'transaction-recovery':('client720','transactionRecovery')}.items():
        path=out/(name+'.json')
        checks[key]=dict(receipt=str(path),sha256=sha(path),assertions=['/'+field])
    review=out/'visual-review.json'
    assert read(review)['passed']
    write(out/'acceptance.json',dict(planSHA256=sha(out/'acceptance-plan.json'),checks=checks,visualReview=str(review)))
    prior=read(base.parent/'desktop-installation.json')
    assert all(sha(Path(r['path']))==r['sha256'] for r in prior['links'])
    release.OUT,release.DEST=out,dest
    release.playable.OUT,release.playable.DEST,release.playable.paths,release.playable.OLD=out,dest,release.paths,base/'installed.json'
    release.playable.install(717,718)
    assert sha(Path(prior['executable']))==sha(root/game.exe)
    assert all(sha(Path(r['path']))==r['sha256'] for r in prior['links'])
    write(out.parent/'desktop-installation.json',dict(version=718,task='MAIN718',executable=prior['executable'],links=prior['links'],
          rollback=read(out/'installed.json')['rollback'],installed=True))


if __name__=='__main__':
    observe_stop_request()
    action,=sys.argv[1:]
    if action in ('720','1080'):capture(int(action))
    else:{'stage':stage,'install':install}[action]()
