"""Fixed MAIN271 isolated Shipping build; no production installation or launch."""
import sys,importlib.util,shutil,subprocess,ctypes,argparse
from pathlib import Path
sys.dont_write_bytecode=True
TOOLS=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('world270_build',TOOLS/'World270/verify.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
LAB=base.LAB;E=base.E;read=base.read;write=base.write;sha=base.sha;guard=base.guard
OUT=E/'Stations271-20261031/shipping'
CPU=E/'Stations271-20261031/runtime-20261031-193351-8210f86a'
HOST=base.TEMP/'20261031-182805-0c5b8b53'
INPUT=Path(__file__).with_name('StationRuntime.inl')
SOURCE=base.SOURCE

def production():
    expected=read(CPU/'production-after.json')
    assert all(sha(LAB/p)==h for p,h in expected.items()),'Protected production changed'
    return expected

def audit_source():
    t=(LAB/SOURCE/'WayfarerRuntime/Private/WayfarerPackageAudit.cpp').read_text('utf-8-sig')
    once=base.replace_once
    t=once(t,'#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "WayfarerNearStations.h"')
    t=once(t,'#include "WayfarerRepair232.inl"','#include "WayfarerRepair232.inl"\n#include "StationRuntime.inl"')
    t=once(t,'Phase!=28&&Phase!=29)','Phase!=28&&Phase!=29&&Phase!=33&&Phase!=34)')
    t=once(t,'Phase==26||Phase==28){','Phase==26||Phase==28||Phase==33){')
    return once(t,'    if(Phase==28||Phase==29){if(auto Result=WFPackageFlightVisual',
        '    if(Phase==33||Phase==34){if(auto Result=StationRuntime271(R)){PresentationMetrics=Result;Finish(R);}return;}\n'
        '    if(Phase==28||Phase==29){if(auto Result=WFPackageFlightVisual')

def prepare():
    assert not (OUT/'plan.json').exists(),'Already prepared; preserve candidate identity'
    assert HOST.resolve().parent==base.TEMP.resolve()
    old=read(E/'StationViews270-20261031/plan.json');assert old==read(HOST/'world270-marker.json')
    review=read(E/'StationViews270-20261031/review.json')
    assert review['result'].startswith('accepted-isolated-shipping') and review['actualPlayerViewport']
    assert len(review['verified'])==2
    for row in review['verified']:
        for key in ('freightAndReopen','lodAndGlass'):
            verified=read(Path(row[key])/'status.json');assert verified['passed'] and verified['pid'] is None
    state=read(CPU/'status.json');assert state['passed'] and state['productionUnchanged'] and state['pid'] is None
    query="Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object -ExpandProperty CommandLine"
    active=subprocess.run(['powershell','-NoProfile','-Command',query],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert str(HOST).lower() not in active.stdout.decode(errors='replace').lower(),'Host occupied'
    OUT.mkdir(parents=True,exist_ok=True);write(OUT/'production-before.json',production())
    backup=OUT/'host-before';backup.mkdir()
    shutil.copytree(HOST/SOURCE,backup/'Source')
    shutil.copytree(HOST/'Config',backup/'Config')
    for p in HOST.glob('*log'):shutil.copy2(p,backup/p.name)
    for name in ('world270-marker.json','WayfarerCandidate.uproject'):shutil.copy2(HOST/name,backup/name)
    shutil.copytree(LAB/SOURCE,HOST/SOURCE,dirs_exist_ok=True)
    private=HOST/SOURCE/'WayfarerRuntime/Private'
    (private/'WayfarerPackageAudit.cpp').write_text(audit_source(),'utf-8')
    base.checked_copy(INPUT,private/INPUT.name,sha(INPUT))
    assets=read(CPU/'contact-assets.json');assert len(assets)==232
    for rel,h in assets.items():
        assert rel.startswith('Content/World271/Contacts/') and '..' not in Path(rel).parts
        base.checked_copy(Path(state['host'])/rel,HOST/rel,h)
    for rel,h in read(CPU/'copied-ready-assets.json').items():assert sha(HOST/rel)==h
    base.checked_copy(CPU/'runtime-manifest.json',HOST/'Content/World271Fixture/runtime-manifest.json',sha(CPU/'runtime-manifest.json'))
    config=HOST/'Config/DefaultGame.ini'
    with config.open('a',encoding='utf-8') as f:
        f.write('\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World271")\n+DirectoriesToAlwaysStageAsUFS=(Path="World271Fixture")\n')
    candidate=LAB/'Builds'/('Station271-test-'+HOST.name)
    assert not candidate.exists(),'Never overwrite candidate'
    plan=dict(task='MAIN271',host=str(HOST),candidate=str(candidate),testOnly=True,desktopEligible=False,
        fixtureHash=sha(INPUT),auditHash=sha(private/'WayfarerPackageAudit.cpp'),cpuEvidence=str(CPU),
        manifestHash=sha(CPU/'runtime-manifest.json'),sourceHashes={p.relative_to(LAB/SOURCE).as_posix():sha(p) for p in (LAB/SOURCE).rglob('*') if p.is_file()},
        contactHashes=assets)
    write(HOST/'world271-shipping-marker.json',plan);write(OUT/'plan.json',plan)
    print('Prepared fixed isolated host',HOST,flush=True)

def paths():
    p=read(OUT/'plan.json');assert p==read(HOST/'world271-shipping-marker.json')
    assert p['host']==str(HOST) and p['testOnly'] and not p['desktopEligible']
    c=Path(p['candidate']);assert c==LAB/'Builds'/('Station271-test-'+HOST.name)
    private=HOST/SOURCE/'WayfarerRuntime/Private'
    assert sha(INPUT)==p['fixtureHash']==sha(private/INPUT.name)
    assert sha(private/'WayfarerPackageAudit.cpp')==p['auditHash']
    for rel,h in p['sourceHashes'].items():
        assert sha(LAB/SOURCE/rel)==h
        if rel!='WayfarerRuntime/Private/WayfarerPackageAudit.cpp':assert sha(HOST/SOURCE/rel)==h
    assert sha(HOST/'Content/World271Fixture/runtime-manifest.json')==p['manifestHash']
    assert all(sha(HOST/r)==h for r,h in p['contactHashes'].items())
    return HOST,c

def build():
    base.OUT=OUT;base.paths=paths
    base.build()
    contacts=list((HOST/'Saved/Cooked/Windows/WayfarerCandidate/Content/World271/Contacts').glob('*.uasset'))
    assert len(contacts)==232,len(contacts)
    d=read(OUT/'static.json');d['cookedContacts']=232;d['sameCpuSource']=True;write(OUT/'static.json',d)
    write(OUT/'production-after.json',production())

if __name__=='__main__':
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','build']);a=p.parse_args()
    {'prepare':prepare,'build':build}[a.action]()
