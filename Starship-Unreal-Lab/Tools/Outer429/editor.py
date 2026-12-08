"""Build an ordinary editor module without replacing the loaded or installed module."""
import ctypes,datetime,os,shutil,sys,uuid
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]; E=LAB/'Automation/Evidence/Outer429'; OUT=E/'editor'
sys.dont_write_bytecode=True
sys.path.insert(0,str(LAB/'Tools'));sys.path.insert(0,str(LAB/'Tools/World279'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve,check_ubt_trace_access
import native as runner

def build():
    OUT.mkdir(parents=True,exist_ok=True)
    assert not (OUT/'build-status.json').exists(),'Keep prior build evidence; inspect before retry'
    normal=read(E/'normal/static.json'); release=read(E/'normal/plan.json')
    assert release['hostRestored'] and not release['testOnly'] and normal['version']==429
    src=Path('Plugins/WayfarerRuntime/Source'); plugin=Path('Plugins/WayfarerRuntime/WayfarerRuntime.uplugin')
    assert all(sha(LAB/src/p)==h for p,h in normal['sourceHashes'].items())
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp
    assert not host.exists() and str(host).isascii()
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    live=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll';before=sha(live)
    with reserve('build',timeout=60,three_action_compile=True):
        (host/plugin.parent).mkdir(parents=True)
        shutil.copytree(LAB/src,host/src);shutil.copy2(LAB/plugin,host/plugin)
        project=host/'HostProject.uproject'
        write(project,dict(FileVersion=3,Plugins=[dict(Name='WayfarerRuntime',Enabled=True)]))
        assert all(sha(host/src/p)==h for p,h in normal['sourceHashes'].items())
        engine=runner.base.ENGINE
        args=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),
            str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development',
            '-Project='+str(project),'-Plugin='+str(host/plugin),'-NoHotReload','-NoUBA','-NoXGE',
            '-MaxParallelActions=3','-log='+str(OUT/'ubt.log')]
        env=dict(os.environ,DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
        code=runner.hidden(args,host,env,'compile',OUT)
        status=dict(task='BuildRuntime',state='completed',exitCode=code,package=str(host),
            noWindow=True,nullGraphics=True,sourceHashes=normal['sourceHashes'],
            sourceScope='Unmodified ordinary runtime, no audit-harness source override',
            ordinaryClientSHA256=release['normalExecutableSHA'],pluginSHA256=sha(LAB/plugin),
            installed=False,personalSaveAccessed=False)
        write(OUT/'build-status.json',status)
        assert sha(live)==before,'Installed editor module changed during isolated build'
        assert code==0,'Editor compilation failed; retain logs'
        modules=read(host/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor.modules')
        assert modules['BuildId']==read(engine/'Binaries/Win64/UnrealEditor.modules')['BuildId']
        status['binaries']={str(p.relative_to(host)):sha(p) for p in (host/'Plugins/WayfarerRuntime/Binaries/Win64').iterdir() if p.is_file()}
        status['installedModuleUnchanged']=True;write(OUT/'build-status.json',status)
    prepare()
    print('Ordinary editor module built; installation remains gated on MAIN429 Shipping visual acceptance.')

def prepare():
    status=read(OUT/'build-status.json');assert status['exitCode']==0 and status['state']=='completed'
    assets=read(E/'build-inputs.json'); assert assets['passed']
    additions=[]
    for name,digest in assets['assets'].items():
        target=LAB/name; original=Path(assets['assetHost'])/name
        assert sha(original)==digest
        assert not target.exists() or sha(target)==digest,'Existing project asset differs: '+name
        additions.append(dict(source=str(original),target=str(target),sha256=digest,exists=target.exists()))
    manifest=LAB/'Content/World428/Data/assembly.json'
    assert not manifest.exists() or sha(manifest)==assets['manifestSHA256']
    additions.append(dict(source=assets['manifest'],target=str(manifest),sha256=assets['manifestSHA256'],exists=manifest.exists()))
    config=LAB/'Config/DefaultGame.ini';raw=config.read_bytes()
    assert b'OuterRegionArt=True' not in raw
    next_config=OUT/'DefaultGame-after.ini'
    next_config.write_bytes(raw+b'\n[WayfarerWorld]\nOuterRegionArt=True\n')
    write(OUT/'installation-plan.json',dict(task='MAIN429',ready=True,installed=False,
        buildStatus=str(OUT/'build-status.json'),sourceHashes=status['sourceHashes'],files=additions,
        config=dict(target=str(config),beforeSHA256=sha(config),after=str(next_config),afterSHA256=sha(next_config)),
        requiredReleaseAcceptance=str(E/'normal/acceptance-verified.json'),
        rollback='Only exact introduced assets/config and module; retain MAIN425 module/config backup. Never access player profiles.',
        next=['Require ordinary Shipping current-source visual acceptance','Require project editor closed',
            'Install exactly these assets and manifest with rollback','Install compiled module using existing installer',
            'Apply config and verify normal Play entry'],personalSaveAccessed=False))

if __name__=='__main__':{'build':build,'prepare':prepare}[sys.argv[1]]()
