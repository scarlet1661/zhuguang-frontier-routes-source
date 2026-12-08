"""Fixed MAIN237 packaging reuse; retain prior Shipping candidate and source."""
from pathlib import Path
import ctypes,os,json,hashlib,shutil,subprocess
L=Path(__file__).resolve().parents[1];E=L/'Automation/Evidence';O=E/'FlightVisuals237-20261030'
read=lambda p:json.loads(p.read_text('utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin()
    plan=read(E/'runtime-package-plan.json');host=Path(plan['host'])
    assert plan['task'] in ('MAIN233-flight-package','MAIN237-flight-visual-package') and host==Path(os.environ['TEMP'])/'WayfarerPackaging/20261029-164902-511a2708'
    revision=int(plan['packageRevision'].split('-r')[-1])+1 if plan['task']=='MAIN237-flight-visual-package' else 1
    assert 1<=revision<=8
    prior=read(E/'runtime-package-verification.json');assert prior['passed']
    for rel,digest in prior['fileHashes'].items():assert sha(Path(prior['candidate'])/rel)==digest
    q=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',"Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    assert str(host).replace('\\','\\\\').lower() not in q.stdout.lower()
    runs=sorted(O.glob('runtime-*/status.json'),key=lambda p:p.stat().st_mtime,reverse=True)
    run=next(p for p in runs if read(p).get('state')=='completed' and read(p).get('passed'))
    status=read(run);assert status['productionUnchanged'] and status['pid'] is None and status['task']=='MAIN237'
    cpu=run.parent;compiled=Path(status['host']);build=read(cpu/'build-status.json');assert build['exitCode']==0
    for n in ('flight-visual237','flight-space235','flight233','client-integration','interface231','repair230'):assert read(cpu/(n+'-verification.json'))['passed']
    for p in (L/'Plugins/WayfarerRuntime/Source').rglob('*'):
        if p.is_file():assert sha(p)==sha(compiled/p.relative_to(L)),p
    backup=O/('package-before-r'+str(revision));backup.mkdir()
    for n in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(E/n,backup/n)
    for n in ('uat-started.json','UATLogs/Log.txt','Config/DefaultGame.ini'):
        if (host/n).exists():d=backup/n;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(host/n,d)
    shutil.copytree(host/'Plugins/WayfarerRuntime/Source',backup/'Source')
    for n in ('Source','Binaries'):shutil.copytree(compiled/'Plugins/WayfarerRuntime'/n,host/'Plugins/WayfarerRuntime'/n,dirs_exist_ok=True)
    mr=read(O/'materials-run.json');native=Path(mr['host']);me=Path(mr['evidence']);assert read(me/'material-reload-result.json')['passed'] and read(me/'status.json')['productionUnchanged']
    assets=read(me/'assets.json');oldassets=read(cpu/'flight-assets.json');assert len(assets)==30 and assets.keys()==oldassets.keys()
    assert all(h==oldassets[rel] for rel,h in assets.items() if '/Materials/' not in rel)
    (backup/'material-update-scope.json').write_text(json.dumps({r:dict(before=oldassets[r],after=h) for r,h in assets.items() if h!=oldassets[r]},indent=2),encoding='utf-8')
    for rel,h in assets.items():
        assert rel.startswith('Content/Flight237/') and sha(native/rel)==h
        dest=host/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(native/rel,dest)
    cfg=host/'Config/DefaultGame.ini';txt=cfg.read_text('utf-8-sig')
    if '+DirectoriesToAlwaysCook=(Path="/Game/Flight237")' not in txt:txt=txt.replace('[WayfarerLighting]','+DirectoriesToAlwaysCook=(Path="/Game/Flight237")\n[WayfarerLighting]')
    if '[WayfarerFlightVisuals]' not in txt:txt+='\n[WayfarerFlightVisuals]\nEnabled=True\nQuality=2\n'
    cfg.write_text(txt,encoding='utf-8')
    plan.update(task='MAIN237-flight-visual-package',packageRevision='main237-r'+str(revision),buildStatus=(cpu/'build-status.json').relative_to(L).as_posix(),flightAssets=assets,flightConfigSha256=sha(cfg),testOnly=True,desktopEligible=False,flightViews=[18,20])
    (E/'runtime-package-plan.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
    marker=host/'uat-started.json'
    if marker.exists():assert sha(marker)==sha(backup/'uat-started.json');marker.unlink()
    print(json.dumps(dict(host=str(host),revision=plan['packageRevision'],cpu=str(cpu))))
if __name__=='__main__':main()
