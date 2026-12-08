"""Run the mixed voyage and world-space reference checks when the GPU is in use."""
import datetime,os,shutil,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
from probe import ship,seed
runner=ship.package.native
def main():
    H=runner.HOST;L=ship.LAB;out=ship.E/'Flight291-20261101'/'native'/datetime.datetime.now().strftime('%H%M%S')
    out.mkdir(parents=True)
    runner.idle(H);assert (H/'processing268-marker.json').is_file()
    module=H/ship.SOURCE; key='WayfarerRuntime/Private/WayfarerProcessing268AuditCommandlet.cpp'
    harness=module/key
    assert ship.sha(harness)==ship.sha(L/'Tools/Processing268'/harness.name)
    ready=ship.read(ship.E/'Flight291-20261101/shipping/ready.json')
    changed={module/k:(L/ship.SOURCE/k).read_bytes() for k,h in ready['sourceChanges'].items() if ship.sha(L/ship.SOURCE/k)==h}
    assert len(changed)==len(ready['sourceChanges'])
    src=harness.read_text('utf-8-sig')
    src=src[:src.index('    Check(TEXT("new and static legacy')]+Path(__file__).with_name('commission.inl').read_text('utf-8')+'\n}\n'
    src=src.replace('#include "WayfarerProcessing.h"', '#include "WayfarerProcessing.h"\n#include "WayfarerFlightVisuals.h"').replace('auto Finish=[&]', 'auto Stats=Make();auto Finish=[&]').replace('{"task","MAIN268"}','{"task","MAIN291"},{"metrics",Stats}').replace('processing268-native.json','flight291-native.json').replace('save_processing268_','save_flight291_')
    changed[harness]=src.encode()
    report=H/'Automation/Evidence/flight291-native.json'
    assert not report.exists()
    binary=H/'Plugins/WayfarerRuntime/Binaries/Win64'
    files=[p for p in [*binary.glob('UnrealEditor*'),H/'Binaries/Win64/UnrealEditor.target'] if p.is_file()]
    assert len(files)>=3
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WAYFARER_291_SEED=str(seed()),DOTNET_CLI_TELEMETRY_OPTOUT='1')
    engine=ship.base.ENGINE;project=str(H/'HostProject.uproject')
    build=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    orig={p:p.read_bytes() for p in changed}
    with tempfile.TemporaryDirectory(prefix='flight291-cpu-') as tmp:
        for p in files:shutil.copy2(p,Path(tmp)/p.name)
        try:
            sys.path.insert(0,str(L/'Tools'));from Workflow.resource_budget import reserve
            with reserve('build',timeout=30,three_action_compile=True):
                for p,b in changed.items():p.write_bytes(b)
                assert runner.hidden(build,H,env,'compile',out)==0,out
            rc=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],H,env,'native',out)
            if report.exists():shutil.copy2(report,out/report.name);report.unlink()
            r=ship.read(out/report.name);assert not rc and r['passed'],[i for i in r['checks'] if not i['passed']]
        finally:
            for p,b in orig.items():p.write_bytes(b);assert p.read_bytes()==b
            for p in files:shutil.copy2(Path(tmp)/p.name,p);assert ship.sha(p)==ship.sha(Path(tmp)/p.name)
    ship.write(out.parent/'accepted.json',dict(task='MAIN291',passed=True,cpuOnly=True,metrics=r['metrics'],reopens=r['reopens'],evidence=str(out),hostRestored=True))
if __name__=='__main__':main()
