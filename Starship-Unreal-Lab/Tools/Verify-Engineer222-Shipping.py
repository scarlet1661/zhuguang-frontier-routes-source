"""MAIN222 fixed LOD repair and r3 test-only Shipping inspection. Never installs or publishes art."""
from pathlib import Path
import sys,os,ctypes,importlib,shutil,subprocess,uuid
import prepare_runtime_package
V=importlib.import_module('Verify-Engineer218')
L=V.L;E=L/'Automation/Evidence';O=E/'EngineerLOD222-20261029'
read=V.read;write=V.write;sha=V.sha
assert not ctypes.windll.shell32.IsUserAnAdmin()
ctypes.windll.kernel32.SetErrorMode(0x8003)
def production_guard():
    V.guard();assert V.V.snapshot()==read(O/'protected-before-package.json')
production_guard()
action=sys.argv[1:];assert action in (['prepare'],['authorize'],['restore-pointers'],['resume-pointers'],['camera-main222'],['retention-main222'])
native=read(V.O/'native-run.json');n=Path(native['host']);ev=Path(native['evidence'])
assert read(ev/'status.json')['passed'] and read(V.O/'skin-review.json')['passed']
if action==['prepare']:
    assert not (O/'plan.json').exists()
    # Fail before dotnet startup if sandbox/runtime cache access is unavailable.
    cache=Path(os.environ['LOCALAPPDATA'])/'UnrealBuildTool';probe=cache/('wayfarer222-'+uuid.uuid4().hex+'.tmp')
    probe.write_text('access probe');probe.unlink()
    before=O/'before-package';before.mkdir()
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):
        shutil.copy2(E/name,before/name)
    prepare_runtime_package.prepare('Shipping');plan=read(E/'runtime-package-plan.json');h=Path(plan['host'])
    assets=read(ev/'assets.json')
    for rel,digest in assets.items():
        assert rel.startswith('Content/Engineer216/') and sha(n/rel)==digest
        dst=h/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(n/rel,dst)
    private=h/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    shutil.copy2(L/'Tools/Engineer222-runtime.inc',private/'WayfarerEngineer219.inl')
    import numpy as np
    sole_rows=[];sole_code=['// Frozen r3 flat sole probes; centimetres, UE axes.','TArray<FSole219> Soles219={']
    for lod in range(3):
        x,t,w,b,*_=V.loadmesh(V.A/'fbx'/f'SK_Engineer_LOD{lod}.fbx')
        for side,sign in enumerate((-1,1)):
            ids=np.flatnonzero((x[:,2]<.05)&(x[:,1]*sign>0));assert len(ids)>=2
            assert np.ptp(x[ids,0])>15
            for i in ids:
                weights=','.join('{FName(TEXT("'+b[j]+'")),'+format(float(w[i,j]),'.12g')+'}' for j in range(len(b)) if w[i,j]>0)
                xyz=','.join(format(float(n),'.12g') for n in x[i])
                sole_code.append('{'+f'{lod},{side},FVector({xyz}),'+ '{'+weights+'}},')
                sole_rows.append(dict(lod=lod,side=side,vertex=int(i),bindCm=x[i].tolist()))
    sole_code.append('};');(private/'WayfarerEngineer219Soles.inl').write_text('\n'.join(sole_code),'utf-8')
    write(O/'sole-probes.json',dict(points=sole_rows,method='each original sole vertex z < 0.05 cm; consecutive flat fore/aft stance and stable actor heading only; no turn/heel-roll claim'))
    audit=private/'WayfarerPackageAudit.cpp';code=audit.read_text('utf-8-sig')
    edits=[('#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "Components/SkeletalMeshComponent.h"\n#include "Engine/SkeletalMesh.h"\n#include "Animation/AnimSequence.h"\n#include "WayfarerEngineerPawn.h"'),
        ('void Finish(AWayfarerGameRuntime& R)','#include "WayfarerEngineer219.inl"\nvoid Finish(AWayfarerGameRuntime& R)'),
        ('Phase!=20&&Phase!=21','Phase!=20&&Phase!=21&&Phase!=22'),
        ('Phase==19||Phase==21','Phase==19||Phase==21||Phase==22'),
        ('    if(Phase==21){','    if(Phase==22){if(auto Result=EngineerTick219(R)){PresentationMetrics=Result;Check(TEXT("fixed skeletal candidate inspection"),B(Result,"passed"));ShotPath=Directory/TEXT("engineer-22-98.png");Finish(R);}return;}\n    if(Phase==21){')]
    for a,b in edits:assert code.count(a)==1,a;code=code.replace(a,b)
    audit.write_text(code,'utf-8')
    with (h/'Config/DefaultGame.ini').open('a',encoding='utf-8') as f:
        f.write('\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Engineer216")\n')
    plan.update(task='MAIN222-engineer-r3-lod-isolated',testOnly=True,desktopEligible=False,engineerAssets=assets,viewCount=99,auditSha256=sha(audit),bodySha256=sha(private/'WayfarerEngineer219.inl'),soleSha256=sha(private/'WayfarerEngineer219Soles.inl'))
    write(O/'plan.json',plan);write(E/'runtime-package-plan.json',plan)
    print('Prepared '+str(h),flush=True)
