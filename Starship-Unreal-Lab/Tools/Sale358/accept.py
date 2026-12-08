"""Fixed independent Meadow353 campaign in the unchanged ordinary MAIN358 client."""
import ctypes
import datetime
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import uuid

sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/Playable273'))
import verify as runner
guard=runner.guard
read,write,sha=runner.read,runner.write,runner.sha
OUT=LAB/'Automation/Evidence/Sale358'
SEED=OUT/'settled-seed.json'
SEED_SHA='49a4bb5fc7661241742199afb49d00cf4f159ff560879f6079ef7d27b2749c0b'
NAMES=['nx-orders-a','nx-orders-b','nx-taken','nx-loading-why','nx-ready','nx-departed','hv-arrive','hv-save-failed',
       'hv-unloading-why','hv-in-transit','hv-returning-why','hv-unloaded','hv-f2-yard','hv-ledger','hv-history']

def run(height,branch):
    assert height in (720,1080) and branch in ('split','whole')
    static=read(OUT/'normal-r2/static.json');exe=Path(static['exe']);root=Path(static['root'])
    assert root==LAB/'Builds/Wayfarer-Playable-358-r2/Windows' and static['version']==358 and not static['testOnly']
    assert guard.normal_token(guard.kernel.GetCurrentProcess()) and sha(SEED)==SEED_SHA
    assert all(sha(root/n)==h for n,h in static['hashes'].items())
    result=OUT/f'shipping-r2/{height}/{branch}';result.mkdir(parents=True,exist_ok=True)
    if (result/'status.json').is_file():
        prior=read(result/'status.json')
        if prior['passed'] and prior['sha256']==sha(exe):
            assert all(sha(result/n)==h for n,h in read(result/'originals.json').items())
            print('Reused complete same-client receipt');return
        raise RuntimeError('Incomplete run retained; inspect before retry')
    runner.gate.low_load(result)
    ident=uuid.uuid4().hex
    fixture=root/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
    config=fixture/'UserData/Saved/Config/Windows';config.mkdir(parents=True)
    shutil.copyfile(SEED,fixture/'settled-seed.json')
    (config/'Engine.ini').write_text('[SystemSettings]\nt.MaxFPS=30\n','utf8')
    phases=[96,97]
    state=dict(task='MAIN358',passed=False,sha256=sha(exe),exe=str(exe),fixture=str(fixture),
        seedSha256=SEED_SHA,phases=[],pid=None,osInput=False,nativeWindows=0,personalSaveAccessed=False)
    proc=None;reader=guard.GpuLoad();observations=[]
    started=datetime.datetime.now().astimezone().isoformat()
    security=LAB/'Automation/Evidence/ShippingAcceptance'/('orders357-'+ident)
    security.mkdir(parents=True)
    guard.security_events(started,exe,security/'security-before.json')
    shutil.copy2(security/'security-before.json',result/'security-before.json')
    state['securityEvidence']=str(security)
    def record():write(result/'status.json',state)
    record()
    try:
        for phase in phases:
            assert not guard.player_activity(guard.processes()),'Player active; deferred'
            args=[str(exe),'-WayfarerPackageAudit','-WayfarerSale358','-WayfarerAuditId='+ident,
                '-WayfarerAuditPhase='+str(phase),'-UserDir='+str(fixture/'UserData'),'-RenderOffScreen',
                '-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog',
                '-NoEpicPortal','-notraceserver','-windowed','-ForceRes',f'-ResX={height*16//9}',f'-ResY={height}']
            if branch=='whole':args.append('-WayfarerSale358Whole')
            assert not (LAB/'Automation/stop-shipping-acceptance').exists(),'Stop requested'
            with (result/f'phase-{phase}.log').open('wb') as log:
                proc=subprocess.Popen(args,cwd=root,creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
            state['pid']=proc.pid;record();start=last=time.monotonic();busy=None
            while proc.poll() is None:
                assert not (LAB/'Automation/stop-shipping-acceptance').exists(),'Stop requested'
                assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and guard.windows(proc.pid)==0
                snap=guard.processes();guard.require_no_authorization(snap,result/f'authorization-{phase}.json',proc.pid)
                assert not guard.player_activity(snap,proc.pid),'Player active; deferred'
                assert not guard.endpoints(proc.pid),'Unexpected network endpoint'
                now=time.monotonic()
                if now-last>=1:
                    val=reader.sample(proc.pid);observations.append(val);last=now
                    busy=(now if busy is None else busy) if val['externalBusyPercent']>40 else None
                    assert busy is None or now-busy<15,'External GPU workload resumed'
                assert now-start<360,'Client timeout'
                time.sleep(.05)
            report=read(fixture/f'phase-{phase}.json');write(result/f'phase-{phase}.json',report)
            assert proc.returncode==0 and report['passed'],[x for x in report['checks'] if not x['pass']]
            assert report['actualPackagedClient'] and not report['personalSaveAccessed'] and not report['nativeWindow']
            state['phases'].append(phase);state['pid']=None;record()
        p=read(result/'phase-96.json')['presentationMetrics']
        q=read(result/'phase-97.json')['presentationMetrics']
        assert p['finalState']==q['recoveredState']
        assert p['salesAdded']==(1 if branch=='whole' else 2)
        assert p['creditsBeforeTravel']==4274
        assert p['summary']['ongoing']['tradeProfit']==p['saleProceeds']-597
        names=[Path(x['file']).stem for x in p['samples']]
        assert len(names)==(8 if branch=='whole' else 13)
        for name in names:shutil.copy2(fixture/(name+'.png'),result/(name+'.png'))
        shutil.copyfile(fixture/'campaign-unreal.json',result/'post-test-fixture.json')
        write(result/'originals.json',{n+'.png':sha(result/(n+'.png')) for n in names})
        state['passed']=True
    finally:
        if proc is not None and proc.poll() is None:proc.terminate();proc.wait(timeout=20)
        state['pid']=None;record();reader.close()
        write(result/'gpu.json',observations)
        guard.security_events(started,exe,security/'security-after.json')
        shutil.copy2(security/'security-after.json',result/'security-after.json')
        for f in fixture.glob('*.png'):
            if not (result/f.name).exists():shutil.copy2(f,result/f.name)
        assert sha(SEED)==SEED_SHA and sha(exe)==state['sha256']
    print(json.dumps(state,ensure_ascii=False))

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    run(int(sys.argv[1]),sys.argv[2])
