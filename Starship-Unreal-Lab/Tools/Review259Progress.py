"""Retain completed current-candidate UI evidence, without accepting an aborted phase."""
import datetime, shutil
from Release259 import LAB,E,OUT,read,write,sha,check,retained_ui,retained_presentation

check()
run,status,fixture=retained_ui()
phase5=read(run/'phase-5.json');phase6=read(run/'phase-6.json')
images=phase5['presentationMetrics']['businessImages']
assert len(images)==12 and all(c['pass'] for c in phase5['checks']+phase6['checks'])
dest=OUT/'ui-r2-720p';dest.mkdir(exist_ok=True)
files={}
for i,row in enumerate(images):
    name=f'business-5-{i}.png';assert row['file']==name
    icons=row['icons']
    assert icons['passed'] and icons['assetCount']==17 and icons['missingMode']==(i>=9)
    if i>=9:assert icons['visibleImages']==0
    source=fixture/name;assert source.is_file() and source.stat().st_size>1024
    target=dest/name
    if target.exists():assert sha(target)==sha(source)
    else:shutil.copy2(source,target)
    files[name]=sha(source)
samples=read(run/'gpu-load.json')['samples']
peaks={str(i):max(s['externalBusyPercent'] for s in samples if s['phase']==i) for i in (5,6,7)}
complete,complete_status=retained_presentation()
fixture1080=__import__('pathlib').Path(complete_status['fixture'])
dest1080=OUT/'ui-r2-1080p';dest1080.mkdir(exist_ok=True)
files1080={}
for i in range(12):
    name=f'business-9-{i}.png';source=fixture1080/name;target=dest1080/name
    if target.exists():assert sha(target)==sha(source)
    else:shutil.copy2(source,target)
    files1080[name]=sha(source)
write(OUT/'ui-r2-review.json',dict(task='MAIN259',at=datetime.datetime.now().astimezone().isoformat(),
    candidate=status['candidate'],executableSha256=status['executableSha256'],run=str(run),
    retainedPhases=[5,6],checks=sum(len(r['checks']) for r in (phase5,phase6)),
    completedPhasesPassed=True,sourceImages=files,externalGpuPeakByPhase=peaks,
    visualReview=dict(reviewed=list(files)+list(files1080),resolutions=[[1280,720],[1920,1080]],
        findings=['Supply labels now remain horizontal within chips',
                  'Trade rules popover is legible and separate from trade controls',
                  'Ledger, contracts and upgrade quote readable; long contents scroll',
                  'Missing-icon fixture retains captions and quote controls'],
        limitations=['No human input verification']),
    completeUIRun=str(complete),sourceImages1080=files1080,
    interruptedPhase7Accepted=False,releasePassed=False,desktopChanged=False,personalSaveAccessed=False))
print('r2 UI5-9 retained; 24 real 720p/1080p images copied; interrupted phase7 excluded')
