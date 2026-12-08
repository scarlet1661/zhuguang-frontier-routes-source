"""Fixed MAIN203 isolated player-viewport candidate preparation and authorization."""
from pathlib import Path
import sys,json,hashlib,shutil,datetime,ctypes
import prepare_runtime_package
LAB=Path(__file__).resolve().parents[1];E=LAB/'Automation/Evidence';OUT=E/'ConsolePlayer-20261027'
def read(p):
    b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),'utf-8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert not ctypes.windll.shell32.IsUserAnAdmin()
action=sys.argv[1:];assert action in (['prepare'],['authorize'],['verify'],['shadow'],['authorize-shadow'])
if action==['prepare']:
    assert not OUT.exists();OUT.mkdir()
    # Preserve release pointers: this candidate is not a desktop update.
    before=OUT/'before';before.mkdir()
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):
        shutil.copy2(E/name,before/name)
    protected=read(E/'TradeRelease-20261027/protected-before.json')
    assert all(sha(LAB/p)==h for p,h in protected.items())
    write(OUT/'protected-before.json',protected)
    sources={p.relative_to(LAB).as_posix():sha(p) for p in (LAB/'Plugins/WayfarerRuntime').rglob('*') if p.is_file() and ('Source' in p.parts or p.suffix=='.dll')}
    write(OUT/'sources-before.json',sources)
    prepare_runtime_package.prepare('Shipping')
    plan=read(E/'runtime-package-plan.json');host=Path(plan['host'])
    gpu=read(E/'ConsoleR3-20261027/gpu-run202.json');qa=Path(gpu['host'])
    assert qa.name=='20261027-200007-9a071f06' and read(qa/'lods.json')['passed']
    shutil.copytree(qa/'Content/Console198',host/'Content/Console198')
    (host/'Content/Console202').mkdir();shutil.copy2(qa/'Content/Console202/B.uasset',host/'Content/Console202/B.uasset')
    assets={p.relative_to(host).as_posix():sha(p) for d in ('Console198','Console202') for p in (host/'Content'/d).rglob('*') if p.is_file()}
    assert len(assets)==13,len(assets)
    private=host/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    shutil.copy2(LAB/'Tools/ConsoleR3-runtime-body.inc',private/'WayfarerConsole203.inl')
    audit=private/'WayfarerPackageAudit.cpp';code=audit.read_text('utf-8-sig')
    edits=[('void Finish(AWayfarerGameRuntime& R)','#include "WayfarerConsole203.inl"\nvoid Finish(AWayfarerGameRuntime& R)'),
        ('Phase>15','Phase>16'),('Phase==0||Phase==10||Phase==12||Phase==14','Phase==0||Phase==10||Phase==12||Phase==14||Phase==16'),
        ('    if(Phase>=12){','    if(Phase==16){\n        if(auto Result=ConsoleTick(R)){PresentationMetrics=Result;Check(TEXT("fixed console player viewport audit"),B(Result,"passed"));ShotPath=Directory/TEXT("phase-16.png");Finish(R);}\n        return;\n    }\n    if(Phase>=12){')]
    for old,new in edits:assert code.count(old)==1,old;code=code.replace(old,new)
    audit.write_text(code,'utf-8')
    with (host/'Config/DefaultGame.ini').open('a',encoding='utf-8') as f:
        f.write('\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Console198")\n+DirectoriesToAlwaysCook=(Path="/Game/Console202")\n')
    plan.update(task='MAIN203-console-player-isolated',testOnly=True,consoleAssets=assets,sourceOnlyChange='WayfarerPackageAudit.cpp plus WayfarerConsole203.inl',desktopEligible=False)
    write(E/'runtime-package-plan.json',plan);write(OUT/'plan.json',plan)
    write(host/'console203-marker.json',dict(task='MAIN203',testOnly=True,productionMapModified=False))
    print(json.dumps(dict(host=str(host),assets=len(assets),desktopChanged=False)))
