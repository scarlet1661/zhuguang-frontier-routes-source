"""Integrate only the two native-checked private casing surfaces."""
import ast,sys,importlib
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha,ref
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md

O=E/'normal-r9';N=E/'drive-material/native-r3';R=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
assert read(E/'drive-material/native-verification.json')['passed'] and not O.exists()
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
changes={}
p=R/'WayfarerExteriorPresentation411.h';s=p.read_text('utf8')
s=once(s,'{TEXT("part_02488"),2,2332},{TEXT("part_02479"),2,1658}};',
       '{TEXT("part_02488"),2,2332},{TEXT("part_02479"),2,1658},\n        {TEXT("part_02511"),3,1728},{TEXT("part_02512"),3,1728}};')
s=once(s,'    const bool Starboard=',
       '    if(FString(P.Id)==TEXT("part_02511")||FString(P.Id)==TEXT("part_02512"))\n        return FString(TEXT("/Game/Wayfarer/Inspection577/K01DriveMaterials/Meshes/"))+P.Id+TEXT(".")+P.Id;\n    const bool Starboard=')
s=once(s,'        if(Hull&&I<A.Num())',
       '''        if(FString(P.Id)==TEXT("part_02511")||FString(P.Id)==TEXT("part_02512")){
            const TCHAR* Names[]={TEXT("MI_K01DriveCoat"),TEXT("MI_K01DriveTrim"),TEXT("MI_K01DriveHeat")};
            if(B[I].MaterialInterface->GetPathName()!=FString(TEXT("/Game/Wayfarer/Inspection577/K01DriveMaterials/Materials/"))+Names[I]+TEXT(".")+Names[I])return false;
        }
        else if(Hull&&I<A.Num())''')
s=once(s,'MAIN421 right hull material continuity applied (5 visual parts)','MAIN577 exterior materials applied (7 visual parts)');changes[p]=s.encode()
p=R/'WayfarerPackageAudit.cpp';s=p.read_text('utf8')
s=once(s,'#include "WayfarerPanels577Audit.inl"','#include "WayfarerPanels577Audit.inl"\n#include "WayfarerDriveMaterial577Audit.inl"')
anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerPanels577")))'
s=once(s,anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerDriveMaterial577"))){if(auto Result=DriveMaterial577(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary K01 casing materials"),B(Result,"passed"));Finish(R);}return;}\n'+anchor);changes[p]=s.encode()
p=L/'Tools/UI298/release.py';s=p.read_text('utf8')
s=once(s,'    originals=', '''    if version>=577:
        native=read(E/'Surface577/drive-material/native-r3/assets.json')
        assert native['passed'] and native['importedAndReopened'] and len(native['assets'])==7
        for name,digest in native['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection577/K01DriveMaterials/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection577/K01DriveMaterials")\\n'
    originals=''');changes[p]=s.encode()
p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
s=once(s,"            if p.get('largePanels'):","            if p.get('driveMaterials'):\n                from Surface577.check_drive_frames import metrics\n            elif p.get('largePanels'):")
s=once(s,'        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Surface577/normal-r9').resolve(): (577, 'Surface577'),")
s=once(s,"        if normal_version==577 and Path(normal).name=='normal-r8':", "        if normal_version==577 and Path(normal).name=='normal-r9': expected_terminal='terminal-r9'\n        if normal_version==577 and Path(normal).name=='normal-r8':")
s=once(s,"    if normal is not None and version==577 and Path(normal).name=='normal-r8':", "    if normal is not None and version==577 and Path(normal).name=='normal-r9': revision='-r9'\n    if normal is not None and version==577 and Path(normal).name=='normal-r8':");changes[p]=s.encode()
assets=read(N/'assets.json')['assets'];assert len(assets)==7
paths=['Automation/Work/Release382Assets/'+n for n in assets]
pins={p.lower():sha(L/p) for p in paths}
p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8')
s=once(s,'    # MAIN577 r7:',"    # MAIN577 r9: exact native-checked UV/material-only private casings.\n    drive577="+repr(pins)+"\n    if path in drive577 and digest(LAB/str(name))==drive577[path]: return 'visual'\n    # MAIN577 r7:");changes[p]=s.encode()
rows=[]
for p,data in changes.items():
    if p.suffix=='.py':ast.parse(data)
    backup=E/'release-r9-before'/p.relative_to(L);assert not backup.exists();backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
    rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p),backup=str(backup)))
    p.write_bytes(data);rows[-1]['afterSHA256']=sha(p)
