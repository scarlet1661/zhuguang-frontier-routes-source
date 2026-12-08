"""One ordinary walking-view comparison for the already frozen equipment sample."""
import ast,hashlib,importlib,json,sys
from pathlib import Path
from prepare import L,E,read,sha,write
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
from Cockpit600.check_frames import STATES,metrics
R=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';O=E/'normal'
assert not O.exists() and read(E/'native-verification.json')['passed'] and read(E/'contacts.json')['passed']
C=read(E/'cpu.json');assets=read(E/'native/assets.json')['assets'];changes={}
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
rows=[]
for pid,p in C['parts'].items():
    original=p['nativeAsset']+'.'+p['nativeAsset'].split('/')[-1]
    rows.append('{TEXT("'+pid+'"),TEXT("'+original+'")},')
header='''#pragma once
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
namespace WFCockpit600 {
struct FPart{const TCHAR* Id;const TCHAR* Original;};
inline const TArray<FPart>& Parts(){static const TArray<FPart> Rows={ROWS};return Rows;}
inline FString Asset(const FPart& P){return FString(TEXT("/Game/Wayfarer/Inspection600/Cockpit/Meshes/"))+P.Id+TEXT(".")+P.Id;}
inline FString& LastFailure(){static FString S;return S;}
inline bool Configure(UWorld* World){
 LastFailure().Reset();
 TArray<UStaticMeshComponent*> Cs;TArray<UStaticMesh*> Ms;
 for(const auto& P:Parts()){
  UStaticMeshComponent* C=nullptr;int Count=0;
  for(TActorIterator<AActor> It(World);It;++It)if(It->ActorHasTag(FName(P.Id))){C=Cast<UStaticMeshComponent>(It->GetRootComponent());++Count;}
  auto* M=LoadObject<UStaticMesh>(nullptr,*Asset(P));
  if(Count!=1||!C||C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||!C->GetStaticMesh()||C->GetStaticMesh()->GetPathName()!=P.Original||C->OverrideMaterials.Num()!=0||!M||M->GetStaticMaterials().Num()!=1||!M->GetMaterial(0)||M->GetMaterial(0)->GetPathName()!=TEXT("/Game/Wayfarer/Inspection600/Cockpit/Materials/MI_K01_EquipA.MI_K01_EquipA")){
   LastFailure()=FString::Printf(TEXT("%s count=%d current=%s override=%d"),P.Id,Count,C&&C->GetStaticMesh()?*C->GetStaticMesh()->GetPathName():TEXT("none"),C?C->OverrideMaterials.Num():-1);UE_LOG(LogTemp,Warning,TEXT("Cockpit600: %s; originals retained"),*LastFailure());return false;
  }Cs.Add(C);Ms.Add(M);
 }
 for(int I=0;I<Cs.Num();++I)Cs[I]->SetStaticMesh(Ms[I]);
 UE_LOG(LogTemp,Display,TEXT("Cockpit600: 18 static cockpit shell parts applied; collision and interaction unchanged"));return true;
}
}
'''.replace('ROWS','\n'.join(rows))
for p,data in ((R/'WayfarerCockpit600.h',header.encode()),(R/'WayfarerCockpit600Audit.inl',(L/'Tools/Cockpit600/observer.inl').read_bytes())):
    assert not p.exists();changes[p]=data