elif action==['shadow']:
    plan=read(OUT/'plan.json');host=Path(plan['host']);assert 'candidateVariant' not in plan
    prior=read(LAB/'Automation/shipping-acceptance-authorization.json');assert prior['consumed'] and prior['scope']=='fixed-shipping-console-16'
    run=Path(prior['evidence']);assert read(run/'status.json')['passed']
    saved=OUT/'player-run.json';write(saved,dict(evidence=str(run),candidate=read(run/'status.json')['candidate']))
    snap=OUT/'shadow1-before';snap.mkdir()
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(E/name,snap/name)
    shutil.copytree(host/'UATLogs',snap/'UATLogs')
    private=host/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    shutil.copy2(private/'WayfarerPackageAudit.cpp',snap/'WayfarerPackageAudit.cpp')
    shutil.copy2(LAB/'Tools/ConsoleR3-shadow-body.inc',private/'WayfarerConsoleShadow203.inl')
    audit=private/'WayfarerPackageAudit.cpp';code=audit.read_text('utf-8')
    edits=[('#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "HAL/IConsoleManager.h"\n#include "UObject/UObjectIterator.h"'),
        ('#include "WayfarerConsole203.inl"','#include "WayfarerConsole203.inl"\n#include "WayfarerConsoleShadow203.inl"'),
        ('Phase>16','Phase>17'),('Phase==0||Phase==10||Phase==12||Phase==14||Phase==16','Phase==0||Phase==10||Phase==12||Phase==14||Phase==16||Phase==17'),
        ('    if(Phase==16){','    if(Phase==17){\n        if(auto Result=ShadowTick(R)){PresentationMetrics=Result;Check(TEXT("fixed shadow diagnostic capture"),B(Result,"passed"));ShotPath=Directory/TEXT("phase-17.png");Finish(R);}\n        return;\n    }\n    if(Phase==16){')]
    for old,new in edits:assert code.count(old)==1,old;code=code.replace(old,new)
    audit.write_text(code,'utf-8');plan['candidateVariant']='shadow1'
    write(OUT/'plan.json',plan);write(E/'runtime-package-plan.json',plan)
    (host/'uat-started.json').rename(host/'uat-started-player-completed.json')
    print('Prepared fixed shadow contrasts in same ended isolated host; original candidate retained.')
else:
    plan=read(OUT/'plan.json');host=Path(plan['host'])
    assert read(E/'runtime-package-plan.json')['host']==str(host)
    assert all(sha(LAB/p)==h for p,h in read(OUT/'protected-before.json').items())
    assert all(sha(LAB/p)==h for p,h in read(OUT/'sources-before.json').items())
    assert all(sha(host/p)==h for p,h in plan['consoleAssets'].items())
    original=LAB/'Plugins/WayfarerRuntime/Source';copied=host/'Plugins/WayfarerRuntime/Source'
    delta=[p.relative_to(original).as_posix() for p in original.rglob('*') if p.is_file() and sha(p)!=sha(copied/p.relative_to(original))]
    assert delta==['WayfarerRuntime/Private/WayfarerPackageAudit.cpp'],delta
    assert sha(copied/'WayfarerRuntime/Private/WayfarerConsole203.inl')==sha(LAB/'Tools/ConsoleR3-runtime-body.inc')
    package=read(E/'runtime-package-verification.json');static=read(E/'player-package-verification.json')
    assert package['passed'] and static['passed'] and package['host']==str(host)
    import csv
    with (E/package['listing']).open(encoding='utf-8-sig',newline='') as f:listing=list(csv.DictReader(f,skipinitialspace=True))
    filenames={r['Filename'].replace('\\','/').lower() for r in listing}
    for rel in plan['consoleAssets']:assert any(n.endswith('/'+rel.lower()) for n in filenames),rel
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(E/name,OUT/name)
    write(OUT/'scope.json',dict(task='MAIN203',passed=True,gameplaySourceIdentical=True,productionAssetsUnchanged=True,isolatedAuditOnly=True,desktopEligible=False,addedAssets=13))
    if action in (['authorize'],['authorize-shadow']):
        exe=Path(static['executable']);assert exe.is_relative_to(Path(package['candidate']))
        scope='fixed-shipping-console-shadow-17' if action==['authorize-shadow'] else 'fixed-shipping-console-16'
        if action==['authorize-shadow']:
            assert plan['candidateVariant'] in ('shadow1','shadow2','shadow3','shadow4','shadow5','shadow6','shadow7','shadow8','shadow9','shadow10')
            body={'shadow8':'CockpitShadow205-body.inc','shadow9':'CockpitShadow205-refine.inc','shadow10':'CockpitShadow205-context.inc'}.get(plan['candidateVariant'],'ConsoleR3-shadow-body.inc')
            assert sha(copied/'WayfarerRuntime/Private/WayfarerConsoleShadow203.inl')==sha(LAB/'Tools'/body)
            if plan['candidateVariant']=='shadow10':assert sha(host/'Config/DefaultEngine.ini')==plan['shadowFilterConfigSha256']
        approval=dict(task='MAIN203',scope=scope,executableSha256=sha(exe),consumed=False,lowGpuGate=True,noUAC=True,noOSInput=True,personalSaveAccessed=False,createdAt=datetime.datetime.now().astimezone().isoformat(),verifierSha256=sha(LAB/'Tools/Verify-ShippingRuntime.py'))
        write(LAB/'Automation/shipping-acceptance-authorization.json',approval);write(OUT/'authorization.json',approval)
    print(json.dumps(dict(passed=True,candidate=package['candidate'],action=action[0])))
