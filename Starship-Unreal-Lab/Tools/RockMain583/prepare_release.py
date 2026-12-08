"""MAIN584 ordinary single RockMain comparison, based on installed MAIN582."""
import ast, importlib, json, hashlib, sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/RockMain583';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
from RockMain583.check_frames import metrics,STATES
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def edit(p,changes):
 s=p.read_text('utf8');backup=E/'release-before'/p.relative_to(L);assert not backup.exists()
 for a,b in changes:assert s.count(a)==1,(p,a);s=s.replace(a,b,1)
 if p.suffix=='.py':ast.parse(s)
 backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes());p.write_bytes(s.encode())
 return p.relative_to(L).as_posix()
assert not O.exists() and read(E/'native-verification.json')['passed']
assets=read(E/'native-r1/assets.json')['assets'];assert len(assets)==3
for n,h in assets.items():assert sha(L/'Automation/Work/Release382Assets'/n)==h and not (L/n).exists()
R=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';paths=[]
p=R/'WayfarerOuterArt.cpp'
a='const FString VisualRoot=Number==5?TEXT("/Game/World428/RockC579/Meshes/"):TEXT("/Game/World428/Finish568/Meshes/");'
b='const FString VisualRoot=Number==5?TEXT("/Game/World428/RockC579/Meshes/"):Number==7?TEXT("/Game/World428/RockMain583/Meshes/"):TEXT("/Game/World428/Finish568/Meshes/");'
paths.append(edit(p,[(a,b)]));pins={paths[-1]:sha(p)}
p=R/'WayfarerRockMain583Audit.inl';assert not p.exists();p.write_bytes((L/'Tools/RockMain583/observer.inl').read_bytes());paths.append(p.relative_to(L).as_posix())
p=R/'WayfarerPackageAudit.cpp';a='#include "WayfarerRockC579Audit.inl"'
branch='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRockC579")))'
paths.append(edit(p,[(a,a+'\n#include "WayfarerRockMain583Audit.inl"'),(branch,
 '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRockMain583"))){if(auto Result=RockMain583(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary private RockMain"),B(Result,"passed"));Finish(R);}return;}\n'+branch)]))
p=L/'Tools/UI298/release.py'
stage='''    if version>=584:
        rock=read(E/'RockMain583/native-r1/assets.json')
        assert rock['passed'] and rock['importedAndReopened'] and len(rock['assets'])==3
        for name,digest in rock['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','RockMain583')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/World428/RockMain583")\\n'
'''
a='    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
paths.append(edit(p,[(a,stage+a)]))
p=L/'Tools/Session370/capture.py'
paths.append(edit(p,[
 ('        if phase==108 and r.get("baseVersion")==582:', '        if phase==108 and r.get("baseVersion")==584:\n            from RockMain583.check_frames import metrics\n            metrics(p)\n        elif phase==108 and r.get("baseVersion")==582:'),
 ('def campaign_flags(version):','def campaign_flags(version):\n    if version==584:return ["-WayfarerRockMain583"]'),
 ('        normal_roots = {','        normal_roots = {\n            (LAB/"Automation/Evidence/RockMain583/normal").resolve(): (584,"RockMain583"),'),
 ('569,570,571,576,577,578,580,581,582) else {125','569,570,571,576,577,578,580,581,582,584) else {125')]))
pins.update({'Automation/Work/Release382Assets/'+n:h for n,h in assets.items()})
p=L/'Tools/Workflow/plan.py';a='    # MAIN582: one exact native-verified private RockC visual; unchanged original query.'
paths.append(edit(p,[(a,'    # MAIN584: exact single RockMain UV/private material; original query retained.\n    rock584='+repr({n.lower():h for n,h in pins.items()})+"\n    if path in rock584 and digest(LAB/str(name))==rock584[path]: return 'visual'\n"+a)]))
importlib.reload(plan)
paths+=list(pins)+[p.relative_to(L).as_posix() for p in (L/'Tools/RockMain583').glob('*.py')]+['Tools/RockMain583/observer.inl']
q=plan.create(sorted(set(paths)),task='MAIN584',publish=True,impacts=['visual'],surfaces=1,baseline='Automation/Evidence/RockC579/normal/static.json',scope_review='Single belt_mine/007 visual only. Native 1280 triangles, normals, bounds, slot preserved; UV0/TBN, one private macro/MI. Original query and all other assets including accepted RockC/mother rock and 61 environment instances remain. One ordinary natural hub-mine trip, fixed same-pose approach pair per resolution. Early720 rejection stops1080. Reuse unchanged star map/navigation/economy/repair checks; no production/private assets or desktop promotion until visible gain accepted.')
assert not q['fullRegression'],[(n,plan.classify(n)) for n in paths if plan.classify(n)=='core']
write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
old=(L/'Automation/Evidence/RockC579/terminal/shipping/720/phase-108.json').read_bytes()
try:metrics(json.loads(old.decode('utf-16'))['presentationMetrics'])
except AssertionError:negative=True
else:raise AssertionError('Old RockC receipt accepted as new RockMain observation')
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True,wrongComponentReceiptRejected=negative,nativeVerificationSHA256=sha(E/'native-verification.json')))
write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],wrongComponentReceiptRejected=negative))
write(O/'cpu.json',dict(read(E/'native-verification.json'),sourceHashes=q['sourceHashes']))
write(E/'release-integration.json',dict(task='MAIN584',paths=paths,privateAssets=assets,productionAssetsChanged=False,desktopInstalled=False,previousDesktop='MAIN582'))
block='''## MAIN584 · RockMain 单件普通客户端验收（Codex，2026-11-16）

MAIN583冻结候选989e1c27已交，原阻塞解除。25条哈希/26文件含清单一致，仅UV0/TBN变更；1280面/642顶点/法线/槽保持。隔离导入与第二进程重开通过，逐三角位置最大误差0.001099cm在float32量级内，UV误差4.43e-8，法线方向点积至少0.999982。复用MAIN578父材质/照片图；新增私有网格、MI与1K宏观图，约1.33MiB。包内“base below .5”与实际.564不符，属说明勘误，不改数值、不要求重包。

工程只选belt_mine/007/finish568新可见网格，原query和其它资产（含已验RockC、母岩、61环境实例）保持。原航路、同位对照每档两图，720无明显收益即停；有收益才1080与桌面MAIN584。基线MAIN582；不重跑星图/经济/维修/导航旧检查，不动个人档、Unity、冻结包。回执与过程在RockMain583。

作者备用RockB：进近被遮、泊位仅灰色细弧，当前两机位没有制作价值，不派新材质。原生、普通实拍未全部结束前不宣称安装通过；CPU约0.4%画面局部改善需实拍确认。当前Claude无小返修/重渲/重包任务，后续范围按本轮实际画面确定。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN583 · 单块 RockMain',block,identity='## MAIN584 · RockMain 单件普通客户端验收')
print(q['requiredChecks'])
