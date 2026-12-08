"""Build the normal MAIN474 editor module, leaving installed MAIN464 unchanged."""
import ctypes
import os
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Cold474';OUT=E/'editor'
sys.path.insert(0,str(L/'Tools'));sys.path.insert(0,str(L/'Tools/World279'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve,check_ubt_trace_access
import native as runner

def build():
    ordinary=read(E/'normal/static.json');release=read(E/'normal/plan.json')
    assert ordinary['passed'] and ordinary['version']==474 and not ordinary['testOnly']
    assert release['hostRestored'] and not release['testOnly']
    assert sha(Path(ordinary['exe']))==release['normalExecutableSHA']
    assert read(E/'normal/cpu.json')['passed']
    prior=L/'Automation/Evidence/Vessel464/editor-r3/build-status.json'
    previous=read(prior);assert previous['exitCode']==0
    assert not (OUT/'build-status.json').exists(),'Reuse the completed module'
    host=Path(previous['package']);runner.idle(host)
    source=Path('Plugins/WayfarerRuntime/Source');plugin=Path('Plugins/WayfarerRuntime/WayfarerRuntime.uplugin')
    current=ordinary['sourceHashes']
    assert all(sha(L/source/n)==h for n,h in current.items())
    assert all(sha(host/source/n)==h for n,h in previous['sourceHashes'].items())
    assert set(previous['sourceHashes'])<=set(current)
    assert sha(host/plugin)==sha(L/plugin)==previous['pluginSHA256']
    changed={n for n,h in current.items() if previous['sourceHashes'].get(n)!=h}
    # Bound this build to the same 20 product + 2 audit source changes as Shipping.
    integrated=read(E/'source-integration.json')['files']
    assert changed=={x['path'].removeprefix('Plugins/WayfarerRuntime/Source/') for x in integrated
                     if x['path'].startswith('Plugins/WayfarerRuntime/Source/')}
    OUT.mkdir(parents=True,exist_ok=True);backup=OUT/'prior-464';backup.mkdir()
    live=L/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll';live_hash=sha(live)
    binaries={Path(n):h for n,h in previous['binaries'].items()}
    assert all(sha(host/n)==h for n,h in binaries.items())
    paths=[*(source/n for n in changed),*binaries]
    existed={n:(host/n).exists() for n in paths}
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    check_ubt_trace_access(['UnrealBuildTool.dll'])
    with reserve('build',timeout=60,three_action_compile=True):
        for n in paths:
            if existed[n]:
                (backup/n).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(host/n,backup/n)
        write(OUT/'host-restore-journal.json',dict(host=str(host),backup=str(backup),files={str(n):sha(host/n) if existed[n] else None for n in paths}))
        success=False
        makefile=host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
        try:
            for n in changed:shutil.copy2(L/source/n,host/source/n)
            engine=runner.base.ENGINE
            args=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),
                str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development',
                '-Project='+str(host/'HostProject.uproject'),'-Plugin='+str(host/plugin),
                '-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=3','-log='+str(OUT/'ubt.log')]
            assert makefile.is_file() and makefile.resolve().is_relative_to(host.resolve()) and not makefile.is_symlink()
            shutil.copy2(makefile,OUT/'prior-Makefile.bin');makefile.unlink()
            code=runner.hidden(args,host,dict(os.environ,DOTNET_CLI_TELEMETRY_OPTOUT='1'),'compile',OUT)
            assert code==0 and sha(live)==live_hash
            assert all(sha(host/source/n)==h for n,h in current.items())
            assert read(host/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor.modules')['BuildId']==read(engine/'Binaries/Win64/UnrealEditor.modules')['BuildId']
            write(OUT/'build-status.json',dict(task='BuildRuntime',state='completed',exitCode=0,
                package=str(host),sourceHashes=current,pluginSHA256=sha(L/plugin),
                binaries={str(n):sha(host/n) for n in binaries},ordinaryClientSHA256=release['normalExecutableSHA'],
                sourceScope='Exact normal MAIN474 sources, no P10 overlay or native harness; GPU gate required before installation.',
                priorBuild=str(prior),priorFiles=str(backup),noWindow=True,nullGraphics=True,installed=False,
                personalSaveAccessed=False,changedSourceCount=len(changed),installedModuleUnchangedSHA256=live_hash))
            success=True
        finally:
            if not success:
                if (OUT/'prior-Makefile.bin').is_file():shutil.copy2(OUT/'prior-Makefile.bin',makefile)
                for n in paths:
                    if existed[n]:shutil.copy2(backup/n,host/n)
                    elif (host/n).exists():
                        assert (host/n).resolve().is_relative_to(host.resolve());(host/n).unlink()
    write(OUT/'installation-plan.json',dict(task='MAIN474',buildStatus=str(OUT/'build-status.json'),
        sourceHashes=current,requiredReleaseAcceptance=str(E/'normal/acceptance-verified.json'),
        personalSaveAccessed=False,assetsChanged=False,
        afterInstallation='Run fixed NullRHI VerifyPlayEntry, then record source/module and ordinary-client identity.'))
    print('Normal MAIN474 editor module prepared; installed MAIN464 preserved. GPU acceptance still pending.')

if __name__=='__main__':build()
