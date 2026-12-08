"""Reuse only the completed MAIN226 packaging host; retain immutable candidates/evidence."""
from pathlib import Path
import ctypes,json,hashlib,shutil,subprocess,os
LAB=Path(__file__).resolve().parents[1];E=LAB/'Automation/Evidence';OUT=E/'Interface226-20261029'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin()
    plan=read(E/'runtime-package-plan.json');host=Path(plan['host'])
    assert plan['task']=='MAIN226-interface-package' and host==Path(os.environ['TEMP'])/'WayfarerPackaging/20261029-164902-511a2708'
    assert plan['configuration']=='Shipping' and plan['isolatedCompiledOnly'] and len(plan['uiAssets'])==7
    revision=int(plan.get('packageRevision','main226-r0').split('-r')[-1])+1
    assert 1<=revision<=8
    prior=read(E/'runtime-package-verification.json');assert prior['passed'] and Path(prior['host'])==host
    for rel,digest in prior['fileHashes'].items():assert sha(Path(prior['candidate'])/rel)==digest
    completed=[read(p) for p in E.glob('PackageRuntime-*-status.json')]
    assert any(x.get('package')==str(host) and x.get('state')=='completed' and x.get('exitCode')==0 for x in completed)
    q=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',"Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    assert str(host).replace('\\','\\\\').lower() not in q.stdout.lower(),'Packaging host still active'
    runs=sorted((OUT).glob('*/status.json'),key=lambda p:p.stat().st_mtime,reverse=True)
    run=next(p for p in runs if read(p).get('state')=='completed' and read(p).get('passed'))
    status=read(run);assert status['task']=='MAIN226' and status['productionUnchanged'] and status['pid'] is None
    cpu=run.parent;build=read(cpu/'build-status.json');compiled=Path(build['package'])
    assert build['exitCode']==0 and build['state']=='completed'
    for name in ('interface225-verification','interface226-verification','client-integration-verification','engineer-runtime-verification'):assert read(cpu/(name+'.json'))['passed']
    for p in (LAB/'Plugins/WayfarerRuntime/Source').rglob('*'):
        if p.is_file():assert sha(p)==sha(compiled/p.relative_to(LAB)),p
    assert read(cpu/'ui-assets.json')==plan['uiAssets']
    for rel,digest in plan['uiAssets'].items():assert sha(host/rel)==sha(compiled/rel)==digest
    backup=OUT/('package-before-r'+str(revision));backup.mkdir()
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):
        shutil.copy2(E/name,backup/name)
    for name in ('uat-started.json','UATLogs/Log.txt'):
        src=host/name;dst=backup/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
    shutil.copytree(host/'Plugins/WayfarerRuntime/Source',backup/'Source')
    for name in ('Source','Binaries'):
        shutil.copytree(compiled/'Plugins/WayfarerRuntime'/name,host/'Plugins/WayfarerRuntime'/name,dirs_exist_ok=True)
    if (cpu/'sign-assets.json').exists():
        signs=read(cpu/'sign-assets.json');assert len(signs)==23 and read(OUT.parent/'Interface227-20261029/native-review.json')['passed']
        for rel,digest in signs.items():
            assert rel.startswith('Content/Wayfarer/Runtime/FreightArt132/Signs/SIGN_') and sha(compiled/rel)==digest
            dst=host/rel
            if dst.exists():
                before=backup/rel;before.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dst,before)
            dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(compiled/rel,dst)
        plan.update(signAssets=signs,interfaceViews=55)
    plan.update(packageRevision='main226-r'+str(revision),buildStatus=(cpu/'build-status.json').relative_to(LAB).as_posix())
    (E/'runtime-package-plan.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
    marker=host/'uat-started.json';assert marker.parent==host and sha(marker)==sha(backup/'uat-started.json');marker.unlink()
    print(json.dumps(dict(host=str(host),revision=plan['packageRevision'],cpu=str(cpu),previousCandidateUnchanged=True)))
if __name__=='__main__':main()
