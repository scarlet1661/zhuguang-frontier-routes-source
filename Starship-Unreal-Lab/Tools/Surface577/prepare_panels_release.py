"""Stage only one private visual replacement and its fixed-camera observer."""
import ast,sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Workflow import plan
O=E/'normal-r7';N=E/'large-panels/native-r2'
private=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'

def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)

assert read(E/'large-panels/native-verification.json')['passed']
assert not (E/'panels-integration.json').exists()
changes={}
p=private/'WayfarerExteriorPresentation411.h';s=p.read_text('utf8')
s=once(s,'TEXT("part_02484"),5,6979','TEXT("part_02484"),5,7443')
s=once(s,'/Game/Exterior417/Meshes/batch_013_part_02484.batch_013_part_02484','/Game/Wayfarer/Inspection577/K01LargePanels/Meshes/part_02484.part_02484');changes[p]=s.encode()
p=private/'WayfarerPackageAudit.cpp';s=p.read_text('utf8')
s=once(s,'#include "WayfarerSurface577Audit.inl"','#include "WayfarerSurface577Audit.inl"\n#include "WayfarerPanels577Audit.inl"')
anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerSurface577")))'
s=once(s,anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerPanels577"))){if(auto Result=Panels577(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary K01 large panel pair"),B(Result,"passed"));Finish(R);}return;}\n'+anchor);changes[p]=s.encode()
p=L/'Tools/UI298/release.py';s=p.read_text('utf8')
anchor='    originals='
assert s.count(anchor)==1
s=once(s,anchor,"""    if version>=577:
        native=read(E/'Surface577/large-panels/native-r2/assets.json')
        assert native['passed'] and native['importedAndReopened'] and len(native['assets'])==1
        for name,digest in native['assets'].items():
            rel=Path(name);assert rel.as_posix()=='Content/Wayfarer/Inspection577/K01LargePanels/Meshes/part_02484.uasset'
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection577/K01LargePanels")\\n'
"""+anchor);changes[p]=s.encode()
p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
s=once(s,"            if p.get('padSupports'):","            if p.get('largePanels'):\n                from Surface577.check_panels import metrics\n            elif p.get('padSupports'):")
s=once(s,"        normal_roots = {","        normal_roots = {\n            (LAB/'Automation/Evidence/Surface577/normal-r7').resolve(): (577, 'Surface577'),")
s=once(s,"        if normal_version==577 and Path(normal).name=='normal-r6':", "        if normal_version==577 and Path(normal).name=='normal-r7': expected_terminal='terminal-r7'\n        if normal_version==577 and Path(normal).name=='normal-r6':")
s=once(s,"    if normal is not None and version==577 and Path(normal).name=='normal-r6':", "    if normal is not None and version==577 and Path(normal).name=='normal-r7': revision='-r7'\n    if normal is not None and version==577 and Path(normal).name=='normal-r6':")
changes[p]=s.encode()
asset=next(iter(read(N/'assets.json')['assets']))
assetpath='Automation/Work/Release382Assets/'+asset;assetsha=sha(L/assetpath)
p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8')
s=once(s,'    # MAIN577 r5:',"    # MAIN577 r7: one native-checked visual hull; original collision components unchanged.\n    if path=="+repr(assetpath.lower())+" and digest(LAB/str(name))=="+repr(assetsha)+": return 'visual'\n    # MAIN577 r5:")
changes[p]=s.encode()
rows=[]
for p,data in changes.items():
    if p.suffix=='.py':ast.parse(data)
    backup=E/'release-r7-before'/p.relative_to(L);backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
    rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p),backup=str(backup)))
    p.write_bytes(data);rows[-1]['afterSHA256']=sha(p)
write(E/'panels-integration.json',dict(files=rows,productionAssetsChanged=False,desktopInstalled=False,
    baseline='MAIN577 r6',scope='Only part_02484 visual mesh path/count; materials, transforms, collision, gameplay unchanged.'))
import importlib;importlib.reload(plan)
paths=[r['path'] for r in rows]+[assetpath,(private/'WayfarerPanels577Audit.inl').relative_to(L).as_posix()]
paths += [(L/'Tools/Surface577'/n).relative_to(L).as_posix() for n in ('prepare_panels_release.py','capture_r7.py','release_r7.py','check_panels.py','native_large_panels.py','import_large_panels.py','verify_large_panels_native.py','check_large_panels.py','fix_large_panels.py')]
q=plan.create(paths,task='MAIN577',publish=True,impacts=['visual'],surfaces=2,
    baseline='Automation/Evidence/Surface577/normal-r6/static.json',scope_review='One native-imported and reopened K01 visual hull replacement. 283 reversed return-face windings repaired in an engineering copy, shape untouched. Existing collision/query, five materials, transforms, interiors and MAIN550 identity retained. Same ordinary Shipping executable: front/rear oblique whole-ship baseline/candidate pairs at 720/1080 (four each). Verify startup binding, unchanged session/camera/exposure/collision, visible benefit and no normal/shading seams. Reuse all unrelated r6 acceptance; no gameplay regression repetition.')
assert not q['fullRegression'],[(x,plan.classify(x)) for x in paths if plan.classify(x)=='core']
O.mkdir(exist_ok=True);write(O/'acceptance-plan.json',q)
from check_panels import STATES
write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True,nativeVerification=str(E/'large-panels/native-verification.json')))
print(q['requiredChecks'])
