"""MAIN582: the verified MAIN579 RockC candidate, layered on desktop MAIN581."""
import ast,importlib,json,hashlib,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/RockC579';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
from RockC579.check_frames import metrics,STATES
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def edit(p,a,b):
 s=p.read_text('utf8');assert s.count(a)==1,(p,a)
 backup=E/'release-before'/p.relative_to(L);assert not backup.exists();backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
 s=s.replace(a,b,1)
 if p.suffix=='.py':ast.parse(s)
 p.write_bytes(s.encode());return p.relative_to(L).as_posix()
assert not O.exists() and read(E/'native-verification.json')['passed']
native=read(E/'native-r2/assets.json');assets=native['assets'];assert len(assets)==3
for n,h in assets.items():assert sha(L/'Automation/Work/Release382Assets'/n)==h and not (L/n).exists()
R=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';paths=[]
p=R/'WayfarerOuterArt.cpp'
paths.append(edit(p,'auto Mesh=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/World428/Finish568/Meshes/")+Original->GetStaticMesh()->GetName()));',
 'const FString VisualRoot=Number==5?TEXT("/Game/World428/RockC579/Meshes/"):TEXT("/Game/World428/Finish568/Meshes/");\n        auto Mesh=LoadObject<UStaticMesh>(nullptr,*(VisualRoot+Original->GetStaticMesh()->GetName()));'))
pins={paths[-1]:sha(p)}
p=R/'WayfarerRockC579Audit.inl';assert not p.exists();p.write_bytes((L/'Tools/RockC579/observer.inl').read_bytes());paths.append(p.relative_to(L).as_posix())
p=R/'WayfarerPackageAudit.cpp';a='#include "WayfarerStarMap581Audit.inl"';paths.append(edit(p,a,a+'\n#include "WayfarerRockC579Audit.inl"'))
s=p.read_text('utf8');a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerStarMap581")))';assert s.count(a)==1
s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRockC579"))){if(auto Result=RockC579(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary private RockC"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);p.write_bytes(s.encode())
p=L/'Tools/UI298/release.py'
stage='''    if version>=582:
        rock=read(E/'RockC579/native-r2/assets.json')
        assert rock['passed'] and rock['importedAndReopened'] and len(rock['assets'])==3
        for name,digest in rock['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','RockC579')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/World428/RockC579")\\n'
'''
paths.append(edit(p,'    originals={f:f.read_bytes() if f.exists() else None for f in changes}',stage+'    originals={f:f.read_bytes() if f.exists() else None for f in changes}'))
p=L/'Tools/Session370/capture.py'
changes=[('        if phase==108 and r.get("baseVersion")==581:', '        if phase==108 and r.get("baseVersion")==582:\n            from RockC579.check_frames import metrics\n            metrics(p)\n        elif phase==108 and r.get("baseVersion")==581:'),('def campaign_flags(version):', 'def campaign_flags(version):\n    if version==582:return ["-WayfarerRockC579"]'),('        normal_roots = {','        normal_roots = {\n            (LAB/"Automation/Evidence/RockC579/normal").resolve(): (582,"RockC579"),'),('569,570,571,576,577,578,580,581) else {125','569,570,571,576,577,578,580,581,582) else {125')]
backup=E/'release-before'/p.relative_to(L);assert not backup.exists();backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes());s=p.read_text('utf8')
for a,b in changes:assert s.count(a)==1,a;s=s.replace(a,b,1)
ast.parse(s);p.write_bytes(s.encode());paths.append(p.relative_to(L).as_posix())
pins.update({'Automation/Work/Release382Assets/'+n:h for n,h in assets.items()})
p=L/'Tools/Workflow/plan.py';anchor='    # MAIN578: exact native-verified geometry; only natural UV/private materials changed.'
paths.append(edit(p,anchor,'    # MAIN582: one exact native-verified private RockC visual; unchanged original query.\n    rock582='+repr({n.lower():h for n,h in pins.items()})+"\n    if path in rock582 and digest(LAB/str(name))==rock582[path]: return 'visual'\n"+anchor))
importlib.reload(plan)
paths+=list(pins)+[p.relative_to(L).as_posix() for p in (L/'Tools/RockC579').glob('*.py')]+['Tools/RockC579/observer.inl']
q=plan.create(sorted(set(paths)),task='MAIN582',publish=True,impacts=['visual'],surfaces=1,baseline='Automation/Evidence/StarMap581/normal/static.json',scope_review='Exactly one RockC visible component: persisted 320 triangles, normals, bounds and slot unchanged, only UV0/TBN and private material/macro texture. Query/collision retained; shared rocks and 61 environment instances unchanged. One ordinary hub-mine run, natural arrival, fixed same-pose approach before/after pair per resolution; unchanged UI/flight/economy acceptance reused. No production asset or desktop promotion until visual improvement confirmed.')
assert not q['fullRegression'],[(n,plan.classify(n)) for n in paths if plan.classify(n)=='core']
write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
try:metrics(read(L/'Automation/Evidence/RockMaterial578/terminal/shipping/720/phase-108.json')['presentationMetrics'])
except AssertionError:negative=True
else:raise AssertionError('Mother-rock observer cannot validate a different RockC component')
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True,wrongComponentReceiptRejected=negative,nativeVerificationSHA256=sha(E/'native-verification.json')))
write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],wrongComponentReceiptRejected=negative))
write(O/'cpu.json',dict(read(E/'native-verification.json'),sourceHashes=q['sourceHashes']))
write(E/'release-integration.json',dict(task='MAIN582',paths=paths,privateAssets=assets,productionAssetsChanged=False,desktopInstalled=False,previousDesktop='MAIN581'))
block='''## MAIN582 · 单块 RockC 去条带原生接入与实拍（Codex，2026-11-16）

接续MAIN577美术目标，基线为刚发布的MAIN581三维星图。MAIN579作者candidate-rockc-p1已冻结（cdcb2ea0，26文件含清单），范围检查与隔离导入/重开已过：320三角，顶点与法线不变，导入位置误差0.000489cm、UV误差3.67e-8、最小法线方向点积0.999986。仅UV0/TBN及私有宏观图/实例变更，MAIN578父材质和三张照片纹理复用。UE5.8参数setter返回值异常已以真实getter和重开读值核实，不放宽参数断言；native-r1失败证据保留，native-r2成功复用首轮贴图。

只对belt_mine/005/finish568选择RockC579私有网格；原query、其它岩体、61个环境实例、母岩、灯光/曝光不动。普通客户端按原航路自然进近，只在同位前后成对时暂停模拟，每档两张。720明确无收益则停，不强拍1080；通过才复制三个私有资产并更新桌面MAIN582。个人档未访问，Unity/作者冻结包不动，MAIN581程序回退保留。复用已过的星图、经济、维修与航路规则检查。

本轮不重派Claude既有RockC与备用共用范围表，不为等待实拍再出样板。下一项仅根据新实拍中确实可见且未收口的问题确定。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN581 · 可旋转三维星图（Codex，2026-11-16）',block,identity='## MAIN582 · 单块 RockC 去条带原生接入与实拍')
print(q['requiredChecks'])
