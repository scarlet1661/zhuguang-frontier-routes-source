"""Only new panel/controller checks; MAIN445 gameplay/serialization evidence is reused by SHA."""
import ctypes,datetime,os,shutil,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Manufacturing446'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/World279'),str(HERE)]
import native as runner
from overlay import build as overlay
from Session370.capture import read,write,sha,sources
from Workflow.resource_budget import reserve,check_ubt_trace_access
from Workflow.plan import create

def main():
    global E
    supplement='--supplement447' in sys.argv
    if supplement:E=LAB/'Automation/Evidence/Manufacturing447'
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host);src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=LAB/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp';harness=host/src/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    base=read(LAB/'Automation/Evidence/Manufacturing445/native-current.json');assert base['passed'] and base['hostRestored']
    hashes=sources();assert hashes==base['productionSourceHashes']
    candidate=overlay();manifest=read(HERE/'candidate/manifest.json')
    reuse=Path(sys.argv[sys.argv.index('--reuse-panel')+1]).resolve() if '--reuse-panel' in sys.argv else None
    if reuse:
        assert reuse.is_relative_to((E/'native').resolve()) and read(reuse/'panel.json')['passed'] and read(reuse/'host-restored.json')['passed']
        previous={x['path']:x['candidateSHA256'] for x in read(reuse/'overlay.json')['changes']}
        allowed={'Public/WayfarerModelPreview.h','Private/WayfarerModelPreview.cpp','Private/WayfarerClientHUD.cpp','Private/WayfarerWorkbench298.inl','Private/WayfarerManufacturing446.inl'}
        assert all(row['path'] in allowed or row['candidateSHA256']==previous[row['path']] for row in manifest['changes'])
    for row in base['overlay']['changes']:
        assert sha(HERE/'candidate'/row['path'])==row['candidateSHA256'],'Accepted gameplay overlay changed'
    out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    write(out/'production-source-hashes.json',hashes);write(out/'overlay.json',manifest)
    if reuse:write(out/'reused-panel.json',dict(path=str(reuse/'panel.json'),sha256=sha(reuse/'panel.json'),scope='Controller, ledger and gameplay unchanged; only preview lifetime/layout changes compiled.'))
    scope=('P2 engineering supplement: reuse accepted MAIN445 rules and MAIN446 controller; export five missing real panel states and before/after ledger summaries. Compile dynamic arrivals text and detail-column 512x384 layout. No repeated flight/migration/retry tests and no visual acceptance claimed.' if supplement else
        'New transient manufacturing controller and compiled Slate bridge: cancel/refused-write retry/stale context/read-only/unload/away/ready/ownership/history. Reuse MAIN445 unchanged core, save migration and full navigation. Preview render and Slate mouse/keyboard wait for real model and GPU; no personal saves.')
    write(E/'test-plan.json',create([p.relative_to(LAB).as_posix() for p in HERE.rglob('*') if p.is_file()],task='MAIN447' if supplement else 'MAIN446',test_only=True,impacts=('ui','visual','transaction'),scope_review=scope))
    head=template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy',1)[0]
    head=head.replace('#include "WayfarerProcessing.h"','#include "WayfarerProcessing.h"\n#include "WayfarerManufacturing.h"\n#include "WayfarerManufacturingPanel.h"\n#include "WayfarerShipProfile.h"\n#include "WayfarerUILayout.h"')
    head=head.replace('{"task","MAIN268"}','{"task","MAIN446"}').replace('processing268-native.json','manufacturing446-native.json')
    head=head.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)','FPlatformMisc::GetEnvironmentVariable(TEXT("WF446_FIXTURE"))')
    head=head.replace('G->StellarEnabled=true;','G->StellarEnabled=true;G->Session.SmoothFlightCandidate=true;G->Session.RapidQuantumCandidate=true;').replace('if(J==400){','if(false){')
    fragment=LAB/'Tools/Manufacturing447/native.inl' if supplement else HERE/'native.inl'
    if supplement:head=head.replace('MAIN446','MAIN447')
    code=(head+fragment.read_text('utf8')+'\n}\n').encode('utf8');(out/'harness.cpp').write_bytes(code)
    before_fit=read(LAB/'Automation/Evidence/Specialization437/native-current.json');seed=Path(before_fit['journeyFolder'])/'before-fit.json'
    ready=Path(base['journeyFolder'])/'ready.json';assert read(seed)['flight']['dock']=='haven' and read(ready)['state_schema']==18
    write(out/'reused-evidence.json',dict(native445=dict(path=str(LAB/'Automation/Evidence/Manufacturing445/native-current.json'),sha256=sha(LAB/'Automation/Evidence/Manufacturing445/native-current.json')),seeds=[dict(path=str(p),sha256=sha(p),personalSave=False) for p in (seed,ready)]))
    report=host/'Automation/Evidence/manufacturing446-native.json';assert not report.exists()
    root=host/'Automation/Verification'/('save_manufacturing446_'+uuid.uuid4().hex)
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF446_FIXTURE=str(root),WF446_OUT=str(out),WF446_SEED=str(seed),WF446_READY=str(ready),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject')
    command=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    backup=out/'host-rollback';backup.mkdir();print(out,flush=True)
    with reserve('build',timeout=60,three_action_compile=True):
        changes={};times={}
        for p in (LAB/src).rglob('*'):
            if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
            q=host/src/p.relative_to(LAB/src)
            if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        for name,data in candidate.items():
            p=HERE/'candidate'/name;q=host/src/name;changes[q]=data
            # Stable accepted gameplay inputs reuse the prior object's timestamps.
            prior=LAB/'Tools/Manufacturing445/candidate'/name
            if prior.exists() and prior.read_bytes()==data:p=prior
            times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        changes[harness]=code
        before={p:p.read_bytes() if p.exists() else None for p in changes};stamps={p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
        # Disk journal exists before any host mutation; a killed orchestration process can recover exactly.
        journal=[]
        for number,(p,data) in enumerate(before.items()):
            name=f'source-before/{number:04d}.bin' if data is not None else None
            if name:
                b=out/name;b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(data)
            journal.append(dict(path=str(p),backup=name,sha256=sha(out/name) if name else None,timestamps=stamps.get(p)))
        write(out/'restore-journal.json',dict(host=str(host),source=journal))
        binaries=[p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()];assert len(binaries)>=3
        for p in binaries:shutil.copy2(p,backup/p.name)
        makefile=host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
        try:
            for p,data in changes.items():
                p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
                if p in times:os.utime(p,ns=times[p])
            if makefile.is_file():
                assert makefile.resolve().is_relative_to(host.resolve()) and not makefile.is_symlink()
                shutil.copy2(makefile,out/'prior-Makefile.bin');makefile.unlink()
            if runner.hidden(command,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            if not reuse:
                result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,'panel',out)
                assert report.is_file(),'Native report missing'
                shutil.copy2(report,out/'panel.json');report.unlink();r=read(out/'panel.json')
                assert result==0 and r['passed'],[x for x in r['checks'] if not x['passed']]
        finally:
            for p,data in before.items():
                if data is None:p.unlink(missing_ok=True)
                else:p.write_bytes(data);os.utime(p,ns=stamps[p])
            for p in binaries:
                for attempt in range(20):
                    try:shutil.copy2(backup/p.name,p);break
                    except OSError:
                        if attempt==19:raise
                        time.sleep(.5)
                assert sha(p)==sha(backup/p.name)
            if (out/'prior-Makefile.bin').is_file():shutil.copy2(out/'prior-Makefile.bin',makefile)
            write(out/'host-restored.json',dict(passed=True,binaries={str(p):sha(p) for p in binaries},changedPaths=len(changes)))
    assert hashes==sources()
    write(E/'native-current.json',dict(passed=True,folder=str(out),panelFolder=str(reuse or out),productionSourceHashes=hashes,overlay=manifest,hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False,realWidgetInputVerified=False))
    print('Missing panel states and actual ledger summaries captured; detail layout compiled; real preview awaits client.' if supplement else 'New manufacturing controller verified; accepted gameplay unchanged; real preview awaits model/GPU.',flush=True)
if __name__=='__main__':main()
