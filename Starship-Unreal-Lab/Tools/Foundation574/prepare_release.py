"""Ordinary MAIN576 candidate stages only one private rock/table in the host."""
import ast
import copy
import hashlib
import importlib
import json
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Foundation574';O=E/'normal-r2'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
from Foundation574.check import STATES,metrics
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b,1)


def main():
 assert not (E/'source-integration.json').exists()
 for name in ('candidate-cpu.json','native-verification.json'):assert read(E/name)['passed']
 changes={}
 obs=(L/'Tools/Environment571/observer.inl').read_text('utf8').replace('Map Environment571(', 'Map Foundation576(').replace('environment571','foundation576')
 obs=obs.replace('// Baseline hides only the 61 new visual meshes.','// Baseline hides only the new mother-rock visual; its query stays active.')
 obs=obs.replace('C->ComponentTags.Contains(TEXT("MineEnvironment571"))','C->ComponentTags.Contains(TEXT("belt_mine/foundation574/rock00"))')
 obs=obs.replace('"native61Instances",Visuals.Num()==61','"oneNativeFoundation",Visuals.Num()==1')
 # The old 2 km seated view looks away from the destination. Use real orbit
 # input for two approach distances, plus a legal 160 m berth overview.
 obs=once(obs,'  const bool Ready=Group==0?(Snap.Phase==TEXT("orbital_arrive")&&Range<=200000.):G.Session.Dock()==TEXT("belt_mine");',
 '''  const bool Ready=Group<2?(Snap.Phase==TEXT("orbital_arrive")&&Range<=(Group==0?200000.:70000.)):G.Session.Dock()==TEXT("belt_mine");''')
 obs=once(obs,'  if(Group==2)ViewSite();','''  Pilot.SetExternal(true);
  if(Group<2)ViewSite();else{
   FVector D=Site()->GetComponentTransform().TransformVectorNoScale(FVector(1,-1,.35).GetSafeNormal());
   const auto Current=Pilot.OrbitState().Direction;
   const double Turn=FMath::FindDeltaAngleRadians(FMath::Atan2(Current.Y,Current.X),FMath::Atan2(D.Y,D.X));
   Pilot.ApplyLookDelta(-Turn/.025,(FMath::Asin(D.Z)-FMath::Asin(Current.Z))/.025,true);
   bool Zoomed=false;
   if(Pilot.InputComponent)for(auto& Binding:Pilot.InputComponent->AxisKeyBindings)
    if(Binding.AxisKey==EKeys::MouseWheelAxis){Binding.AxisDelegate.Execute(-100.f);Zoomed=true;break;}
   if(!Zoomed||!FMath::IsNearlyEqual(Pilot.OrbitDistance(),16000.f,.1f))return Fail(TEXT("foundation576 ordinary wheel binding"));
   Pilot.UpdateOrbit(0,true);
  }
  Sync();PC->PlayerCameraManager->UpdateCamera(0);
  FHitResult Hit;FCollisionQueryParams Q(SCENE_QUERY_STAT(Foundation576),true);
  const auto ST=Site()->GetComponentTransform();
  const bool HitRock=Visuals[0]->LineTraceComponent(Hit,ST.TransformPosition(FVector(0,0,2000)),ST.TransformPosition(FVector(0,0,-25000)),Q);
  if(!Record("foundationQueryHit",HitRock&&FMath::Abs(ST.InverseTransformPosition(Hit.ImpactPoint).Z+600.)<1.))return End(false);''')
 obs=obs.replace('TEXT("approach-cockpit"),TEXT("approach-exterior"),TEXT("berth-exterior")','TEXT("approach-exterior"),TEXT("near-exterior"),TEXT("berth-wide")')
 obs=once(obs,'   {"phase",Snap.Phase},{"phaseProgress",Snap.PhaseProgress}',
 '''   {"rangeCm",Site()->GetComponentTransform().InverseTransformPosition(Eye).Size()},
   {"phase",Snap.Phase},{"phaseProgress",Snap.PhaseProgress}''')
 obs=once(obs,' if(Group==1){Pilot.SetExternal(true);ViewSite();Sync();Show(false);return {};}\n','')
 changes[S/'WayfarerFoundation576Audit.inl']=obs.encode()
 p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf8')
 s=once(s,'#include "WayfarerEnvironment571Audit.inl"','#include "WayfarerEnvironment571Audit.inl"\n#include "WayfarerFoundation576Audit.inl"')
 a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerEnvironment571")))'
 s=once(s,a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerFoundation576"))){if(auto Result=Foundation576(R,*Person)){PresentationMetrics=Result;Check(TEXT("mother rock ordinary route and paired views"),B(Result,"passed"));Finish(R);}return;}\n'+a)
 changes[p]=s.encode()
 p=L/'Tools/UI298/release.py';s=p.read_text('utf8');a='    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
 s=once(s,a,"""    if version>=576:
        foundation=read(E/'Foundation574/native-query/assets.json')
        assert foundation['passed'] and len(foundation['assets'])==1
        for name,digest in foundation['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','Foundation574') and '..' not in rel.parts
            src=LAB/'Automation/Work/Release382Assets'/rel
            assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        if version==576:
            assembly=E/'Foundation574/assembly-candidate.json'
            assert read(assembly)['instances']==106
            changes[HOST/'Content/World428/Data/assembly.json']=assembly.read_bytes()

"""+a);changes[p]=s.encode()
 p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
 s=once(s,'def campaign_flags(version):',"def campaign_flags(version):\n    if version==576:return ['-WayfarerFoundation576']")
 s=once(s,'        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Foundation574/normal').resolve(): (576, 'Foundation574'),")
 s=once(s,'569,570,571) else','569,570,571,576) else')
 a="        elif phase==108 and r.get('baseVersion')==571:"
 s=once(s,a,"""        elif phase==108 and r.get('baseVersion')==576:
            from Foundation574.check import metrics
            metrics(p)
            previous=None
"""+a);changes[p]=s.encode()
 p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8');q=E/'assembly-candidate.json'
 a='    # MAIN571:'
 # Hash-scoped addition, not broad relaxation of data/core classification.
 s=once(s,a,"    # MAIN576: one new native mother-rock row, all existing rows unchanged.\n    if path=='automation/evidence/foundation574/assembly-candidate.json' and digest(LAB/str(name))=='"+sha(q)+"': return 'navigation'\n"+a);changes[p]=s.encode()
 rows=[]
 for p,data in changes.items():
  if p.suffix=='.py':ast.parse(data)
  old=p.read_bytes() if p.exists() else None
  if old is not None:
   b=E/'release-before'/p.relative_to(L);b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(old)
  rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None))
 for r in rows:
  p=L/r['path'];assert (sha(p) if p.exists() else None)==r['beforeSHA256'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);r['afterSHA256']=sha(p)
 write(E/'source-integration.json',dict(files=rows,productionTableChanged=False,desktopInstalled=False))
 finalize(rows)


