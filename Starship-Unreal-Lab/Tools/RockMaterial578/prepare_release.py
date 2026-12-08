"""Stage only the reviewed UV/material and two paired ordinary-client views."""
import ast,copy,importlib,json,hashlib,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/RockMaterial578';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,indent=2)+'\n').encode())
def once(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
assert not O.exists() and read(E/'native-verification.json')['passed']
assets=read(E/'native-r3/assets.json')['assets'];assert len(assets)==7
assembly=read(L/'Content/World428/Data/assembly.json');updated=copy.deepcopy(assembly)
row=next(x for x in updated['pieces'] if x['id']=='belt_mine/foundation574/rock00')
assert row['asset']=='/Game/World428/Foundation574/Meshes/SM_W14_MotherRock'
row['asset']='/Game/World428/RockMaterial578/Meshes/SM_W14_MotherRock'
assert sum(a!=b for a,b in zip(assembly['pieces'],updated['pieces']))==1
write(E/'assembly-candidate.json',updated)
R=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';changes={}
s=(L/'Tools/Surface577/observer.inl').read_text('utf8').replace('Map Surface577(', 'Map RockMaterial578(').replace('/Game/World428/Surface577/Meshes/','/Game/World428/RockMaterial578/Meshes/')
s=once(s,'{"normalEntry",ActionsDone}','{"rockMaterial578",true},{"normalEntry",ActionsDone}')
changes[R/'WayfarerRockMaterial578Audit.inl']=s.encode()
p=R/'WayfarerPackageAudit.cpp';s=p.read_text('utf8')
s=once(s,'#include "WayfarerSternSurface577Audit.inl"','#include "WayfarerSternSurface577Audit.inl"\n#include "WayfarerRockMaterial578Audit.inl"')
anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerSternSurface577")))'
s=once(s,anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRockMaterial578"))){if(auto Result=RockMaterial578(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary two-scale mother rock"),B(Result,"passed"));Finish(R);}return;}\n'+anchor)
changes[p]=s.encode()
p=L/'Tools/UI298/release.py';s=p.read_text('utf8')
stage='''    if version==578:
        rock=read(E/'RockMaterial578/native-r3/assets.json')
        assert rock['passed'] and len(rock['assets'])==7
        for name,digest in rock['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','RockMaterial578')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[HOST/'Content/World428/Data/assembly.json']=(E/'RockMaterial578/assembly-candidate.json').read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/World428/RockMaterial578")\\n'
'''
s=once(s,'    originals={f:f.read_bytes() if f.exists() else None for f in changes}',stage+'    originals={f:f.read_bytes() if f.exists() else None for f in changes}')
s=once(s,"packaged=inspect(root,OUT/'packaged-world',LAB/'Content/World428/Data/assembly.json')","packaged=inspect(root,OUT/'packaged-world',E/'RockMaterial578/assembly-candidate.json' if version==578 else LAB/'Content/World428/Data/assembly.json')")
changes[p]=s.encode()
p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
s=once(s,"        elif phase==108 and r.get('baseVersion')==577:","        elif phase==108 and r.get('baseVersion')==578:\n            from RockMaterial578.check_frames import metrics\n            metrics(p)\n            previous=None\n        elif phase==108 and r.get('baseVersion')==577:")
s=once(s,"def campaign_flags(version):","def campaign_flags(version):\n    if version==578:return ['-WayfarerRockMaterial578']")
s=once(s,'        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/RockMaterial578/normal').resolve(): (578, 'RockMaterial578'),")
s=once(s,'569,570,571,576,577) else {125','569,570,571,576,577,578) else {125')
changes[p]=s.encode()
pins={'Automation/Work/Release382Assets/'+n:h for n,h in assets.items()}
pins['Automation/Evidence/RockMaterial578/assembly-candidate.json']=sha(E/'assembly-candidate.json')
p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8')
s=once(s,'    # MAIN577 r10:',"    # MAIN578: exact native-verified geometry; only natural UV/private materials changed.\n    rock578="+repr({n.lower():h for n,h in pins.items()})+"\n    if path in rock578 and digest(LAB/str(name))==rock578[path]: return 'visual'\n    # MAIN577 r10:")
changes[p]=s.encode()
rows=[]
for p,data in changes.items():
    if p.suffix=='.py':ast.parse(data)
    backup=None
    if p.exists():
        backup=E/'release-before'/p.relative_to(L);assert not backup.exists()
        backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
    rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if p.exists() else None,backup=str(backup) if backup else None))
    p.write_bytes(data);rows[-1]['afterSHA256']=sha(p)