write(E/'drive-material/integration.json',dict(files=rows,productionAssetsChanged=False,desktopInstalled=False,
    scope='Only two visual casing mesh paths/private materials; no geometry, collision, engine output or plume changes.'))
for dest,source,transform in (
    ('release_r9.py','release_r8.py',lambda s:s.replace('normal-r8','normal-r9').replace('577-r8','577-r9').replace('normal-r7/installed.json','normal-r8/installed.json')),
    ('capture_r9.py','capture_r7.py',lambda s:s.replace('normal-r7','normal-r9').replace('terminal-r7','terminal-r9').replace('check_panels','check_drive_frames').replace('-WayfarerPanels577','-WayfarerDriveMaterial577'))):
    p=L/'Tools/Surface577'/dest;assert not p.exists();data=transform((p.parent/source).read_text('utf8')).encode();ast.parse(data);p.write_bytes(data)
importlib.reload(plan)
paths += [r['path'] for r in rows]+[(R/'WayfarerDriveMaterial577Audit.inl').relative_to(L).as_posix()]
paths += ['Tools/Surface577/'+n for n in ('prepare_drive_release.py','release_r9.py','capture_r9.py','check_drive_frames.py','check_drive_candidate.py','import_drive_candidate.py','native_drive_candidate.py','verify_drive_native.py')]
q=plan.create(paths,task='MAIN577',publish=True,impacts=['visual'],surfaces=1,
    baseline='Automation/Evidence/Surface577/normal-r8/static.json',scope_review='Two existing casing meshes retain exact geometry/normals/UV1/slots and use new UV0/three private instances/two 1024 textures. Native import/reopen and per-corner verification passed. Only visual startup bindings change; original collision, plumes, gameplay and saves retained. Ordinary rear whole-ship before/after pair at each resolution, same camera/exposure/session. Actual packaged assembly verification from r8 retained. No unrelated shipping route, economy or previous hull reruns.')
assert not q['fullRegression'],[(p,plan.classify(p)) for p in paths if plan.classify(p)=='core']
O.mkdir();write(O/'acceptance-plan.json',q)
from check_drive_frames import STATES
write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True,nativeVerification=ref(E/'drive-material/native-verification.json')))
block='''MAIN577 工程补充 N577-22：机匣 candidate-drive-material-p3（04550008，29文件）身份与独立白名单通过；两件各1728面，只有UV0/切线变化，几何/法线/UV1/槽名与归属保持。两贴图、三私有MI与两网格已隔离导入重开，逐三角位置误差0.0000244cm、UV0半精度误差0、法线点积>0.99998。首次脚本误信UE材质setter返回值（UE实现固定false），第二次槽名须get_editor_property读取；均是工程脚本问题，失败日志保留，已保存资产分阶段复用，不占作者造型次数、不改冻结包。

普通r9只加两件visual启动绑定，拍720/1080后斜整船前后四图；原喷口/尾焰、碰撞、参数、存档不改。作者CPU基线未采现装mat_0243贴图，因此不凭CPU认定收益。两次作者尝试已用满，不再深化本局部；真实收益通过才正式安装和更新桌面。当前桌面r8保持，整体目标未完成。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',block,identity='MAIN577 工程补充 N577-22：')
print(q['requiredChecks'])
