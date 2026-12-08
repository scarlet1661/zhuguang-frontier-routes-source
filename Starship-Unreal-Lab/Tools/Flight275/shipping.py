"""MAIN275 same-source, normal-frame Shipping flight candidate; never installs."""
from pathlib import Path
import ctypes,importlib.util,shutil,subprocess,sys
sys.dont_write_bytecode=True
TOOLS=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('ship275base',TOOLS/'World271/shipping.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
base=prior.base;LAB=prior.LAB;E=prior.E;HOST=prior.HOST;SOURCE=prior.SOURCE
read=prior.read;write=prior.write;sha=prior.sha;guard=prior.guard
OUT=E/'Flight275-20261031/shipping';INPUT=Path(__file__).with_name('FlightRuntime.inl')
DEST=LAB/'Builds'/('Flight275-test-'+HOST.name)

def hashes(root):return {p.relative_to(root/SOURCE).as_posix():sha(p) for p in (root/SOURCE).rglob('*') if p.is_file()}
def prepare():
    assert not (OUT/'plan.json').exists() and not DEST.exists()
    r=read(E/'Flight275-20261031/run.json');assert r['passed'] and r['pid'] is None and r['productionUnchanged']
    before=read(Path(r['evidence'])/'production-before.json');assert all(sha(LAB/p)==h for p,h in before.items())
    old=read(E/'Playable273-20261031/review.json');assert old['playable'] and old['packaged']
    assert HOST.resolve().parent==base.TEMP.resolve() and shutil.disk_usage(HOST).free>15*1024**3
    q=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',"Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object -ExpandProperty CommandLine"],capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert str(HOST).lower() not in q.stdout.decode(errors='replace').lower(),'Host occupied'
    OUT.mkdir(parents=True);backup=OUT/'host-before'
    shutil.copytree(HOST/SOURCE,backup/'Source');shutil.copytree(HOST/'Config',backup/'Config')
    shutil.copytree(LAB/SOURCE,HOST/SOURCE,dirs_exist_ok=True)
    private=HOST/SOURCE/'WayfarerRuntime/Private';t=(private/'WayfarerPackageAudit.cpp').read_text('utf-8-sig')
    once=base.replace_once
    t=once(t,'#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "WayfarerSmoothFlight.h"')
    t=once(t,'#include "WayfarerRepair232.inl"','#include "WayfarerRepair232.inl"\n#include "FlightRuntime.inl"')
    t=once(t,'Phase!=28&&Phase!=29)','Phase!=28&&Phase!=29&&Phase!=35&&Phase!=36)')
    t=once(t,'Phase==26||Phase==28){','Phase==26||Phase==28||Phase==35){')
    t=once(t,'    if(Phase==28||Phase==29){if(auto Result=WFPackageFlightVisual','    if(Phase==35||Phase==36){if(auto Result=FlightRuntime275(R)){PresentationMetrics=Result;Finish(R);}return;}\n    if(Phase==28||Phase==29){if(auto Result=WFPackageFlightVisual')
    (private/'WayfarerPackageAudit.cpp').write_text(t,'utf-8');shutil.copy2(INPUT,private/INPUT.name)
    with (HOST/'Config/DefaultGame.ini').open('a',encoding='utf-8') as f:f.write('\n[WayfarerFlightExperience]\nContinuousRoutes=True\nChaseCamera=True\n')
    plan=dict(task='MAIN275',host=str(HOST),candidate=str(DEST),testOnly=True,desktopEligible=False,production=before,
              sourceHashes=hashes(LAB),hostHashes=hashes(HOST),fixtureHash=sha(INPUT),configHashes={p.name:sha(p) for p in (HOST/'Config').glob('*.ini')})
    write(OUT/'plan.json',plan);write(HOST/'flight275-shipping-marker.json',plan);print('Prepared',DEST,flush=True)
def paths():
    p=read(OUT/'plan.json');assert p==read(HOST/'flight275-shipping-marker.json')
    expected=Path(str(DEST)+(f"-r{p['revision']}" if p.get('revision',1)>1 else ''))
    assert p['candidate']==str(expected) and p['testOnly'] and not p['desktopEligible']
    assert hashes(LAB)==p['sourceHashes'] and hashes(HOST)==p['hostHashes']
    assert all(sha(LAB/n)==h for n,h in p['production'].items())
    assert all(sha(HOST/'Config'/n)==h for n,h in p['configHashes'].items())
    assert sha(INPUT)==p['fixtureHash']
    return HOST,expected
def refresh():
    p=read(OUT/'plan.json');assert p==read(HOST/'flight275-shipping-marker.json')
    assert hashes(LAB)==p['sourceHashes'] and hashes(HOST)==p['hostHashes']
    status=read(OUT/'shipping-1080.json');assert status['passed'] and status['pid'] is None
    assert all(sha(LAB/n)==h for n,h in p['production'].items())
    q=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',"Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object -ExpandProperty CommandLine"],capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    active=q.stdout.decode(errors='replace').lower();assert str(HOST).lower() not in active and p['candidate'].lower() not in active
    revision=p.get('revision',1);backup=OUT/('revision-'+str(revision));backup.mkdir()
    for name in ('plan.json','static.json','shipping-1080.json'):shutil.copy2(OUT/name,backup/name)
    private=HOST/SOURCE/'WayfarerRuntime/Private';shutil.copy2(private/INPUT.name,backup/INPUT.name)
    candidate=Path(str(DEST)+f'-r{revision+1}');assert not candidate.exists()
    shutil.copy2(INPUT,private/INPUT.name)
    p.update(revision=revision+1,candidate=str(candidate),fixtureHash=sha(INPUT),hostHashes=hashes(HOST))
    write(OUT/'plan.json',p);write(HOST/'flight275-shipping-marker.json',p)
    print('Prepared fixed capture timing revision',candidate,flush=True)
def build():
    paths();base.OUT=OUT;base.paths=paths;base.build();paths()
if __name__=='__main__':
    assert guard.normal_token(guard.kernel.GetCurrentProcess());ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert len(sys.argv)==2 and sys.argv[1] in ('prepare','build','refresh')
    {'prepare':prepare,'build':build,'refresh':refresh}[sys.argv[1]]()