elif action==['camera-main222']:
    plan=read(O/'plan.json');h=Path(plan['host']);assert not plan.get('candidateVariant')
    prior=read(O/'runtime-package-verification.json');assert prior['host']==str(h) and prior['passed']
    candidate=Path(prior['candidate']);assert all(sha(candidate/p)==v for p,v in prior['fileHashes'].items())
    authorization=read(L/'Automation/shipping-acceptance-authorization.json');assert authorization['task']=='MAIN222' and authorization['consumed']
    run=Path(authorization['evidence']);status=read(run/'status.json');assert status['pid'] is None and status['state']=='failed' and status['candidate']==str(candidate)
    report=read(run/'phase-22-readable.json')
    assert [c['name'] for c in report['checks'] if not c['pass']]==['unoccluded real mover camera available','fixed skeletal candidate inspection']
    assert len(report['presentationMetrics']['images'])==93 and not report['presentationMetrics']['movement']
    monitor=importlib.import_module('Verify-ShippingRuntime')
    assert not any(n.startswith('wayfarercandidate') or n in ('unrealeditor.exe','unrealeditor-cmd.exe') for n in monitor.processes().values())
    assert any(read(p).get('package')==str(h) and read(p).get('state')=='completed' and read(p).get('exitCode')==0 for p in E.glob('PackageRuntime-*-status.json'))
    saved=O/'camera-before';saved.mkdir()
    for name in ('plan.json','runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json','authorization.json'):shutil.copy2(O/name,saved/name)
    shutil.copytree(h/'UATLogs',saved/'UATLogs')
    private=h/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';body=private/'WayfarerEngineer219.inl'
    assert sha(body)==plan['bodySha256'];shutil.copy2(body,saved/body.name)
    shutil.copy2(L/'Tools/Engineer222-runtime.inc',body)
    plan.update(candidateVariant='camera1',bodySha256=sha(body))
    write(O/'plan.json',plan);write(E/'runtime-package-plan.json',plan)
    (h/'uat-started.json').rename(h/'uat-started-camera-before.json')
elif action==['retention-main222']:
    plan=read(O/'plan.json');h=Path(plan['host']);assert plan['candidateVariant']=='camera1'
    prior=read(O/'runtime-package-verification.json');candidate=Path(prior['candidate'])
    assert prior['host']==str(h) and prior['passed'] and all(sha(candidate/p)==v for p,v in prior['fileHashes'].items())
    authorization=read(L/'Automation/shipping-acceptance-authorization.json');assert authorization['task']=='MAIN222' and authorization['consumed']
    run=Path(authorization['evidence']);status=read(run/'status.json');assert status['pid'] is None and status['state']=='failed' and status['candidate']==str(candidate)
    report=read(run/'phase-22-readable.json')
    assert [c['name'] for c in report['checks'] if not c['pass']]==['real crew mover initialized','fixed skeletal candidate inspection']
    assert len(report['presentationMetrics']['images'])==93 and not report['presentationMetrics']['movement']
    monitor=importlib.import_module('Verify-ShippingRuntime')
    assert not any(n.startswith('wayfarercandidate') or n in ('unrealeditor.exe','unrealeditor-cmd.exe') for n in monitor.processes().values())
    saved=O/'retention-before';saved.mkdir()
    for name in ('plan.json','runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json','authorization.json'):shutil.copy2(O/name,saved/name)
    shutil.copytree(h/'UATLogs',saved/'UATLogs')
    private=h/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';body=private/'WayfarerEngineer219.inl';audit=private/'WayfarerPackageAudit.cpp'
    assert sha(body)==plan['bodySha256'] and sha(audit)==plan['auditSha256']
    shutil.copy2(body,saved/body.name);shutil.copy2(audit,saved/audit.name)
    shutil.copy2(L/'Tools/Engineer222-runtime.inc',body)
    code=audit.read_text('utf-8');key='#include "WayfarerPackageAudit.h"';assert code.count(key)==1
    audit.write_text(code.replace(key,key+'\n#include "UObject/StrongObjectPtrTemplates.h"\n#include "UObject/GarbageCollection.h"',1),'utf-8')
    plan.update(candidateVariant='camera2',bodySha256=sha(body),auditSha256=sha(audit))
    write(O/'plan.json',plan);write(E/'runtime-package-plan.json',plan)
    (h/'uat-started.json').rename(h/'uat-started-retention-before.json')
