"""Fixed two-process normal-time journey, only after the existing GPU idle gate."""
import ctypes,datetime,json,shutil,subprocess,sys,time,uuid,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
from shipping import LAB,OUT,E,paths,read,write,sha,guard
from verify_player_package import manifest
spec=importlib.util.spec_from_file_location('gate272',LAB/'Tools/World272/render.py')
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)

def run(size,locked_view=None,brake=False,replay=False,timing=False,processing_seed=None):
    assert size in (720,1080) and guard.normal_token(guard.kernel.GetCurrentProcess())
    _,candidate=paths();static=read(OUT/'static.json');root=Path(static['root']);exe=Path(static['exe'])
    assert root==candidate/'Windows' and exe==root/'WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
    assert static['passed'] and static['testOnly'] and all(sha(root/r)==h for r,h in static['hashes'].items());manifest(exe)
    uid=uuid.uuid4().hex;stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    task=read(OUT/'plan.json')['task'];label={'MAIN275':'flight275','MAIN278':'world278','MAIN279':'world279','MAIN287':'dock287','MAIN288':'dock288','MAIN291':'flight291','MAIN292':'flight292'}[task]
    industrial=task in ('MAIN291','MAIN292')
    assert locked_view in (('cockpit','external') if task in ('MAIN287','MAIN288') or industrial else (None,))
    assert not brake or task=='MAIN288' or industrial
    assert not replay or task=='MAIN288' or industrial
    checkpoint=OUT.parent/'midflight' if industrial else E/'Dock288-20261101/shipping/midflight'
    if locked_view:label+='-'+locked_view
    if brake:label+='-brake'
    if timing:
        assert task=='MAIN288' and locked_view and brake and replay
        label+='-timing'
    output=E/'ShippingAcceptance'/(stamp+'-'+label+'-'+str(size)+'-'+uid[:8]);output.mkdir(parents=True)
    fixture=root/'WayfarerCandidate/Automation/Verification'/('save_package_'+uid);fixture.mkdir(parents=True)
    state=dict(task=task,resolution=[size*16//9,size],output=str(output),candidate=str(candidate),fixture=str(fixture),
               passed=False,state='preflight',personalSaveAccessed=False,desktopUpdated=False,phases=[],pid=None,lockedView=locked_view)
    state['mediaPurpose']='process-only' if locked_view else 'measurement'
    def record():write(output/'status.json',state);write(OUT/f'shipping-{size}.json',state)
    record();proc=None;reader=None;observations=[]
    try:
        phases=(35,36)
        if processing_seed:
            assert industrial and not timing
            shutil.copyfile(processing_seed,fixture/'industrial-seed.json')
            state['industrialSeedSHA']=sha(processing_seed);record()
        if replay:
            seed=checkpoint
            seed_record=read(seed/'receipt.json')
            phase35=Path(seed_record['phase35'])
            assert phase35.resolve().parent.parent==(E/'ShippingAcceptance').resolve()
            source=read(phase35)
            assert source['phase']==35 and source['passed'] and source['actualPackagedClient']
            if industrial:
                assert seed_record['executable']==sha(exe) and seed_record['industrialSeedSHA']==state['industrialSeedSHA']
            assert set(seed_record['hashes'])=={'campaign-unreal.json','flight275-state.json'}
            for name,h in seed_record['hashes'].items():
                assert sha(seed/name)==h and not (fixture/name).exists()
                shutil.copy2(seed/name,fixture/name)
            state['replayedPhase35']=str(phase35);record()
            phases=(36,)
        gate.low_load(output)
        started=datetime.datetime.now().astimezone().isoformat();guard.security_events(started,exe,output/'security-before.json')
        reader=guard.GpuLoad()
        for phase in phases:
            assert not (LAB/'Automation/stop-shipping-acceptance').exists() and not guard.player_activity(guard.processes())
            args=[str(exe),'-WayfarerPackageAudit','-WayfarerAuditId='+uid,'-WayfarerAuditPhase='+str(phase),
                  '-UserDir='+str(fixture/'UserData'),'-RenderOffScreen','-unattended','-nosplash','-nosound','-NoAudio',
                  '-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver','-windowed','-ForceRes',f'-ResX={size*16//9}',f'-ResY={size}']
            if locked_view:args.append('-Dock287View='+locked_view)
            if timing:args.append('-WorkflowTiming')
            if brake:args.append('-Dock288Brake')
            old=guard.kernel.SetErrorMode(0x8003)
            try:
                with (output/f'phase-{phase}.log').open('wb') as log:
                    proc=subprocess.Popen(args,cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
            finally:guard.kernel.SetErrorMode(old)
            state.update(pid=proc.pid,phase=phase,state='running');record();print('Shipping',size,phase,proc.pid,str(output),flush=True)
            start=last=time.monotonic();busy=None
            while proc.poll() is None:
                assert not (LAB/'Automation/stop-shipping-acceptance').exists()
                assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and guard.windows(proc.pid)==0
                snapshot=guard.processes();guard.require_no_authorization(snapshot,output/f'authorization-{phase}.json',proc.pid)
                if guard.player_activity(snapshot,proc.pid):raise RuntimeError('Player active; stop own test')
                endpoints=guard.endpoints(proc.pid)
                if endpoints:write(output/f'endpoints-{phase}.json',endpoints)
                assert not endpoints,'Unexpected endpoint'
                now=time.monotonic()
                if now-last>=1:
                    observation=reader.sample(proc.pid);observations.append(observation);last=now
                    busy=(busy if busy is not None else now) if observation['externalBusyPercent']>40 else None
                    if busy is not None and now-busy>=15:raise RuntimeError('External GPU load returned')
                assert now-start<900,'Normal-time client timeout'
                time.sleep(.05)
            report=read(fixture/f'phase-{phase}.json');write(output/f'phase-{phase}.json',report)
            assert proc.returncode==0 and report['passed'],report['checks'][-6:]
            m=report['presentationMetrics'];assert report['actualPackagedClient'] and not report['personalSaveAccessed'] and not report['nativeWindow']
            assert m['normalFrameDelta'] and m['actualPlayerViewport']
            if timing:assert m['timingOnly'] and not m['images'] and m['frameCount']>100
            else:assert len(m['images'])>=4
            from PIL import Image
            for entry in m['images']:
                name=entry['file'];assert Path(name).name==name
                with Image.open(fixture/name) as im:assert im.size==tuple(state['resolution'])
                shutil.copy2(fixture/name,output/name)
            if industrial and phase==35:
                # A closed game process produced both files. Reuse this exact
                # boundary for the second camera instead of simulating leg one twice.
                seed=checkpoint;seed.mkdir(exist_ok=True)
                import json
                assert json.loads(read(fixture/'campaign-unreal.json')['payload'])==read(fixture/'flight275-state.json')
                hashes={n:sha(fixture/n) for n in ('campaign-unreal.json','flight275-state.json')}
                for n in hashes:shutil.copy2(fixture/n,seed/n)
                write(seed/'receipt.json',dict(hashes=hashes,phase35=str(output/'phase-35.json'),
                      executable=sha(exe),industrialSeedSHA=state['industrialSeedSHA']))
            state['phases'].append(phase);state['pid']=None;record()
            if industrial and phase==35:
                subprocess.run([sys.executable,'-B','-X','utf8',str(LAB/'Tools/Flight291/review.py'),task],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        guard.security_events(started,exe,output/'security-after.json')
        state.update(passed=True,state='captured',visualReviewPending=True)
    except BaseException as ex:state.update(state='stopped',error=str(ex));raise
    finally:
        if proc and proc.poll() is None:proc.kill();proc.wait()
        if reader:reader.close()
        write(output/'observations.json',observations);state.update(pid=None);record()
if __name__=='__main__':
    assert len(sys.argv)==2
    run(int(sys.argv[1]))
