"""Prepare one ordinary trip for the revised rock and independent equipment pair."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from prepare_release import T,once

def main():
 s=(T/'observer.inl').read_text('utf8')
 s=s.replace('Map Surface577(', 'Map Surface577R1(')
 s=once(s,'static TStrongObjectPtr<UStaticMesh> Before,After;static List Bindings;',
  'static TStrongObjectPtr<UStaticMesh> Before,After;static List Bindings,DeviceBindings;\n static TArray<UStaticMeshComponent*> Devices,Queries;static TArray<TStrongObjectPtr<UStaticMesh>> OldDevices,NewDevices;')
 s=once(s,'auto Show=[&](bool Candidate){if(!Before.IsValid()||!After.IsValid())return;for(auto* C:Visuals){C->SetStaticMesh(Candidate?After.Get():Before.Get());C->EmptyOverrideMaterials();}};',
  'auto Show=[&](bool Candidate){if(!Before.IsValid()||!After.IsValid())return;for(auto* C:Visuals){C->SetStaticMesh(Group<2&&!Candidate?Before.Get():After.Get());C->EmptyOverrideMaterials();}\n  for(int i=0;i<Devices.Num();++i){Devices[i]->SetStaticMesh(Group==2&&!Candidate?OldDevices[i].Get():NewDevices[i].Get());Devices[i]->EmptyOverrideMaterials();}};')
 s=once(s,'{"samples",Images},{"parts",Bindings}', '{"samples",Images},{"parts",Bindings},{"equipment",DeviceBindings}')
 s=s.replace('/Game/World428/Surface577/Meshes/SM_W14_MotherRock','/Game/World428/Surface577R1/Meshes/SM_W14_MotherRock')
 a='  ActionsDone=true;return {};'
 s=once(s,a,'''  for(int Number:{1,2}){
   const FString Id=FString::Printf(TEXT("belt_mine/%03d"),Number);
   UStaticMeshComponent* Device=nullptr;UStaticMeshComponent* Query=nullptr;
   for(auto* C:All){if(C->ComponentTags.Contains(FName(*(Id+TEXT("/finish563")))))Device=C;
    if(C->ComponentTags.Contains(FName(*Id)))Query=C;}
   if(!Device||!Query||Device->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||Device->OverrideMaterials.Num())return Fail(TEXT("surface577 equipment pair"));
   const FString MeshName=Device->GetStaticMesh()->GetName();
   auto* Old=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/World428/Finish563/Meshes/")+MeshName));
   auto* New=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/World428/Connections577/Meshes/")+MeshName));
   if(!Old||!New||Device->GetStaticMesh()!=New||Query->GetStaticMesh()->GetName()!=MeshName||Query->GetStaticMesh()==New)return Fail(TEXT("surface577 native equipment staged with old query"));
   Devices.Add(Device);Queries.Add(Query);OldDevices.Emplace(Old);NewDevices.Emplace(New);
   DeviceBindings.Add(V(Make({{"id",Id},{"before",Old->GetPathName()},{"after",New->GetPathName()},
    {"query",Query->GetStaticMesh()->GetPathName()},{"noVisualCollision",true}})).Data);
  }
'''+a)
 s=once(s,'if(Group==2){Record("sameRouteArrived",G.Session.Dock()==TEXT("belt_mine"));return End(B(EnvironmentChecks,"sameRouteArrived"));}',
 '''if(Group==3){
  bool SameQueries=true;for(int i=0;i<Queries.Num();++i)SameQueries&=Queries[i]->GetStaticMesh()->GetPathName()==S(DeviceBindings[i]->AsObject(),"query")&&
   Devices[i]->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
  Record("originalEquipmentQueries",SameQueries);Record("sameRouteArrived",G.Session.Dock()==TEXT("belt_mine"));
  return End(SameQueries&&B(EnvironmentChecks,"sameRouteArrived"));}''')
 s=once(s,'const TCHAR* Names[]={TEXT("near-exterior"),TEXT("berth-wide")};',
  'const TCHAR* Names[]={TEXT("near-exterior"),TEXT("berth-wide"),TEXT("berth-connections")};')
 s=once(s,'  Images.Add(V(Make({', '''  List QueryStates;for(auto* Q:Queries)QueryStates.Add(V(Make({{"asset",Q->GetStaticMesh()->GetPathName()},
   {"transform",Q->GetComponentTransform().ToString()},{"collision",int(Q->GetCollisionEnabled())}})).Data);
  Images.Add(V(Make({''')
 s=once(s,'{"siteRoot",Site()->GetComponentTransform().ToString()},','{"siteRoot",Site()->GetComponentTransform().ToString()},{"queries",QueryStates},')
 (T/'observer_combined.inl').write_bytes(s.encode())
 print('Prepared six frames per resolution; not installed or compiled.')
if __name__=='__main__':main()