elif action==['authorize']:
    plan=read(O/'plan.json');h=Path(plan['host']);assert read(E/'runtime-package-plan.json')['host']==str(h)
    assert all(sha(h/p)==v for p,v in plan['engineerAssets'].items())
    src=L/'Plugins/WayfarerRuntime/Source';dst=h/'Plugins/WayfarerRuntime/Source'
    assert {p.relative_to(src).as_posix() for p in src.rglob('*') if p.is_file() and sha(p)!=sha(dst/p.relative_to(src))}=={'WayfarerRuntime/Private/WayfarerPackageAudit.cpp'}
    source_files={p.relative_to(src).as_posix() for p in src.rglob('*') if p.is_file()}
    candidate_files={p.relative_to(dst).as_posix() for p in dst.rglob('*') if p.is_file()}
    assert candidate_files==source_files|{'WayfarerRuntime/Private/WayfarerEngineer219.inl','WayfarerRuntime/Private/WayfarerEngineer219Soles.inl'}
    assert sha(dst/'WayfarerRuntime/Private/WayfarerPackageAudit.cpp')==plan['auditSha256']
    assert sha(dst/'WayfarerRuntime/Private/WayfarerEngineer219.inl')==plan['bodySha256']==sha(L/'Tools/Engineer222-runtime.inc')
    assert sha(dst/'WayfarerRuntime/Private/WayfarerEngineer219Soles.inl')==plan['soleSha256']
    package=read(E/'runtime-package-verification.json');static=read(E/'player-package-verification.json')
    assert package['passed'] and static['passed'] and package['host']==str(h)
    variant=plan.get('candidateVariant','');assert variant in ('','camera1','camera2')
    expected=L/'Builds'/('Unreal-Candidate-'+h.name+('-'+variant if variant else ''))
    assert Path(package['candidate'])==expected and Path(static['candidate'])==expected
    assert sha(Path(static['executable']))==sha(h/'Package/Windows/WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(E/name,O/name)
    write(O/'scope.json',dict(task='MAIN222',passed=True,isolatedAuditOnly=True,productionAssetsUnchanged=True,desktopEligible=False))
    a=dict(task='MAIN222',scope='fixed-shipping-engineer-22',executableSha256=sha(Path(static['executable'])),consumed=False,lowGpuGate=True,noUAC=True,noOSInput=True,personalSaveAccessed=False,verifierSha256=sha(L/'Tools/Verify-ShippingRuntime.py'))
    write(O/'authorization.json',a);write(L/'Automation/shipping-acceptance-authorization.json',a)
elif action==['resume-pointers']:
    plan=read(O/'plan.json');package=read(O/'runtime-package-verification.json');assert plan['task']=='MAIN222-engineer-r3-lod-isolated' and plan['testOnly'] and package['host']==plan['host']
    candidate=Path(package['candidate']);assert all(sha(candidate/p)==v for p,v in package['fileHashes'].items())
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(O/name,E/name)
else:
    plan=read(E/'runtime-package-plan.json');assert plan['host']==read(O/'plan.json')['host'] and plan['testOnly']
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(O/'before-package'/name,E/name)
production_guard()
print(action[0]+' completed',flush=True)
