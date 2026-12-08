"""Immutable arrival-fix candidate, reusing the ended MAIN271 isolated host."""
import argparse, ctypes, importlib.util, shutil, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
TOOLS=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('shipping271',TOOLS/'World271/shipping.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
base=prior.base
LAB=prior.LAB;E=prior.E;HOST=prior.HOST;SOURCE=prior.SOURCE
read=prior.read;write=prior.write;sha=prior.sha;guard=prior.guard
OUT=E/'Arrival272-20261031/shipping'
CPU=E/'Arrival272-20261031/runtime-20261031-201756-8b06139f'
INPUT=Path(__file__).with_name('StationRuntime.inl')

def production():
    protected=read(CPU/'production-after.json')
    assert all(sha(LAB/p)==h for p,h in protected.items()),'Protected production changed'
    return protected

def prepare():
    assert not (OUT/'plan.json').exists(),'Never overwrite an existing candidate identity'
    assert HOST.resolve().parent==base.TEMP.resolve()
    old=read(prior.OUT/'plan.json');assert old==read(HOST/'world271-shipping-marker.json')
    assert read(prior.OUT/'visual-review.json')['verified']
    for size in (1080,720):
        s=read(prior.OUT/f'shipping-{size}.json');assert s['passed'] and s['pid'] is None
    cpu=read(CPU/'status.json');assert cpu['passed'] and cpu['productionUnchanged'] and cpu['pid'] is None
    source={p.relative_to(LAB/SOURCE).as_posix():sha(p) for p in (LAB/SOURCE).rglob('*') if p.is_file()}
    changed={p for p in source if source[p]!=old['sourceHashes'].get(p)}
    assert changed=={'WayfarerRuntime/Private/WayfarerGameplayStellar.cpp','WayfarerRuntime/Private/WayfarerTransitPresentationAudit.cpp'},changed
    assert source.keys()==old['sourceHashes'].keys()
    query="Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object -ExpandProperty CommandLine"
    active=subprocess.run(['powershell','-NoProfile','-Command',query],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert str(HOST).lower() not in active.stdout.decode(errors='replace').lower(),'Host occupied'
    OUT.mkdir(parents=True,exist_ok=True);write(OUT/'production-before.json',production())
    backup=OUT/'host-before';backup.mkdir()
    shutil.copytree(HOST/SOURCE,backup/'Source')
    for p in HOST.glob('*log'):shutil.copy2(p,backup/p.name)
    shutil.copy2(HOST/'world271-shipping-marker.json',backup/'world271-shipping-marker.json')
    shutil.copytree(LAB/SOURCE,HOST/SOURCE,dirs_exist_ok=True)
    private=HOST/SOURCE/'WayfarerRuntime/Private'
    (private/'WayfarerPackageAudit.cpp').write_text(prior.audit_source(),'utf-8')
    base.checked_copy(INPUT,private/INPUT.name,sha(INPUT))
    candidate=LAB/'Builds'/('Arrival272-test-'+HOST.name)
    assert not candidate.exists()
    plan=dict(old,task='MAIN272',candidate=str(candidate),cpuEvidence=str(CPU),sourceHashes=source,
              auditHash=sha(private/'WayfarerPackageAudit.cpp'),fixtureHash=sha(INPUT),
              reusedStationEvidence=str(prior.OUT/'visual-review.json'))
    write(HOST/'world272-shipping-marker.json',plan);write(OUT/'plan.json',plan)
    print('Prepared isolated arrival-fix candidate',candidate,flush=True)

def paths():
    p=read(OUT/'plan.json');assert p==read(HOST/'world272-shipping-marker.json')
    assert p['host']==str(HOST) and p['testOnly'] and not p['desktopEligible']
    candidate=Path(p['candidate']);assert candidate==LAB/'Builds'/('Arrival272-test-'+HOST.name)
    private=HOST/SOURCE/'WayfarerRuntime/Private'
    assert sha(INPUT)==p['fixtureHash']==sha(private/INPUT.name)
    assert sha(private/'WayfarerPackageAudit.cpp')==p['auditHash']
    for rel,h in p['sourceHashes'].items():
        assert sha(LAB/SOURCE/rel)==h
        if rel!='WayfarerRuntime/Private/WayfarerPackageAudit.cpp':assert sha(HOST/SOURCE/rel)==h
    assert sha(HOST/'Content/World271Fixture/runtime-manifest.json')==p['manifestHash']
    assert all(sha(HOST/r)==h for r,h in p['contactHashes'].items())
    return HOST,candidate

def build():
    base.OUT=OUT;base.paths=paths;base.build()
    contacts=list((HOST/'Saved/Cooked/Windows/WayfarerCandidate/Content/World271/Contacts').glob('*.uasset'))
    assert len(contacts)==232
    d=read(OUT/'static.json');d.update(cookedContacts=232,sameCpuSource=True);write(OUT/'static.json',d)
    write(OUT/'production-after.json',production())

if __name__=='__main__':
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','build']);a=p.parse_args()
    {'prepare':prepare,'build':build}[a.action]()
