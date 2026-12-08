"""Fixed independent MAIN359 campaign in the unchanged ordinary MAIN359 client."""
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
OUT=LAB/'Automation/Evidence/Orders359'
SEED=OUT/'relay-cleared-seed.json'
SEED_SHA='a373e5f4aa8038ac4ea4e5bc4a72d8d3c03d384257d105792317ab162ed04fc9'

def run(height):
    assert height in (720,1080)
    static=read(OUT/'normal-r2/static.json');exe=Path(static['exe']);root=Path(static['root'])
    assert root==LAB/'Builds/Wayfarer-Playable-359-r2/Windows' and static['version']==359 and not static['testOnly']
    assert guard.normal_token(guard.kernel.GetCurrentProcess()) and sha(SEED)==SEED_SHA
    assert all(sha(root/n)==h for n,h in static['hashes'].items())
    result=OUT/f'shipping-r2/{height}';result.mkdir(parents=True,exist_ok=True)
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
    shutil.copyfile(SEED,fixture/'relay-cleared-seed.json')
    (config/'Engine.ini').write_text('[SystemSettings]\nt.MaxFPS=30\n','utf8')
    phases=[98,99]
    state=dict(task='MAIN359',passed=False,sha256=sha(exe),exe=str(exe),fixture=str(fixture),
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
            args=[str(exe),'-WayfarerPackageAudit','-WayfarerOrders359','-WayfarerAuditId='+ident,
                '-WayfarerAuditPhase='+str(phase),'-UserDir='+str(fixture/'UserData'),'-RenderOffScreen',
                '-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog',
                '-NoEpicPortal','-notraceserver','-windowed','-ForceRes',f'-ResX={height*16//9}',f'-ResY={height}']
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
        p=read(result/'phase-98.json')['presentationMetrics']
        q=read(result/'phase-99.json')['presentationMetrics']
        assert p['loadedState']==q['recoveredState']
        assert p['onBoard']==q['onBoard']==12
        assert p['finalState']['credits']==4943
        names=[Path(x['file']).stem for d in (p,q) for x in d['samples']]
        assert len(names)==10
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
    run(int(sys.argv[1]))
