"""MAIN177 fixed 65-convex native test; no map, asset installation or GPU."""
from pathlib import Path
import ctypes,datetime,json,os,shutil,subprocess,sys,tempfile,uuid,importlib.util
LAB=Path(__file__).resolve().parents[1]
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
PACK=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006C-qinghe/staging-near'
def module(name,file):
    s=importlib.util.spec_from_file_location(name,LAB/'Tools'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
    assert sys.platform=='win32' and not ctypes.windll.shell32.IsUserAnAdmin()
    assert os.environ.get('WAYFARER_QINGHE_FIXED')=='MAIN177'
    ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    cache=Path(os.environ['LOCALAPPDATA'])/'UnrealBuildTool'
    try:
        list(cache.iterdir());probe=cache/('wayfarer177q-access-'+uuid.uuid4().hex+'.tmp')
        with probe.open('x') as f:f.write('cache preflight')
        probe.unlink()
    except PermissionError:print('Compiler cache unavailable; no .NET process started.',flush=True);return 10
    h=module('hashes','Verify-StellarCollision.py');integration=module('baseline','Verify-HavenIntegration.py')
    receipt=h.verify_package(PACK);manifest=h.read(PACK/'manifest.json');assert manifest['deliveryId']=='ART-GP-006C-qinghe-near-r1'
    assert h.sha(PACK/'manifest.json')=='6b3bb16ab0f0aba4c08185c27b49a94bfccee255ed3961e3a2752f77ffde70d3'
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(tempfile.gettempdir())/'WayfarerQingheQA'/stamp;evidence=LAB/'Automation/Evidence/MarkerPatch-20261026'/('qinghe-'+stamp)
    assert str(host).isascii() and not host.exists();host.mkdir(parents=True);evidence.mkdir(parents=True);(host/'Input').mkdir()
    status=dict(task='MAIN177-Qinghe',host=str(host),gpu=False,normalToken=True,personalSaveAccessed=False,installed=False)
    def state(**kw):status.update(kw);h.write(evidence/'status.json',status)
    state(state='preparing');print(json.dumps(status),flush=True);before=integration.snapshot();h.write(evidence/'production-before.json',before)
    try:
        hulls=[{k:p[k] for k in ('id','pointsSiteM','hullFaces')} for p in h.read(PACK/'data/collision_proposals.json') if p['shape']=='convex'];assert len(hulls)==65
        h.write(host/'Input/fixture.json',dict(scope='MAIN177-qinghe-65-convex-only',hulls=hulls));h.write(evidence/'package-integrity.json',receipt)
        plugin=host/'Plugins/WayfarerCollisionQA';shutil.copytree(LAB/'Tools/CollisionQA',plugin)
        project=host/'HostProject.uproject';h.write(project,dict(FileVersion=3,Plugins=[dict(Name='WayfarerCollisionQA',Enabled=True)]+[dict(Name=n,Enabled=False) for n in ('UdpMessaging','TcpMessaging','TraceUtilities')]))
        env=os.environ.copy()
        for key in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(key,None)
        env.update(WAYFARER_COMMANDLET='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
        def run(args,name,timeout):
            state(state=name,command=args)
            with (host/(name+'.stdout.log')).open('wb') as f:
                proc=subprocess.Popen(args,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False);state(pid=proc.pid)
                try:code=proc.wait(timeout=timeout)
                except BaseException:proc.kill();proc.wait();raise
            shutil.copy2(host/(name+'.stdout.log'),evidence/(name+'.stdout.log'));return code
        build=[str(ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+str(project),'-Plugin='+str(plugin/'WayfarerCollisionQA.uplugin'),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=8','-log='+str(host/'build.log')]
        code=run(build,'build',600);assert code==0,f'build exit {code}'
        command=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-run=WayfarerCollisionQA','-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(host/'native.log')]
        code=run(command,'native',360);p=host/'qinghe-native-collision.json'
        if p.exists():shutil.copy2(p,evidence/p.name)
        assert code==0,f'native exit {code}'
        assert h.read(p)['passed'];state(state='completed',passed=True,exitCode=0);return 0
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:
        after=integration.snapshot();h.write(evidence/'production-after.json',after);state(productionUnchanged=before==after)
        assert before==after,'Concurrent changes detected; do not revert user work'
if __name__=='__main__':sys.exit(main())
