"""Fixed MAIN177 single-marker delta QA, no live assets or gameplay writes."""
from pathlib import Path
import ctypes, datetime, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, uuid
LAB=Path(__file__).resolve().parents[1]
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
SOURCE=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006-main175-marker-slot/staging'
BASE=LAB/'Staging/Haven175/20261026-170329-b5f2a75a'
OUT=LAB/'Automation/Evidence/MarkerPatch-20261026'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
    assert sys.platform=='win32' and not ctypes.windll.shell32.IsUserAnAdmin()
    assert os.environ.get('WAYFARER_MARKER_FIXED')=='MAIN177'
    ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    cache=Path(os.environ['LOCALAPPDATA'])/'UnrealBuildTool'
    try:
        list(cache.iterdir());probe=cache/('wayfarer177-access-'+uuid.uuid4().hex+'.tmp')
        with probe.open('x',encoding='utf-8') as f:f.write('MAIN177 cache access probe')
        probe.unlink()
    except PermissionError:
        print('Compiler cache unavailable in this execution sandbox; no .NET process started.',flush=True);return 10
    if '--preflight-only' in sys.argv:print('Cache access passed; no child process started.');return 0
    previous=module('integration176',LAB/'Tools/Verify-HavenIntegration.py')
    integrity=module('stellarqa',LAB/'Tools/Verify-StellarCollision.py')
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(tempfile.gettempdir())/'WayfarerMarkerQA'/stamp;evidence=OUT/stamp
    assert str(host).isascii() and not host.exists()
    host.mkdir(parents=True);evidence.mkdir(parents=True);(host/'Input').mkdir()
    status=dict(task='MAIN177',host=str(host),evidence=str(evidence),gpu=False,normalToken=True,personalSaveAccessed=False,desktopChanged=False)
    def state(**kw):status.update(kw);write(evidence/'status.json',status)
    state(state='preparing');print(json.dumps(status),flush=True)
    before=previous.snapshot();write(evidence/'production-before.json',before)
    receipt=read(BASE/'candidate.json');basehash={r:sha(BASE/r) for r in receipt['assets']}
    try:
        write(evidence/'source-integrity.json',integrity.verify_package(SOURCE));m=read(SOURCE/'manifest.json');p=m['parts'][0]
        assert len(m['parts'])==1 and p['id']=='SM_AGP006_Haven_Berth07Marker'
        assert m['interface']['sha256']==sha(LAB/'SourceData/StellarEnvironment168/berth07-material-interface-v1.json')
        assert basehash==receipt['assets'] and len(basehash)==67
        fbx=SOURCE/p['fbxFile'];assert sha(fbx)==p['fbxSha256']=='8be02625f350619f645d7e2960519608c535ef6e47429c2ea8d5fb4280f4048a'
        shutil.copy2(fbx,host/'Input'/fbx.name)
        plan=dict(scope='MAIN177-marker-only',name=fbx.stem,file=fbx.name,sha256=sha(fbx))
        write(host/'Input/marker-plan.json',plan);write(evidence/'plan.json',plan)
        # Only old marker, its separate contact and its material dependencies.
        rels=['Content/Wayfarer/Runtime/Haven175/'+r for r in (
            'Meshes/SM_AGP006_Haven_Berth07Marker_LOD0.uasset',
            'Collision/SM_AGP006_Haven_Berth07Marker_Contact.uasset',
            'Materials/MI_AGP006_Berth07Green.uasset')]
        originals={}
        for rel in rels:
            dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(BASE/rel,dst);originals[rel]=sha(dst)
        parent=LAB/'Content/Wayfarer/Materials/M_PBR.uasset';assert sha(parent)==receipt['parentSha256']
        dst=host/parent.relative_to(LAB);dst.parent.mkdir(parents=True);shutil.copy2(parent,dst);originals[dst.relative_to(host).as_posix()]=sha(dst)
        plugin=host/'Plugins/WayfarerCollisionQA';shutil.copytree(LAB/'Tools/CollisionQA',plugin)
        project=host/'HostProject.uproject';write(project,dict(FileVersion=3,Plugins=[dict(Name='WayfarerCollisionQA',Enabled=True)]+[dict(Name=n,Enabled=False) for n in ('UdpMessaging','TcpMessaging','TraceUtilities')]))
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
        command=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-run=WayfarerMarkerQA','-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
        for name,extra in [('import',[]),('reload',['-Reload'])]:
            code=run(command+extra+['-abslog='+str(host/(name+'.log'))],name,360)
            report=host/('marker-'+name+'.json')
            if report.exists():shutil.copy2(report,evidence/report.name)
            assert code==0,f'{name} exit {code}'
            assert read(report)['passed']
            assert all(sha(host/r)==h for r,h in originals.items()),'copied original dependency changed'
        assets={p.relative_to(host).as_posix():sha(p) for p in (host/'Content/Wayfarer/Runtime/Haven177').rglob('*.uasset')};assert len(assets)==3
        stage=LAB/'Staging/Haven177'/stamp;assert not stage.exists();stage.mkdir(parents=True)
        shutil.copytree(host/'Content/Wayfarer/Runtime/Haven177',stage/'Content/Wayfarer/Runtime/Haven177')
        write(stage/'candidate.json',dict(task='MAIN177',state='CPU-delta-only-not-installed',assets=assets,sourceEvidence=str(evidence),
            requiredBase=str(BASE),baseReceiptSha256=sha(BASE/'candidate.json'),sourceFbxSha256=sha(fbx),parentSha256=sha(parent),
            replacesOnly='render reference SM_AGP006_Haven_Berth07Marker_LOD0; original separate Contact remains',
            priorFullGameEvidence='HavenIntegration-20261026/20261026-174446-838ad377',gpuVerified=False))
        state(state='completed',passed=True,exitCode=0,retainedCandidate=str(stage),candidateAssets=3,unchangedDependencies=originals)
        return 0
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:
        after=previous.snapshot();write(evidence/'production-after.json',after)
        unchanged=before==after and all(sha(BASE/r)==h for r,h in basehash.items());state(productionAndBaseUnchanged=unchanged)
        assert unchanged,'Concurrent original changes detected; do not revert other work'
if __name__=='__main__':sys.exit(main())
