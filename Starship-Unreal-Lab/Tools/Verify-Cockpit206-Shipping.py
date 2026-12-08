"""Fixed MAIN206 candidate assembly, 40 player views; never publishes."""
from pathlib import Path
import sys,os,json,hashlib,shutil,subprocess,datetime,ctypes,importlib.util
import prepare_runtime_package
L=Path(__file__).resolve().parents[1];E=L/'Automation/Evidence';O=E/'CockpitBatches-20261028'
def read(p):
    b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf-8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def module(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
v=module('cpu206',L/'Tools/Verify-Cockpit206.py')
def protect():
    v.guard();assert all(sha(L/p)==h for p,h in read(O/'protected-before.json').items())
assert not ctypes.windll.shell32.IsUserAnAdmin()
ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
action=sys.argv[1:];assert action in (['assemble'],['prepare'],['authorize'],['restore-pointers'])
protect()
if action==['assemble']:
    native=read(O/'native-run.json');h=Path(native['host']);ev=Path(native['evidence'])
    assert read(ev/'status.json')['passed'] and read(O/'native-buffer-review.json')['passed']
    p1=read(E/'CockpitP1-20261027/native-run.json');old=Path(p1['host']);oldEv=Path(p1['evidence'])
    oldHashes=read(oldEv/'assets.json'); rows=read(E/'CockpitP1-20261027/cpu-review.json')['meshes']
    for row in rows:
        rel='Content/CockpitP1/Meshes/'+row['name']+'.uasset';assert sha(old/rel)==oldHashes[rel]
        assert not (h/rel).exists();shutil.copy2(old/rel,h/rel)
    rows+=read(O/'cpu-review.json')['meshes'];specs=[]
    for pid in sorted({x['part'] for x in rows}):
        a=sorted([r for r in rows if r['part']==pid],key=lambda r:r['lod']);assert len(a)==3
        specs.append(dict(part=pid,meshes=[r['name'] for r in a],triangles=[r['triangles'] for r in a]))
    assert len(specs)==37;write(h/'Input/assembly206.json',specs);shutil.copy2(L/'Tools/Cockpit206-lods.py',h/'assembly206.py')
    env=os.environ.copy();env.update(WAYFARER_COCKPIT206_ASSEMBLY='MAIN206',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(h/'HostProject.uproject'),'-run=pythonscript','-script='+str(h/'assembly206.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoCrashDialog','-notraceserver','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(h/'assembly206.log')]
    with (O/'assembly.stdout.log').open('wb') as stream:
        r=subprocess.run(args,cwd=h,env=env,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False,timeout=360)
    shutil.copy2(h/'assembly206.log',O/'assembly.log');assert r.returncode==0
    d=read(h/'assembly206-result.json');write(O/'assembly.json',d);assert d['passed']
    write(O/'assembly-assets.json',{p.relative_to(h).as_posix():sha(p) for a in ('CockpitP1','Cockpit206') for p in (h/'Content'/a).rglob('*.uasset')})
elif action==['prepare']:
    assert read(O/'assembly.json')['passed'] and not (O/'plan.json').exists()
    before=O/'before';before.mkdir()
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(E/name,before/name)
    sources={p.relative_to(L).as_posix():sha(p) for p in (L/'Plugins/WayfarerRuntime').rglob('*') if p.is_file() and ('Source' in p.parts or p.suffix=='.dll')};write(O/'sources-before.json',sources)
    prepare_runtime_package.prepare('Shipping');plan=read(E/'runtime-package-plan.json');h=Path(plan['host']);native=Path(read(O/'native-run.json')['host'])
    for rel,digest in read(O/'assembly-assets.json').items():
        assert sha(native/rel)==digest;dst=h/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(native/rel,dst)
    qa=Path(read(E/'ConsoleR3-20261027/gpu-run202.json')['host']);assert read(qa/'lods.json')['passed']
    shutil.copytree(qa/'Content/Console198',h/'Content/Console198');(h/'Content/Console202').mkdir();shutil.copy2(qa/'Content/Console202/B.uasset',h/'Content/Console202/B.uasset')
    assets={p.relative_to(h).as_posix():sha(p) for a in ('CockpitP1','Cockpit206','Console198','Console202') for p in (h/'Content'/a).rglob('*.uasset')}
    private=h/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';shutil.copy2(L/'Tools/Cockpit206-runtime-body.inc',private/'WayfarerCockpit206.inl')
    audit=private/'WayfarerPackageAudit.cpp';code=audit.read_text('utf-8-sig')
    edits=[('#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "HAL/IConsoleManager.h"\n#include "UObject/StrongObjectPtr.h"'),('void Finish(AWayfarerGameRuntime& R)','#include "WayfarerCockpit206.inl"\nvoid Finish(AWayfarerGameRuntime& R)'),('Phase>15','Phase>18'),('Phase==0||Phase==10||Phase==12||Phase==14','Phase==0||Phase==10||Phase==12||Phase==14||Phase==18'),('    if(Phase>=12){','    if(Phase==18){\n        if(auto Result=CockpitTick206(R)){PresentationMetrics=Result;Check(TEXT("fixed cockpit equipment player audit"),B(Result,"passed"));ShotPath=Directory/TEXT("phase-18.png");Finish(R);}\n        return;\n    }\n    if(Phase>=12){')]
    for a,b in edits:assert code.count(a)==1,a;code=code.replace(a,b)
    audit.write_text(code,'utf-8')
    with (h/'Config/DefaultGame.ini').open('a',encoding='utf-8') as f:
        f.write('\n[/Script/UnrealEd.ProjectPackagingSettings]\n'+''.join('+DirectoriesToAlwaysCook=(Path="/Game/'+x+'")\n' for x in ('CockpitP1','Cockpit206','Console198','Console202')))
    plan.update(task='MAIN206-cockpit-equipment-isolated',testOnly=True,desktopEligible=False,cockpitAssets=assets,viewCount=40)
    write(O/'plan.json',plan);write(E/'runtime-package-plan.json',plan)
    print(json.dumps(dict(host=str(h),assets=len(assets))))
elif action==['authorize']:
    plan=read(O/'plan.json');h=Path(plan['host']);assert read(E/'runtime-package-plan.json')['host']==str(h)
    assert all(sha(L/p)==v for p,v in read(O/'sources-before.json').items())
    assert all(sha(h/p)==v for p,v in plan['cockpitAssets'].items())
    src=L/'Plugins/WayfarerRuntime/Source';dst=h/'Plugins/WayfarerRuntime/Source'
    assert [p.relative_to(src).as_posix() for p in src.rglob('*') if p.is_file() and sha(p)!=sha(dst/p.relative_to(src))]==['WayfarerRuntime/Private/WayfarerPackageAudit.cpp']
    body='Cockpit206-runtime-supplement.inc' if plan.get('candidateVariant') in ('cockpit-lod1','cockpit-lod2') else 'Cockpit206-runtime-body.inc'
    assert sha(dst/'WayfarerRuntime/Private/WayfarerCockpit206.inl')==sha(L/'Tools'/body)
    package=read(E/'runtime-package-verification.json');static=read(E/'player-package-verification.json');assert package['passed'] and static['passed'] and package['host']==str(h)
    variant=plan.get('candidateVariant','')
    expected=L/'Builds'/('Unreal-Candidate-'+h.name+('-'+variant if variant else ''))
    assert Path(package['candidate'])==expected and Path(static['candidate'])==expected,'Stale candidate verification'
    assert sha(Path(static['executable']))==sha(h/'Package/Windows/WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
    for n in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(E/n,O/n)
    write(O/'scope.json',dict(task='MAIN206',passed=True,isolatedAuditOnly=True,productionAssetsUnchanged=True,desktopEligible=False))
    a=dict(task='MAIN206',scope='fixed-shipping-cockpit-18',executableSha256=sha(Path(static['executable'])),consumed=False,lowGpuGate=True,noUAC=True,noOSInput=True,personalSaveAccessed=False,verifierSha256=sha(L/'Tools/Verify-ShippingRuntime.py'))
    write(O/'authorization.json',a);write(L/'Automation/shipping-acceptance-authorization.json',a)
else:
    a=read(L/'Automation/shipping-acceptance-authorization.json');assert a['scope']=='fixed-shipping-cockpit-18' and a['consumed']
    for n in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(O/'before'/n,E/n)
protect()
print(action[0]+' completed')
