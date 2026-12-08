"""Review fixed MAIN265 evidence; no author assets or player saves are opened."""
from pathlib import Path
import datetime,hashlib,json
LAB=Path(__file__).resolve().parents[1];OUT=LAB/'Automation/Evidence/Presentation265-20261031'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    run=sorted(p for p in OUT.glob('runtime-*') if (p/'status.json').exists())[-1]
    s=read(run/'status.json');assert s['state']=='completed' and s['passed'] and s['productionUnchanged'] and s['pid'] is None
    current=read(run/'production-after.json');assert current==read(run/'production-before.json')
    for rel,h in current.items():assert sha(LAB/rel)==h,rel
    old=read(LAB/'Automation/Evidence/Docking264-20261031/runtime-20261031-150406-d2eb3bda/production-after.json')
    delta=sorted(p for p in set(old)|set(current) if old.get(p)!=current.get(p))
    expected=['Private/WayfarerCabinPresentation.cpp','Private/WayfarerInterface226.cpp','Private/WayfarerInterface231.cpp','Public/WayfarerInterface226.h','Public/WayfarerInterface231.h']
    assert delta==['Plugins/WayfarerRuntime/Source/WayfarerRuntime/'+p for p in expected],delta
    for rel in expected:assert sha(OUT/'source-before'/Path(rel).name)==old['Plugins/WayfarerRuntime/Source/WayfarerRuntime/'+rel]
    # The benchmark's single-screen path must still be the original implementation,
    # not a synthetic slow substitute. Only delegation and the new optional branch differ.
    previous=(OUT/'source-before/WayfarerInterface226.cpp').read_text('utf-8-sig')
    now=(LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerInterface226.cpp').read_text('utf-8-sig')
    a=previous.split('FDevice Device(',1)[1].split('FString Semantic(',1)[0]
    b=now.split('static FDevice MakeDevice(',1)[1].split('FDevice Device(',1)[0]
    b=b.replace('const FString& Id,const WFRepairUI::FRepairPresentationSnapshot* Repair)','const FString& Id)').replace('if(Repair)WFUI231::Device(G,R,*Repair);else WFUI231::Device(G,R);','WFUI231::Device(G,R);')
    assert a.strip()==b.strip(),'Single-device compatibility body changed'
    previous=(OUT/'source-before/WayfarerInterface231.cpp').read_text('utf-8-sig')
    now=(LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerInterface231.cpp').read_text('utf-8-sig')
    a=previous.split(' const auto R=Read(G);auto P=R.Repair.Plan,E=R.Repair.Engineer,',1)[1].split('FString EventToast',1)[0]
    b=now.split(' auto P=Repair.Plan,E=Repair.Engineer,',1)[1].split('FString EventToast',1)[0]
    assert a==b,'Device decoration changed'
    native=read(run/'presentation265-native.json');assert native['passed'] and not native['mismatches'] and all(c['passed'] for c in native['checks'])
    assert all(b['ratio']<1 for b in native['benchmarks'])
    start=datetime.datetime.strptime(run.name.split('-')[1]+run.name.split('-')[2],'%Y%m%d%H%M%S').timestamp()
    names=['client-integration','stellar-client','route-preview','transport-chain','transit-presentation','farm-trade','mine-trade','engineer','engineer-runtime','repair230','interface225','interface226','interface231','flight233','encounter242','encounter252','flight-path255','flight-pilot256','surface-port','mining-port','transport-runtime']
    reports=[]
    for n in names:
        p=run/(n+'-verification.json');r=read(p);assert r['passed'] and p.stat().st_mtime>=start,n
        reports.append(dict(path=str(p.relative_to(LAB)),sha256=sha(p)))
    for p in run.glob('*-safety.json'):
        r=read(p);assert r['normalToken'] and r['windows']==r['endpoints']==0
    result=dict(task='MAIN265',passed=True,implemented=True,nativeCpuVerified=True,gpuVerified=False,installed=False,desktopVersion='MAIN259-r3',editorPlayModule='MAIN238',nativeEvidence=str(run.relative_to(LAB)),differentialFrames=native['differentialFrames'],screenComparisons=native['screenComparisons'],mismatches=native['mismatches'],benchmarks=native['benchmarks'],currentRunReports=reports,sourceDelta=delta,protectedProductionFiles=len(current),authorBlockers=[],unchanged=['all device fields and command conditions','screen refresh rates','temperature sampling','Slate layout and redraw policy','save format','gameplay','art assets','installed DLL and desktop'],limits=['CPU timings cover five device data projections, not total frame time, GPU cost or perceived frame pacing.','Single-frame sharing only; no persistent cache or delayed state updates.','Shipping visual/input acceptance of this source revision is pending while user games run.'],pendingGpu=['Same-source Shipping 1080p/720p device screens during crew repair, pause, takeover, failed save and retry.','Observe actual frame pacing together with pending MAIN263/264 approach checks.'])
    write(OUT/'review.json',result);print(json.dumps({k:result[k] for k in ('task','passed','differentialFrames','screenComparisons','gpuVerified','installed')},ensure_ascii=False))
if __name__=='__main__':main()
