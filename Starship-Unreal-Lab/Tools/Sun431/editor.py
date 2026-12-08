"""Incrementally rebuild the ordinary MAIN429 editor host, keeping a source/binary rollback."""
import ctypes,os,shutil,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Sun431';OUT=E/'editor'
sys.path.insert(0,str(LAB/'Tools'));sys.path.insert(0,str(LAB/'Tools/World279'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve,check_ubt_trace_access
import native as runner

def build():
    normal=read(E/'normal/static.json');released=read(E/'normal/plan.json')
    assert normal['version']==431 and not released['testOnly'] and released['hostRestored']
    previous=read(LAB/'Automation/Evidence/Outer429/editor/build-status.json')
    assert previous['exitCode']==0 and previous['installedModuleUnchanged']
    assert not (OUT/'build-status.json').exists(),'Keep completed build; do not repeat'
    host=Path(previous['package']);runner.idle(host)
    source=Path('Plugins/WayfarerRuntime/Source');plugin=Path('Plugins/WayfarerRuntime/WayfarerRuntime.uplugin')
    assert all(sha(LAB/source/n)==h for n,h in normal['sourceHashes'].items())
    assert all(sha(host/source/n)==h for n,h in previous['sourceHashes'].items())
    assert sha(host/plugin)==sha(LAB/plugin)==previous['pluginSHA256']
    changes={n for n,h in normal['sourceHashes'].items() if previous['sourceHashes'].get(n)!=h}
    assert changes=={'WayfarerRuntime/Private/WayfarerFlightVisuals.cpp','WayfarerRuntime/Public/WayfarerFlightVisuals.h'}
    OUT.mkdir(parents=True,exist_ok=True);backup=OUT/'prior-429';backup.mkdir()
    live=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll';before=sha(live)
    binaries={Path(n):h for n,h in previous['binaries'].items()}
    for n,h in binaries.items():assert sha(host/n)==h
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    engine=runner.base.ENGINE
    with reserve('build',timeout=60,three_action_compile=True):
        for n in [*(source/x for x in changes),*binaries]:
            (backup/n).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(host/n,backup/n)
        success=False
        try:
            for n in changes:shutil.copy2(LAB/source/n,host/source/n)
            args=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
                'UnrealEditor','Win64','Development','-Project='+str(host/'HostProject.uproject'),'-Plugin='+str(host/plugin),
                '-NoHotReload','-NoUBA','-NoXGE','-MaxParallelActions=3','-log='+str(OUT/'ubt.log')]
            code=runner.hidden(args,host,dict(os.environ,DOTNET_CLI_TELEMETRY_OPTOUT='1'),'compile',OUT)
            assert code==0,'Keep failed build log'
            assert sha(live)==before and all(sha(host/source/n)==h for n,h in normal['sourceHashes'].items())
            modules=read(host/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor.modules')
            assert modules['BuildId']==read(engine/'Binaries/Win64/UnrealEditor.modules')['BuildId']
            write(OUT/'build-status.json',dict(task='BuildRuntime',state='completed',exitCode=0,package=str(host),
                sourceHashes=normal['sourceHashes'],sourceScope='Ordinary current runtime; no audit harness overrides',
                noWindow=True,nullGraphics=True,installed=False,installedModuleUnchanged=True,personalSaveAccessed=False,
                pluginSHA256=sha(LAB/plugin),ordinaryClientSHA256=released['normalExecutableSHA'],
                binaries={str(n):sha(host/n) for n in binaries},priorBuild=str(LAB/'Automation/Evidence/Outer429/editor/build-status.json'),priorFiles=str(backup)))
            success=True
        finally:
            if not success:
                for n in [*(source/x for x in changes),*binaries]:shutil.copy2(backup/n,host/n)
    p=read(LAB/'Automation/Evidence/Outer429/editor/installation-plan.json')
    assert sha(Path(p['config']['target']))==p['config']['beforeSHA256']
    p.update(task='MAIN431',buildStatus=str(OUT/'build-status.json'),sourceHashes=normal['sourceHashes'],
        requiredReleaseAcceptance=str(E/'normal/acceptance-verified.json'),installed=False)
    write(OUT/'installation-plan.json',p)
    write(LAB/'Automation/Evidence/Outer429/editor/superseded.json',dict(supersededBy='MAIN431',ordinaryCacheHost=str(host),priorFiles=str(backup),installed=False))
    print('Ordinary MAIN431 editor module ready; installed MAIN425 untouched.')

if __name__=='__main__':build()
