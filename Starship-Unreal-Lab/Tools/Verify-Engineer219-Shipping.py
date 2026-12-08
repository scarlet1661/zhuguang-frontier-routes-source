"""Fixed r3 test-only Shipping inspection. Never installs or publishes art."""
from pathlib import Path
import sys,os,ctypes,importlib,shutil,subprocess,uuid
import prepare_runtime_package
V=importlib.import_module('Verify-Engineer218')
L=V.L;O=V.O;E=L/'Automation/Evidence'
read=V.read;write=V.write;sha=V.sha
assert not ctypes.windll.shell32.IsUserAnAdmin()
ctypes.windll.kernel32.SetErrorMode(0x8003)
def production_guard():
    """MAIN222: exact reviewed MAIN220 delta, never advance the old snapshot."""
    V.guard();before=read(O/'protected-before.json');now=V.V.snapshot()
    assert set(before)==set(now) and len(now)==6055
    if now==before:return {}
    delta_path=E/'EngineerCommands-20261028/source-delta-from-main217.json'
    assert sha(delta_path)=='e83b82487c54c6d3bf2511f8f185620842df11726e4efe60a5f4833dfe88f4cc'
    d=read(delta_path);assert d['task']=='MAIN220' and d['sourceBaseline']=='MAIN217' and d['contentConfigUnchanged']
    changed={p:dict(before=before[p],after=now[p]) for p in before if before[p]!=now[p]}
    assert len(changed)==8 and changed==d['changes'], 'Unexpected production change: stop reuse'
    write(O/'reuse-main222.json',dict(task='MAIN222',candidateGameplay='MAIN217',productionGameplay='MAIN220',sourceDeltaSha256=sha(delta_path),changes=changed,
        scope='Frozen engineer r3 visuals and unchanged real movement/presentation only. Does not validate MAIN220 material policy commands.',
        semanticReview='Six source diffs only split ChangeDuty from material-only policy, retain held/job/progress, forward the flag and add CPU command tests. EngineerPawn, presentation, diagnostic phase22, geometry/materials and render config are unchanged.',
        protectedFileCount=len(now),oldSnapshotPreserved=True,testOnly=True,desktopEligible=False))
    return changed

reviewed_delta=production_guard()
action=sys.argv[1:];assert action in (['prepare'],['authorize'],['restore-pointers'],['resume-pointers'])
native=read(O/'native-run.json');n=Path(native['host']);ev=Path(native['evidence'])
assert read(ev/'status.json')['passed'] and read(O/'skin-review.json')['passed']
if action==['prepare']:
    assert not reviewed_delta, 'Do not prepare a new candidate from the old MAIN219 task'
    assert not (O/'plan.json').exists()
    # Fail before dotnet startup if sandbox/runtime cache access is unavailable.
    cache=Path(os.environ['LOCALAPPDATA'])/'UnrealBuildTool';probe=cache/('wayfarer219-'+uuid.uuid4().hex+'.tmp')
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
    shutil.copy2(L/'Tools/Engineer219-runtime.inc',private/'WayfarerEngineer219.inl')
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
    plan.update(task='MAIN219-engineer-r3-isolated',testOnly=True,desktopEligible=False,engineerAssets=assets,viewCount=99,auditSha256=sha(audit),bodySha256=sha(private/'WayfarerEngineer219.inl'),soleSha256=sha(private/'WayfarerEngineer219Soles.inl'))
    write(O/'plan.json',plan);write(E/'runtime-package-plan.json',plan)
    print('Prepared '+str(h),flush=True)
elif action==['authorize']:
    plan=read(O/'plan.json');h=Path(plan['host']);assert read(E/'runtime-package-plan.json')['host']==str(h)
    assert all(sha(h/p)==v for p,v in plan['engineerAssets'].items())
    src=L/'Plugins/WayfarerRuntime/Source';dst=h/'Plugins/WayfarerRuntime/Source'
    expected={'WayfarerRuntime/Private/WayfarerPackageAudit.cpp'}
    prefix='Plugins/WayfarerRuntime/Source/'
    for rel,change in reviewed_delta.items():
        if rel.startswith(prefix):
            sub=rel[len(prefix):];assert sha(dst/sub)==change['before'] and sha(src/sub)==change['after'];expected.add(sub)
    actual={p.relative_to(src).as_posix() for p in src.rglob('*') if p.is_file() and sha(p)!=sha(dst/p.relative_to(src))}
    assert actual==expected
    source_files={p.relative_to(src).as_posix() for p in src.rglob('*') if p.is_file()}
    candidate_files={p.relative_to(dst).as_posix() for p in dst.rglob('*') if p.is_file()}
    assert candidate_files==source_files|{'WayfarerRuntime/Private/WayfarerEngineer219.inl','WayfarerRuntime/Private/WayfarerEngineer219Soles.inl'}
    assert sha(dst/'WayfarerRuntime/Private/WayfarerPackageAudit.cpp')==plan['auditSha256']
    assert sha(dst/'WayfarerRuntime/Private/WayfarerEngineer219.inl')==plan['bodySha256']==sha(L/'Tools/Engineer219-runtime.inc')
    assert sha(dst/'WayfarerRuntime/Private/WayfarerEngineer219Soles.inl')==plan['soleSha256']
    package=read(E/'runtime-package-verification.json');static=read(E/'player-package-verification.json')
    assert package['passed'] and static['passed'] and package['host']==str(h)
    variant=plan.get('candidateVariant','');assert variant==''
    expected=L/'Builds'/('Unreal-Candidate-'+h.name+('-'+variant if variant else ''))
    assert Path(package['candidate'])==expected and Path(static['candidate'])==expected
    assert sha(Path(static['executable']))==sha(h/'Package/Windows/WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(E/name,O/name)
    write(O/'scope.json',dict(task='MAIN219',passed=True,isolatedAuditOnly=True,productionAssetsUnchanged=True,desktopEligible=False))
    a=dict(task='MAIN219',scope='fixed-shipping-engineer-22',executableSha256=sha(Path(static['executable'])),consumed=False,lowGpuGate=True,noUAC=True,noOSInput=True,personalSaveAccessed=False,verifierSha256=sha(L/'Tools/Verify-ShippingRuntime.py'))
    write(O/'authorization.json',a);write(L/'Automation/shipping-acceptance-authorization.json',a)
elif action==['resume-pointers']:
    plan=read(O/'plan.json');package=read(O/'runtime-package-verification.json');assert plan['task']=='MAIN219-engineer-r3-isolated' and plan['testOnly'] and package['host']==plan['host']
    candidate=Path(package['candidate']);assert all(sha(candidate/p)==v for p,v in package['fileHashes'].items())
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(O/name,E/name)
else:
    plan=read(E/'runtime-package-plan.json');assert plan['host']==read(O/'plan.json')['host'] and plan['testOnly']
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(O/'before-package'/name,E/name)
assert production_guard()==reviewed_delta
print(action[0]+' completed',flush=True)