write(E/'integration.json',dict(files=rows,productionAssetsChanged=False,desktopInstalled=False))
check=(L/'Tools/Surface577/check.py').read_text('utf8').replace('/Game/World428/Surface577/Meshes/','/Game/World428/RockMaterial578/Meshes/')
p=L/'Tools/RockMaterial578/check_frames.py';assert not p.exists();p.write_bytes(check.encode())
capture=(L/'Tools/Surface577/capture.py').read_text('utf8').replace("Evidence/Surface577'","Evidence/RockMaterial578'").replace('from Surface577.check import STATES','from RockMaterial578.check_frames import STATES')
p=L/'Tools/RockMaterial578/capture.py';assert not p.exists();p.write_bytes(capture.encode())
importlib.reload(plan)
paths=list(pins)+[x['path'] for x in rows]+[p.relative_to(L).as_posix() for p in (L/'Tools/RockMaterial578').glob('*.py')]
q=plan.create(paths,task='MAIN578',publish=True,impacts=['visual'],surfaces=2,
 baseline='Automation/Evidence/Surface577/normal-r10/static.json',
 scope_review='One exact 9920-triangle mother rock: natural-slot UV/TBN and private two-scale photo/macro material only. No geometry/normal/slot/collision/cut-face/light changes. Native reopen and per-corner readback passed. Ordinary unchanged hub-mine route gives two same-pose before/after pairs per resolution. 720 first, stop on no benefit; 1080 only on improvement. No repeated hull/economy/repair/UI tests. Production and desktop remain r10 until visual acceptance.')
assert not q['fullRegression'],[(p,plan.classify(p)) for p in paths if plan.classify(p)=='core']
O.mkdir();write(O/'acceptance-plan.json',q)
states=[v+'-'+s for v in ('near-exterior','berth-wide') for s in ('before','after')]
write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True,nativeVerification=str(E/'native-verification.json')))
block='''MAIN578 工程接入 N578-03：第一版candidate-material-rebuild-p0已冻结（清单SHA db46843c），30条内容哈希一致；独立范围检查证明原9920面顶点/法线/槽/元数据不变，自然面UV/TBN可变，4457切削面逐角UV/TBN保持。四张纹理和七采样私有父材质已在隔离宿主生成，原生导入及重开均通过，UV误差1.17e-7、位置误差0.00312cm在该600m资产float32界内；原法线方向点积>=0.999978。宏观RGBA用BC7线性保alpha，照片DX法线不翻绿；全精度UV避免1260m图集高倍率采样的半精度误差。复用现装500cm私有自阴影偏置，灯光/曝光不改。

本方材质图首轮无名输入针脚和第二轮Python属性读取失配已修正；已保存贴图/材质复用，失败日志留存，不计作者尝试。CPU图较少皱褶且裂隙变稀疏，但靠泊收益温和，不能替代实拍。现准备MAIN578普通客户端720两组同位对照，明确失败就不拍1080；没有实拍通过或桌面更新。个人档/Unity/作者冻结包/正式资产与装配仍不动。
'''
for doc in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(doc,'## MAIN577 · 正常视距去除橡皮泥感：母岩断裂与设备接合样段（Codex，2026-11-15）',block,identity='MAIN578 工程接入 N578-03：')
print(q['requiredChecks'])