p=R/'WayfarerCabinPresentation.cpp';s=p.read_text('utf8')
s=rep(s,'#include "WayfarerExteriorPresentation411.h"','#include "WayfarerExteriorPresentation411.h"\n#include "WayfarerCockpit600.h"')
s=rep(s,'    WFExterior411::Configure(GetWorld());','    WFExterior411::Configure(GetWorld());\n    WFCockpit600::Configure(GetWorld());');changes[p]=s.encode()
p=R/'WayfarerPackageAudit.cpp';s=p.read_text('utf8')
s=rep(s,'#include "WayfarerExteriorPresentation411.h"','#include "WayfarerExteriorPresentation411.h"\n#include "WayfarerCockpit600.h"')
s=rep(s,'#include "WayfarerHood588Audit.inl"','#include "WayfarerHood588Audit.inl"\n#include "WayfarerCockpit600Audit.inl"')
a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerHood588")))'
s=rep(s,a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCockpit600"))){if(auto Result=Cockpit600(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary workbay equipment"),B(Result,"passed"));Finish(R);}return;}\n'+a);changes[p]=s.encode()
p=L/'Tools/UI298/release.py';s=p.read_text('utf8');a='    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
s=rep(s,a,'''    if version>=600:
        workbay=read(E/'Cockpit600/native/assets.json')
        assert workbay['passed'] and workbay['importedAndReopened'] and len(workbay['assets'])==22
        for name,digest in workbay['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection600/Cockpit/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection600/Cockpit")\\n'
'''+a);changes[p]=s.encode()
p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
a='        if phase==108 and r.get("baseVersion")==598:'
s=rep(s,a,'        if phase==108 and r.get("baseVersion")==600:\n            from Cockpit600.check_frames import metrics\n            metrics(p)\n        elif phase==108 and r.get("baseVersion")==598:')
s=rep(s,'def campaign_flags(version):','def campaign_flags(version):\n    if version==600:return ["-WayfarerCockpit600"]')
s=rep(s,'        normal_roots = {','        normal_roots = {\n            (LAB/"Automation/Evidence/Cockpit600/normal").resolve(): (600,"Cockpit600"),')
s=rep(s,'580,581,582,584,586,588,589,591,592,594,598) else {125','580,581,582,584,586,588,589,591,592,594,598,600) else {125');changes[p]=s.encode()
pins={'Automation/Work/Release382Assets/'+n:h for n,h in assets.items()}
for p in (R/'WayfarerCabinPresentation.cpp',R/'WayfarerCockpit600.h'):pins[p.relative_to(L).as_posix()]=hashlib.sha256(changes[p]).hexdigest()
p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8');a="    # MAIN588: exact native-verified single hood material; all geometry/query unchanged."
s=rep(s,a,'    # MAIN600: verified static NoCollision equipment, private geometry and material only.\n    cockpit600='+repr({n.lower():h for n,h in pins.items()})+"\n    if path in cockpit600 and digest(LAB/str(name))==cockpit600[path]: return 'visual'\n"+a);changes[p]=s.encode()
records=[]
for p,data in changes.items():
    if p.suffix=='.py':ast.parse(data)
    backup=E/'release-before'/p.relative_to(L);assert not backup.exists()
    before=p.read_bytes() if p.exists() else None
    if before is not None:backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(before)
    p.write_bytes(data);records.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=hashlib.sha256(before).hexdigest() if before else None,afterSHA256=sha(p),backup=str(backup) if before else None))
write(E/'release-integration.json',dict(task='MAIN600',files=records,privateAssets=assets,productionAssetsChanged=False,desktopInstalled=False))
importlib.reload(plan)
paths=sorted(set([r['path'] for r in records]+list(pins)+[p.relative_to(L).as_posix() for p in (L/'Tools/Cockpit600').glob('*') if p.is_file()]))
q=plan.create(paths,task='MAIN600',publish=True,impacts=['visual'],surfaces=3,baseline='Automation/Evidence/ServiceTools598/normal/static.json',scope_review='Existing DETAIL02 P1/P2 eighteen static visual parts. MAIN203/206 immutable CPU evidence reused by SHA;72 current native source/candidate readbacks pass.22 private assets:18 meshes,3 atlas textures,1 MI. No screen,console,glass,collision,gameplay or lighting changes. Actual seat front/down/left views,720 benefit gate then1080. Old distance-LOD failed test not claimed passed. MAIN599 current neighbor/AO map remains a release prerequisite.')
assert not q['fullRegression'],[(p,plan.classify(p)) for p in paths if plan.classify(p)=='core']
write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
prior=json.loads((L/'Automation/Evidence/Hood588/terminal-r2/shipping/720/phase-108.json').read_text('utf-16'))['presentationMetrics']
try:metrics(prior)
except AssertionError:negative=True
else:raise AssertionError('Unrelated hood receipt accepted')
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True,wrongComponentReceiptRejected=negative))
write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],wrongComponentReceiptRejected=negative))
write(O/'cpu.json',dict(read(E/'native-verification.json'),sourceHashes=q['sourceHashes']))
write(E/'progress.json',dict(task='MAIN600',status='native-passed-ordinary-pending',desktop=598,goalComplete=False,next='720p benefit gate; if improved 1080 and install'))
print(q['requiredChecks'])
