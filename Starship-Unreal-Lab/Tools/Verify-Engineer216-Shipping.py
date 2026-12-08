"""Fixed r2 test-only Shipping inspection. Never installs or publishes art."""
from pathlib import Path
import sys,os,ctypes,importlib,shutil,subprocess,uuid
import prepare_runtime_package
V=importlib.import_module('Verify-EngineerCharacter216')
L=V.LAB;O=V.OUT;E=L/'Automation/Evidence'
read=V.read;write=V.write;sha=V.sha
assert not ctypes.windll.shell32.IsUserAnAdmin()
ctypes.windll.kernel32.SetErrorMode(0x8003)
V.guard();assert V.snapshot()==read(O/'protected-before.json')
action=sys.argv[1:];assert action in (['prepare'],['authorize'],['restore-pointers'])
native=read(O/'native-run.json');n=Path(native['host']);ev=Path(native['evidence'])
assert read(ev/'status.json')['passed'] and read(O/'skin-review.json')['passed']
if action==['prepare']:
    assert not (O/'plan.json').exists()
    # Fail before dotnet startup if sandbox/runtime cache access is unavailable.
    cache=Path(os.environ['LOCALAPPDATA'])/'UnrealBuildTool';probe=cache/('wayfarer216-'+uuid.uuid4().hex+'.tmp')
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
    shutil.copy2(L/'Tools/Engineer216-runtime.inc',private/'WayfarerEngineer216.inl')
    audit=private/'WayfarerPackageAudit.cpp';code=audit.read_text('utf-8-sig')
    edits=[('#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "Components/SkeletalMeshComponent.h"\n#include "Engine/SkeletalMesh.h"\n#include "Animation/AnimSequence.h"'),
        ('void Finish(AWayfarerGameRuntime& R)','#include "WayfarerEngineer216.inl"\nvoid Finish(AWayfarerGameRuntime& R)'),
        ('Phase!=20&&Phase!=21','Phase!=20&&Phase!=21&&Phase!=22'),
        ('Phase==19||Phase==21','Phase==19||Phase==21||Phase==22'),
        ('    if(Phase==21){','    if(Phase==22){if(auto Result=EngineerTick216(R)){PresentationMetrics=Result;Check(TEXT("fixed skeletal candidate inspection"),B(Result,"passed"));ShotPath=Directory/TEXT("engineer-22-17.png");Finish(R);}return;}\n    if(Phase==21){')]
    for a,b in edits:assert code.count(a)==1,a;code=code.replace(a,b)
    audit.write_text(code,'utf-8')
    with (h/'Config/DefaultGame.ini').open('a',encoding='utf-8') as f:
        f.write('\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Engineer216")\n')
    plan.update(task='MAIN216-engineer-r2-isolated',testOnly=True,desktopEligible=False,engineerAssets=assets,viewCount=18,auditSha256=sha(audit),bodySha256=sha(private/'WayfarerEngineer216.inl'))
    write(O/'plan.json',plan);write(E/'runtime-package-plan.json',plan)
    print('Prepared '+str(h),flush=True)
elif action==['authorize']:
    plan=read(O/'plan.json');h=Path(plan['host']);assert read(E/'runtime-package-plan.json')['host']==str(h)
    assert all(sha(h/p)==v for p,v in plan['engineerAssets'].items())
    src=L/'Plugins/WayfarerRuntime/Source';dst=h/'Plugins/WayfarerRuntime/Source'
    assert [p.relative_to(src).as_posix() for p in src.rglob('*') if p.is_file() and sha(p)!=sha(dst/p.relative_to(src))]==['WayfarerRuntime/Private/WayfarerPackageAudit.cpp']
    assert sha(dst/'WayfarerRuntime/Private/WayfarerPackageAudit.cpp')==plan['auditSha256']
    assert sha(dst/'WayfarerRuntime/Private/WayfarerEngineer216.inl')==plan['bodySha256']==sha(L/'Tools/Engineer216-runtime.inc')
    package=read(E/'runtime-package-verification.json');static=read(E/'player-package-verification.json')
    assert package['passed'] and static['passed'] and package['host']==str(h)
    variant=plan.get('candidateVariant','');assert variant in ('','engineer-material1')
    expected=L/'Builds'/('Unreal-Candidate-'+h.name+('-'+variant if variant else ''))
    assert Path(package['candidate'])==expected and Path(static['candidate'])==expected
    assert sha(Path(static['executable']))==sha(h/'Package/Windows/WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(E/name,O/name)
    write(O/'scope.json',dict(task='MAIN216',passed=True,isolatedAuditOnly=True,productionAssetsUnchanged=True,desktopEligible=False))
    a=dict(task='MAIN216',scope='fixed-shipping-engineer-22',executableSha256=sha(Path(static['executable'])),consumed=False,lowGpuGate=True,noUAC=True,noOSInput=True,personalSaveAccessed=False,verifierSha256=sha(L/'Tools/Verify-ShippingRuntime.py'))
    write(O/'authorization.json',a);write(L/'Automation/shipping-acceptance-authorization.json',a)
else:
    plan=read(E/'runtime-package-plan.json');assert plan['host']==read(O/'plan.json')['host'] and plan['testOnly']
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(O/'before-package'/name,E/name)
V.guard();assert V.snapshot()==read(O/'protected-before.json')
print(action[0]+' completed',flush=True)
