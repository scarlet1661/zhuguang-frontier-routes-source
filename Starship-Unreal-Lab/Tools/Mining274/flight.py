"""MAIN274: observe flight in immutable preview 273, using only fresh audit saves."""
from pathlib import Path
import datetime, importlib.util, shutil, subprocess, sys, time, uuid
sys.dont_write_bytecode=True
TOOLS=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(TOOLS/'Playable273'))
from package import LAB,OUT as PREVIEW,DEST,read,write,sha,guard,paths
sys.path.insert(0,str(TOOLS/'World272'))
spec=importlib.util.spec_from_file_location('gate274',TOOLS/'World272/render.py')
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
OUT=LAB/'Automation/Evidence/MiningMaterials274-20261031'

def main():
    assert len(sys.argv)==2 and sys.argv[1] in ('1080','720')
    size=int(sys.argv[1]);assert guard.normal_token(guard.kernel.GetCurrentProcess())
    paths();static=read(PREVIEW/'static.json');root=Path(static['root']);exe=Path(static['exe'])
    assert root==DEST/'Windows' and (static['purpose']=='standalone-playable-preview' or (
        static['purpose']=='desktop-release-candidate' and DEST==LAB/'Builds/Wayfarer-Desktop-292' and static['version']==292 and not static['testOnly']))
    # Read only immutable packaged files. Never enumerate or hash PlayerData.
    assert all(sha(root/r)==h for r,h in static['hashes'].items())
    identifier=uuid.uuid4().hex
    output=LAB/'Automation/Evidence/ShippingAcceptance'/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S-flight274-')+str(size)+'-'+identifier[:8])
    fixture=root/'WayfarerCandidate/Automation/Verification'/('save_package_'+identifier)
    assert not fixture.exists();output.mkdir(parents=True);fixture.mkdir(parents=True)
    state=dict(task='MAIN274',mode='flight'+str(size),resolution=[size*16//9,size],
        output=str(output),fixture=str(fixture),exe=str(exe),sha256=sha(exe),passed=False,pid=None,
        phases=[],personalSaveAccessed=False,desktopUpdated=False,osInput=False,nativeWindows=0,
        source=static.get('auditSource','unchanged playable273'),packageVersion=static.get('version'),acceleratedSimulation=True,humanHandlingVerified=False)
    def record():write(output/'status.json',state);write(OUT/('flight'+str(size)+'.json'),state)
    record();proc=None;reader=None;observations=[]
    try:
        gate.low_load(output)
        started=datetime.datetime.now().astimezone().isoformat()
        guard.security_events(started,exe,output/'security-before.json');reader=guard.GpuLoad()
        for phase in (28,29):
            assert not guard.player_activity(guard.processes())
            assert not (LAB/'Automation/stop-shipping-acceptance').exists()
            args=[str(exe),'-WayfarerPackageAudit','-WayfarerAuditId='+identifier,'-WayfarerAuditPhase='+str(phase),
                '-UserDir='+str(fixture/'UserData'),'-RenderOffScreen','-unattended','-nosplash','-nosound',
                '-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver','-windowed',
                '-ForceRes',f'-ResX={size*16//9}',f'-ResY={size}']
            previous=guard.kernel.SetErrorMode(0x8003)
            try:
                with (output/f'phase-{phase}.log').open('wb') as log:
                    proc=subprocess.Popen(args,cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                        creationflags=subprocess.CREATE_NO_WINDOW)
            finally:guard.kernel.SetErrorMode(previous)
            state.update(pid=proc.pid,phase=phase,state='running');record();print('flight',size,phase,proc.pid,flush=True)
            start=last=time.monotonic();busy=None
            while proc.poll() is None:
                assert not (LAB/'Automation/stop-shipping-acceptance').exists()
                assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and guard.windows(proc.pid)==0
                snap=guard.processes();guard.require_no_authorization(snap,output/f'authorization-{phase}.json',proc.pid)
                assert not guard.player_activity(snap,proc.pid),'Player active; defer'
                assert not guard.endpoints(proc.pid),'Unexpected network endpoint'
                now=time.monotonic()
                if now-last>=1:
                    row=reader.sample(proc.pid);observations.append(row);last=now
                    busy=(busy if busy is not None else now) if row['externalBusyPercent']>40 else None
                    assert busy is None or now-busy<15,'External GPU workload resumed'
                assert now-start<360,'Client timeout'
                time.sleep(.05)
            report=read(fixture/f'phase-{phase}.json');write(output/f'phase-{phase}.json',report)
            assert proc.returncode==0 and report['passed'],[c for c in report['checks'] if not c['pass']]
            assert report['actualPackagedClient'] and not report['personalSaveAccessed'] and not report['nativeWindow']
            state['phases'].append(phase);state.update(pid=None);record()
        guard.security_events(started,exe,output/'security-after.json')
        assert all(sha(root/r)==h for r,h in static['hashes'].items())
        state.update(passed=True,state='completed',visualReviewPending=True)
    except BaseException as e:
        state.update(state='stopped',error=str(e));raise
    finally:
        if proc and proc.poll() is None:proc.kill();proc.wait()
        if reader:reader.close()
        for p in fixture.glob('*.png'):shutil.copy2(p,output/p.name)
        sys.path.insert(0,str(TOOLS))
        from Workflow.media import collect_fixture
        state['duplicateScreenshotBytesRemoved']=collect_fixture(fixture,output,state['passed'])
        write(output/'observations.json',observations);state.update(pid=None);record()

if __name__=='__main__':main()
