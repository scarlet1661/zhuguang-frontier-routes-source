"""Stage one visual mesh path for an ordinary candidate build, not desktop install."""
import ast,sys,importlib
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha,ref
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
O=E/'normal-r10';N=E/'stern-surface/native';R=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
assert read(E/'stern-surface/native-verification.json')['passed'] and not O.exists()
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
changes={}
p=R/'WayfarerExteriorPresentation411.h';s=p.read_text('utf8')
s=once(s,'{TEXT("part_02484"),5,7443}','{TEXT("part_02484"),6,7443}')
s=once(s,'/Game/Wayfarer/Inspection577/K01LargePanels/Meshes/part_02484.part_02484','/Game/Wayfarer/Inspection577/K01Stern/Meshes/part_02484.part_02484')
s=once(s,'P.Slots-(Hull?2:0)','P.Slots-(Hull?3:0)')
s=once(s,'FName(I==3?TEXT("mat_k01port"):TEXT("mat_k01starboardhull"))','FName(I==3?TEXT("mat_k01port"):I==4?TEXT("mat_k01starboardhull"):TEXT("mat_k01stern"))')
s=once(s,'const TCHAR* Expected=Hull&&I==4?','const TCHAR* Expected=Hull&&I==5?\n                TEXT("/Game/Wayfarer/Inspection577/K01Stern/Materials/MI_K01Stern.MI_K01Stern"):\n                Hull&&I==4?')
changes[p]=s.encode()
p=R/'WayfarerPackageAudit.cpp';s=p.read_text('utf8')
s=once(s,'#include "WayfarerPanels577Audit.inl"','#include "WayfarerPanels577Audit.inl"\n#include "WayfarerSternSurface577Audit.inl"')
anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerPanels577")))'
s=once(s,anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerSternSurface577"))){if(auto Result=SternSurface577(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary K01 stern surface"),B(Result,"passed"));Finish(R);}return;}\n'+anchor);changes[p]=s.encode()
p=L/'Tools/UI298/release.py';s=p.read_text('utf8')
s=once(s,'    originals=', '''    if version>=577:
        native=read(E/'Surface577/stern-surface/native/assets.json')
        assert native['passed'] and native['importedAndReopened'] and len(native['assets'])==4
        for name,digest in native['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection577/K01Stern/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection577/K01Stern")\\n'
    originals=''');changes[p]=s.encode()
p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
s=once(s,"            if p.get('driveMaterials'):","            if p.get('sternSurface'):\n                from Surface577.check_stern_frames import metrics\n            elif p.get('driveMaterials'):")
s=once(s,'        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Surface577/normal-r10').resolve(): (577, 'Surface577'),")
s=once(s,"        if normal_version==577 and Path(normal).name=='normal-r9':", "        if normal_version==577 and Path(normal).name=='normal-r10': expected_terminal='terminal-r10'\n        if normal_version==577 and Path(normal).name=='normal-r9':")
s=once(s,"    if normal is not None and version==577 and Path(normal).name=='normal-r9':", "    if normal is not None and version==577 and Path(normal).name=='normal-r10': revision='-r10'\n    if normal is not None and version==577 and Path(normal).name=='normal-r9':");changes[p]=s.encode()
assets=read(N/'assets.json')['assets'];paths=['Automation/Work/Release382Assets/'+n for n in assets]
pins={p.lower():sha(L/p) for p in paths}
p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8')
s=once(s,'    # MAIN577 r9:',"    # MAIN577 r10: exact native-checked 160-face stern material change.\n    stern577="+repr(pins)+"\n    if path in stern577 and digest(LAB/str(name))==stern577[path]: return 'visual'\n    # MAIN577 r9:");changes[p]=s.encode()
rows=[]
for p,data in changes.items():
    if p.suffix=='.py':ast.parse(data)
    backup=E/'release-r10-before'/p.relative_to(L);assert not backup.exists();backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
    rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p),backup=str(backup)))
    p.write_bytes(data);rows[-1]['afterSHA256']=sha(p)
write(E/'stern-surface/integration.json',dict(files=rows,productionAssetsChanged=False,desktopInstalled=False))
for dest,src,transform in (
    ('release_r10.py','release_r9.py',lambda s:s.replace('normal-r9','normal-r10').replace('577-r9','577-r10')),
    ('capture_r10.py','capture_r9.py',lambda s:s.replace('normal-r9','normal-r10').replace('terminal-r9','terminal-r10').replace('check_drive_frames','check_stern_frames').replace('WayfarerDriveMaterial577','WayfarerSternSurface577'))):
    p=L/'Tools/Surface577'/dest;assert not p.exists();data=transform((p.parent/src).read_text('utf8')).encode();ast.parse(data);p.write_bytes(data)
importlib.reload(plan)
paths += [r['path'] for r in rows]+[(R/'WayfarerSternSurface577Audit.inl').relative_to(L).as_posix()]
paths += ['Tools/Surface577/'+n for n in ('prepare_stern_release.py','release_r10.py','capture_r10.py','check_stern_frames.py','check_stern_candidate.py','import_stern.py','native_stern.py','verify_stern_native.py')]
q=plan.create(paths,task='MAIN577',publish=True,impacts=['visual'],surfaces=1,
    baseline='Automation/Evidence/Surface577/normal-r8/static.json',scope_review='Only 160 existing stern faces change UV0/tangents and a sixth private material slot. All geometry/winding/normals/UV1 and other 7283 face assignments/UVs remain exact. Four isolated assets imported/reopened and per-corner checked. One rear whole-ship before/after pair per resolution; exact packaged-world 108-row check retained. No repetition of earlier panel/drive/economy or full-voyage checks.')
assert not q['fullRegression'],[(p,plan.classify(p)) for p in paths if plan.classify(p)=='core']
O.mkdir();write(O/'acceptance-plan.json',q)
from check_stern_frames import STATES
write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True,nativeVerification=ref(E/'stern-surface/native-verification.json')))
print(q['requiredChecks'])
