"""Run the existing transit audit with the installed MAIN437 module, in the fixed CPU host."""
import datetime, os, shutil, sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/World279'))
import native as runner
read,write,sha=runner.read,runner.write,runner.sha

def main():
    host=runner.HOST;runner.idle(host)
    installation=read(LAB/'Automation/Evidence/Specialization437/editor-installation.json')
    installed=Path(installation['module']['path'])
    assert sha(installed)==installation['module']['sha256']
    assert (host/'processing268-marker.json').is_file()
    out=LAB/'Automation/Evidence/Quantum439/baseline437'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    out.mkdir(parents=True)
    module_dir=Path('Plugins/WayfarerRuntime/Binaries/Win64')
    candidates={host/module_dir/'UnrealEditor-WayfarerRuntime.dll':installed,
                host/module_dir/'UnrealEditor.modules':installed.parent/'UnrealEditor.modules',
                host/'SourceData/flight-unity-oracle.json':LAB/'SourceData/flight-unity-oracle.json',
                host/'SourceData/domain-unity-oracle.json':LAB/'SourceData/domain-unity-oracle.json'}
    old_module=read(host/module_dir/'UnrealEditor.modules');new_module=read(installed.parent/'UnrealEditor.modules')
    assert old_module['BuildId']==new_module['BuildId'], 'Engine module identity differs'
    names=['flight-core-verification','stellar-navigation-verification','stellar-transit-verification','navigation-guidance-verification','approach-feedback-verification']
    reports=[host/'Automation/Evidence'/(n+'.json') for n in names]
    saved={p:(p.read_bytes() if p.exists() else None) for p in [*candidates,*reports]}
    stamps={p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in saved if p.exists()}
    for i,(p,data) in enumerate(saved.items()):
        if data is not None:(out/('rollback-'+str(i)+p.suffix)).write_bytes(data)
    write(out/'identity.json',dict(task='MAIN439 baseline',module=str(installed),sha256=sha(installed),sourceReceipt=str(LAB/'Automation/Evidence/Specialization437/editor-installation.json'),unrealNullRHI=True))
    print(out,flush=True)
    try:
        for p,src in candidates.items():p.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(src,p)
        for p in reports:p.unlink(missing_ok=True)
        args=[str(runner.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(host/'HostProject.uproject'),'-run=WayfarerFlightAudit',*runner.FLAGS]
        code=runner.hidden(args,host,dict(os.environ,WAYFARER_COMMANDLET='1'),'published437-flight',out)
        assert code in (0,1), 'Baseline process failed before audit completion'
        for p in reports:
            assert p.is_file(), 'Baseline report missing: '+str(p)
            shutil.copy2(p,out/p.name)
        old=read(out/'stellar-transit-verification.json')
        first=LAB/'Automation/Evidence/Quantum439/native/20261110-210752-713985/legacy-transit.json'
        now=read(first)
        def checks(r):return [(x['name'],x.get('pass',x.get('passed',False))) for x in r['checks']]
        result=dict(passed=checks(old)==checks(now),baselineModuleSHA256=sha(installed),candidateReport=str(first),candidateSHA256=sha(first),baselineReportSHA256=sha(out/'stellar-transit-verification.json'),baselineFailures=[n for n,v in checks(old) if not v],candidateFailures=[n for n,v in checks(now) if not v],baselineChecks=len(checks(old)),candidateChecks=len(checks(now)),personalSaveAccessed=False,gpuRun=False)
        write(out/'comparison.json',result)
        assert result['passed'],result
        write(LAB/'Automation/Evidence/Quantum439/legacy-baseline.json',dict(folder=str(out),**result))
        print('Baseline and first candidate transit outcomes match.',flush=True)
    finally:
        for p,data in saved.items():
            if data is None:p.unlink(missing_ok=True)
            else:p.write_bytes(data);os.utime(p,ns=stamps[p])
            assert (p.read_bytes() if p.exists() else None)==data
        assert sha(installed)==installation['module']['sha256']
        write(out/'host-restored.json',dict(passed=True,files=len(saved),productionModuleUnchanged=True))

if __name__=='__main__':main()
