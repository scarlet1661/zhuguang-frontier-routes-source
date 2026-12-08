"""User-requested bounded 10 FPS coexistence trial; no global gate changes.

Resource measurements are not a measurement of the player's frame times.
Keep trial images separate from ordinary acceptance until explicitly reviewed.
"""
import ctypes,datetime,json,os,shutil,statistics,subprocess,sys,tempfile,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Detail513/performance';O=L/'Automation/Evidence/Detail513/normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha,EXE,sources
sys.path.insert(0,str(L/'Tools/Playable273'))
import verify
G=verify.guard
ALLOWED_GAME={4708:'yuanshen.exe'}
EXPECTED='b4f9d39ac6d0f7d8d7f0666e2a9e3f198289c3a78f7b2dcbffd09683da9d79ac'

def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    result=E/'probe720';assert not result.exists(),'Preserve completed or aborted trial'
    static=read(O/'static.json');plan=read(O/'plan.json');root=Path(static['root']).resolve()
    assert root==(L/'Builds/Wayfarer-Playable-513/Windows').resolve() and sha(Path(static['exe']))==plan['normalExecutableSHA']==EXPECTED
    assert not static['testOnly'] and plan['hostRestored']
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in static['sourceHashes'].items()}==sources()
    assert G.normal_token(G.kernel.GetCurrentProcess())
    games=G.player_activity(G.processes());assert games and all(ALLOWED_GAME.get(x['pid'])==x['name'] for x in games)
    result.mkdir(parents=True)
    reader=G.GpuLoad();samples=[];proc=None
    state=dict(task='MAIN513-coexistence-probe',sha256=EXPECTED,configuredFPS=10,height=720,maxDurationSeconds=90,
        userRequestedAssessment=True,ordinaryClient=True,globalGateChanged=False,personalSaveAccessed=False,
        osInput=False,nativeWindows=0,playerFrameTimesMeasured=False,passed=False,completed=False,pid=None,
        observedGames=games,startedAt=datetime.datetime.now().astimezone().isoformat())
    try:
        baseline=[]
        for _ in range(8):time.sleep(.5);baseline.append(reader.sample())
        state['baselineGPU']=baseline
        assert max(x['totalBusyPercent'] for x in baseline)<70,'Insufficient current headroom for bounded trial'
        with tempfile.TemporaryDirectory(prefix='Detail513-coexist-',dir=L/'Builds') as tmp:
            clone=Path(tmp).resolve();assert clone.parent==(L/'Builds').resolve() and clone.name.startswith('Detail513-coexist-') and not clone.is_symlink()
            for name,digest in static['hashes'].items():
                rel=Path(name);assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','playerdata','userdata'} & {p.lower() for p in rel.parts}
                if len(rel.parts)==1:continue
                a,b=root/rel,clone/rel;assert sha(a)==digest;b.parent.mkdir(parents=True,exist_ok=True)
                if rel==EXE:shutil.copy2(a,b)
                else:os.link(a,b)
            ident=uuid.uuid4().hex;fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
            config=fixture/'UserData/Saved/Config/Windows';config.mkdir(parents=True)
            (config/'Engine.ini').write_text('[SystemSettings]\nt.MaxFPS=10\n','utf8')
            (config/'GameUserSettings.ini').write_text('[/Script/Engine.GameUserSettings]\nVersion=5\nFrameRateLimit=10.0\n','utf8')
            seed=L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json';shutil.copy2(seed,fixture/'crew-seed.json')
            args=[str(clone/EXE),'-WayfarerPackageAudit','-WayfarerAuditId='+ident,'-WayfarerAuditPhase=108','-WayfarerDetail513',
                '-UserDir='+str(fixture/'UserData'),'-RenderOffScreen','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen',
                '-NoCrashDialog','-NoEpicPortal','-notraceserver','-windowed','-ForceRes','-ResX=1280','-ResY=720']
            state['fixture']=str(fixture);state['seedSHA256']=sha(seed)
            try:
                with (result/'client.log').open('wb') as log:
                    proc=subprocess.Popen(args,cwd=clone,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
                    state['pid']=proc.pid;write(result/'status.json',state);start=last=time.monotonic();over=None
                    while proc.poll() is None:
                        assert not (L/'Automation/stop-shipping-acceptance').exists(),'Stop requested'
                        assert G.normal_token(G.W.HANDLE(int(proc._handle))) and G.windows(proc.pid)==0,'Unexpected token/window'
                        ps=G.processes();G.require_no_authorization(ps,result/'authorization.json',proc.pid)
                        assert all(ALLOWED_GAME.get(x['pid'])==x['name'] for x in G.player_activity(ps,proc.pid)),'Another player game started'
                        assert not G.endpoints(proc.pid),'Unexpected endpoint'
                        now=time.monotonic()
                        if now-last>=.5:
                            value=dict(reader.sample(proc.pid),seconds=round(now-start,3));samples.append(value);last=now
                            over=(now if over is None else over) if value['totalBusyPercent']>85 else None
                            assert over is None or now-over<1.5,'GPU over85% for1.5s: stop our client'
                        assert now-start<90,'90-second trial budget reached'
                        time.sleep(.1)
                    state['durationSeconds']=round(time.monotonic()-start,2);state['exitCode']=proc.returncode
                report=read(fixture/'phase-108.json');write(result/'phase-108.json',report)
                assert proc.returncode==0 and report['passed'] and report['actualPackagedClient'] and not report['nativeWindow'] and not report['personalSaveAccessed']
                m=report['presentationMetrics'];assert m['normalEntry'] and m['meshesRestored'] and m['cargoRestored'] and len(m['samples'])==6
                state.update(completed=True,passed=True)
            finally:
                if proc is not None and proc.poll() is None:proc.terminate();proc.wait(timeout=20)
                state['pid']=None
                for p in fixture.iterdir():
                    if p.is_file() and p.suffix in ('.png','.json'):shutil.copy2(p,result/p.name)
                write(result/'originals.json',{p.name:sha(p) for p in result.glob('*.png')})
    except Exception as ex:
        state['stoppedReason']=str(ex)
    finally:
        reader.close();write(result/'gpu.json',samples)
        for key in ('totalBusyPercent','ownedBusyPercent','externalBusyPercent'):
            v=sorted(x[key] for x in samples)
            if v:state[key]=dict(mean=round(statistics.mean(v),2),p95=v[min(len(v)-1,int(len(v)*.95))],maximum=max(v))
        state['playerStillRunning']=G.player_activity(G.processes());write(result/'status.json',state)
    print(json.dumps({k:v for k,v in state.items() if k not in ('baselineGPU','fixture')},ensure_ascii=False))

if __name__=='__main__':main()
