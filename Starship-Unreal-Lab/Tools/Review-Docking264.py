"""Collate fresh native/regression evidence without changing any author package."""
from pathlib import Path
import datetime,hashlib,json
LAB=Path(__file__).resolve().parents[1];OUT=LAB/'Automation/Evidence/Docking264-20261031'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    run=sorted(p for p in OUT.glob('runtime-*') if (p/'status.json').exists())[-1]
    s=read(run/'status.json');assert s['state']=='completed' and s['passed'] and s['productionUnchanged'] and s['pid'] is None
    current=read(run/'production-after.json');assert current==read(run/'production-before.json')
    for rel,h in current.items():assert sha(LAB/rel)==h,rel
    old=read(LAB/'Automation/Evidence/Camera263-20261031/runtime-20261031-143504-c864e81e/production-after.json')
    delta=[p for p in set(old)|set(current) if old.get(p)!=current.get(p)]
    assert delta==['Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerFlight.cpp'],delta
    native=read(run/'docking264-native.json');assert native['passed'] and all(x['passed'] for x in native['checks'])
    start=datetime.datetime.strptime(run.name.split('-')[1]+run.name.split('-')[2],'%Y%m%d%H%M%S').timestamp()
    names=['client-integration','stellar-client','route-preview','transport-chain','transit-presentation','farm-trade','mine-trade','engineer','engineer-runtime','repair230','interface225','interface226','flight233','encounter242','encounter252','flight-path255','flight-pilot256','surface-port','mining-port','transport-runtime']
    reports=[]
    for n in names:
        p=run/(n+'-verification.json');r=read(p);assert r['passed'] and p.stat().st_mtime>=start,n
        reports.append(dict(path=str(p.relative_to(LAB)),sha256=sha(p)))
    for p in run.glob('*-safety.json'):
        r=read(p);assert r['normalToken'] and r['windows']==r['endpoints']==0
    kit=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p0'
    frozen=read(LAB/'Automation/Evidence/World262-20261031/package-after.json')
    assert {p.relative_to(kit).as_posix():sha(p) for p in kit.rglob('*') if p.is_file()}==frozen
    result=dict(task='MAIN264',passed=True,implemented=True,nativeCpuVerified=True,gpuVerified=False,installed=False,desktopVersion='MAIN259-r3',editorPlayModule='MAIN238',nativeEvidence=str(run.relative_to(LAB)),nativeChecks=len(native['checks']),routes=native['routes'],currentRunReports=reports,sourceDelta=delta,protectedProductionFiles=len(current),authorP0FrozenUnchanged=True,authorBlockers=[],limits=[native['limits'],'Station-owned blockers were used. ConfigureSurfaceHull still ignores existing external actors; WORLD02 P1 must have explicit reviewed collision ownership/context admission before installation.','No GPU/framebuffer/client-input acceptance; existing gameplay DLL and desktop untouched.'],pendingGpu=['Same-source Shipping local approach / obstacle stop / C resume at meadow and relay, 1080p and 720p.','Final landing and boarding/cargo linkage with actual P1 geometry after complete delivery.'])
    write(OUT/'review.json',result)
    write(LAB/'Docs/ArtContracts/docking-clearance-main264.json',dict(task='MAIN264',status='source fixed; native CPU verified; not installed',receipt=str((OUT/'review.json').relative_to(LAB)),semantics=['Final docking checks exact proposed position and orientation before assignment or saving.','Blocked docking retains pose, clears Cruise/Docking and speed, emits existing collision_local; C resumes after obstacle removal.','Boarding mechanism not stowed holds alignment until stowed.','Outside the legacy 55m mouth, an off-axis/non-level capture first aligns toward the same-side 90m staging point, then enters; derived from pose without a new saved phase.','Alignment speed reports actual translation, including zero while rotating in place.','Surface final zero attitude is inside the checked sweep.','Save failure retains existing undocked/paused policy.'],unchanged=['save schema','navigation commands','ship/station collision geometry','author geometry and budgets','installed DLL','desktop'],authorAction='Continue MAIN262 WORLD02 P1; no repack requested. MAIN263 frame evidence predates this arrival alignment change; use it as historical reference only, do not redo all author renders.',collisionAdmission='New P1 collision must be explicitly owned/registered and follow active context; arbitrary external actors must not be assumed covered by the existing hull query.',pendingGpu=result['pendingGpu']))
    print(json.dumps({k:result[k] for k in ('task','passed','nativeChecks','protectedProductionFiles','gpuVerified','installed')},ensure_ascii=False))
if __name__=='__main__':main()