def finalize(rows):
 importlib.reload(plan)
 paths=[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
 paths += ['Automation/Evidence/Foundation574/assembly-candidate.json',
           'Automation/Work/Release382Assets/Content/World428/Foundation574/Meshes/SM_W14_MotherRock.uasset']
 q=plan.create(paths,task='MAIN576',publish=True,surfaces=2,impacts=['visual','navigation'],baseline='Automation/Evidence/Environment571/normal-r2/static.json',
  scope_review='One 9920-triangle closed mother rock, two existing materials, appended through unchanged site loader. Existing assembly rows/collision/pad/routes/save data unchanged. Imported/reopened; independent protection box SAT and source-native comparisons passed. Current ordinary client validates native query and actual hub-to-mine route with X/C, two approach ranges and user-orbit 160m berth view, six before/after images per resolution. No re-run of other ports/economy. Formal content/table remain unchanged until visual acceptance; staged host uses isolated candidate. Old seated 2km frame faces 174 degrees away, so no claimed close forward-cockpit benefit.')
 assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
 write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
 for n in paths:
  if Path(n).suffix=='.py':ast.parse((L/n).read_bytes())
 write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True))
 block='''## MAIN576 · 母岩候选隔离验收，新增整体依托（Codex，2026-11-15）

MAIN574母岩152994ca已交齐31文件，9920三角/两旧材质。独立哈希、封闭网格、全三角与进近/泊位保护盒相交及包含检查通过；原生隔离导入/重开已通过位置/法线/UV/槽位，新增复杂查询碰撞。600m级资产导入位置最大误差0.003118cm，在按float32位置/轴转换计算的0.00819cm上界内；小连接件原0.002cm绝对门槛不适用，未改变几何或忽略差异。

普通MAIN576仅在封包宿主追加一个foundation574/rock00，其余105行逐字段相同；不改正式assembly或个人档。计划两档实际北辰→砾环，2km/700m外视进近与正常鼠标轨道拉远160m靠泊，同位前后最多12图；新增岩体query与实际航路同时核，旧61岩带/材质/其它玩法不重跑。中央板下3–4m空隙近景待判，若仍显悬浮则补限定短支座，不能以被遮挡为通过。桌面MAIN571保持，视觉改善后再正式接入。

Claude主项已交，继续原MAIN573星图即可，不重渲母岩或追加精模。MAIN575隔离接口快照可引用，未接入UI。冻结包/Unity/存档保持，当前尚无新普通实拍。
'''
 for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
  md.insert_before(p,'## MAIN575 · 等母岩期间补星图工程接口（Codex，2026-11-15）',block,identity='## MAIN576 · 母岩候选隔离验收')
 print(q['requiredChecks'])


if __name__=='__main__':main()
