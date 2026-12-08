"""Prepare the MAIN464 editor module; preserve the installed editor until GPU acceptance."""
import ctypes,os,shutil,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel464';OUT=E/'editor-r3'
sys.path.insert(0,str(LAB/'Tools'));sys.path.insert(0,str(LAB/'Tools/World279'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve,check_ubt_trace_access
import native as runner
def build():
    ordinary=read(E/'normal-r3/static.json');assert read(E/'normal-r3/plan.json')['hostRestored']
    assert read(E/'review.json')['nativeIncrementPassed']
    prior=E/'editor-r2/build-status.json';previous=read(prior);assert previous['exitCode']==0
    assert not (OUT/'build-status.json').exists(),'Reuse completed build'
    host=Path(previous['package']);runner.idle(host)
    source=Path('Plugins/WayfarerRuntime/Source');plugin=Path('Plugins/WayfarerRuntime/WayfarerRuntime.uplugin')
    current=ordinary['sourceHashes'];assert all(sha(LAB/source/n)==h for n,h in current.items())
    assert all(sha(host/source/n)==h for n,h in previous['sourceHashes'].items())
    assert set(previous['sourceHashes'])<=set(current)
    assert sha(host/plugin)==sha(LAB/plugin)==previous['pluginSHA256']
    changed={n for n,h in current.items() if previous['sourceHashes'].get(n)!=h}
    OUT.mkdir(parents=True,exist_ok=True);backup=OUT/'prior-464';backup.mkdir()
    live=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll';live_hash=sha(live)
    binaries={Path(n):h for n,h in previous['binaries'].items()};assert all(sha(host/n)==h for n,h in binaries.items())
    paths=[*(source/n for n in changed),*binaries];existed={n:(host/n).exists() for n in paths}
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    with reserve('build',timeout=60,three_action_compile=True):
        for n in paths:
            if existed[n]:(backup/n).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(host/n,backup/n)
        write(OUT/'host-restore-journal.json',dict(host=str(host),backup=str(backup),files={str(n):sha(host/n) if existed[n] else None for n in paths}))
        success=False
        try:
            for n in changed:shutil.copy2(LAB/source/n,host/source/n)
            engine=runner.base.ENGINE
            args=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
                'UnrealEditor','Win64','Development','-Project='+str(host/'HostProject.uproject'),'-Plugin='+str(host/plugin),
                '-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=3','-log='+str(OUT/'ubt.log')]
            makefile=host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
            assert makefile.is_file() and makefile.resolve().is_relative_to(host.resolve()) and not makefile.is_symlink()
            shutil.copy2(makefile,OUT/'prior-Makefile.bin');makefile.unlink()
            code=runner.hidden(args,host,dict(os.environ,DOTNET_CLI_TELEMETRY_OPTOUT='1'),'compile',OUT)
            assert code==0 and sha(live)==live_hash
            assert all(sha(host/source/n)==h for n,h in current.items())
            assert read(host/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor.modules')['BuildId']==read(engine/'Binaries/Win64/UnrealEditor.modules')['BuildId']
            write(OUT/'build-status.json',dict(task='BuildRuntime',state='completed',exitCode=0,package=str(host),sourceHashes=current,
                sourceScope='Same source as built ordinary MAIN464, no native harness overrides; GPU acceptance still required before installation',pluginSHA256=sha(LAB/plugin),
                binaries={str(n):sha(host/n) for n in binaries},ordinaryClientSHA256=read(E/'normal-r3/plan.json')['normalExecutableSHA'],
                priorBuild=str(prior),priorFiles=str(backup),noWindow=True,nullGraphics=True,installed=False,personalSaveAccessed=False));success=True
        finally:
            if not success:
                if (OUT/'prior-Makefile.bin').is_file():shutil.copy2(OUT/'prior-Makefile.bin',host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin')
                for n in paths:
                    if existed[n]:shutil.copy2(backup/n,host/n)
                    elif (host/n).exists():
                        assert (host/n).resolve().is_relative_to(host.resolve());(host/n).unlink()
    write(OUT/'installation-plan.json',dict(task='MAIN464',buildStatus=str(OUT/'build-status.json'),sourceHashes=current,
        requiredReleaseAcceptance=str(E/'normal-r3/acceptance-verified.json'),personalSaveAccessed=False,assetsChanged=True))
    print('MAIN464 editor module prepared; installed editor448 unchanged, publication awaits ordinary-client GPU acceptance.')
if __name__=='__main__':build()
